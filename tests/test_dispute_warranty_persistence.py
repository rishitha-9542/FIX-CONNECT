"""
FIXCONNECT - Alembic Migrations & Persistent Dispute/Warranty Integration Suite
Verifies schema upgrade/downgrade and SQLAlchemy persistence across sessions.
"""

from datetime import datetime, timedelta, timezone
import os
import tempfile

from alembic import command
from alembic.config import Config as AlembicConfig
import sqlalchemy as sa

from backend.extensions import db
from backend.models import Dispute, DisputeEvidence, DisputeMessage, WarrantyClaim
from backend.services.dispute_service import DisputeService, DisputeStatus, DisputeType
from backend.services.warranty_service import WarrantyService


def test_alembic_upgrade_and_downgrade_roundtrip():
    """Alembic migrations cleanly create and tear down persistent tables."""
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    with tempfile.TemporaryDirectory(prefix='fc_alembic_') as tmpdir:
        db_path = os.path.join(tmpdir, 'mig_test.db')
        db_url = f"sqlite:///{db_path}"

        cfg = AlembicConfig(os.path.join(project_root, 'alembic.ini'))
        cfg.set_main_option('script_location', os.path.join(project_root, 'migrations'))
        cfg.set_main_option('sqlalchemy.url', db_url)

        command.upgrade(cfg, 'head')
        engine = sa.create_engine(db_url)
        inspector = sa.inspect(engine)
        for tbl in ('disputes', 'dispute_evidence', 'dispute_messages', 'warranty_claims'):
            assert inspector.has_table(tbl), f"Expected table {tbl} after upgrade"
        engine.dispose()

        command.downgrade(cfg, 'base')
        engine = sa.create_engine(db_url)
        inspector = sa.inspect(engine)
        for tbl in ('disputes', 'dispute_evidence', 'dispute_messages', 'warranty_claims'):
            assert not inspector.has_table(tbl), f"Expected table {tbl} removed after downgrade"
        engine.dispose()


def test_dispute_lifecycle_persisted_across_sessions(app, client):
    """Disputes, evidence, mediation messages, and rulings persist in SQLAlchemy."""
    with app.app_context():
        ok, created = DisputeService.file_dispute(
            booking_id='BK-1001',
            customer_id=1,
            technician_id=1,
            dispute_type=DisputeType.POOR_REPAIR_QUALITY,
            title='Persisted compressor vibration',
            description='Noise returned 3 days post-repair.',
            claimed_amount=1200.0,
            severity='HIGH',
            initial_evidence=[{
                'evidence_type': 'PHOTO',
                'title': 'Meter reading',
                'uri': '/evidence/meter.jpg',
                'notes': 'Captured after repair'
            }]
        )
        assert ok is True
        dispute_id = created['dispute_id']

        ok_ev, ev = DisputeService.add_evidence(
            dispute_id=dispute_id,
            uploader_role='CUSTOMER',
            uploader_id=1,
            evidence_type='VIDEO',
            title='Vibration clip',
            file_path_or_url='/evidence/vib.mp4',
            notes='10s clip'
        )
        assert ok_ev is True
        assert ev['evidence_id'] == 'EVD-002'

        ok_msg, msg = DisputeService.add_message(
            dispute_id=dispute_id,
            sender_role='TECHNICIAN',
            sender_id=1,
            sender_name='Ravi Kumar',
            message='Scheduled diagnostic revisit tomorrow morning.'
        )
        assert ok_msg is True
        assert msg['message_id'] == 'MSG-0001'

        ok_res, resolved = DisputeService.resolve_dispute(
            dispute_id=dispute_id,
            admin_id=8,
            decision='PARTIAL_REFUND',
            refund_customer_amount=600.0,
            technician_penalty_points=5,
            arbitration_notes='50% compensation approved.'
        )
        assert ok_res is True
        assert resolved['status'] == DisputeStatus.SETTLED

        # Evict ORM identity map to prove real database round-trip
        db.session.expunge_all()

        fetched = DisputeService.get_dispute(dispute_id)
        assert fetched is not None
        assert fetched['title'] == 'Persisted compressor vibration'
        assert fetched['evidence_count'] == 2
        assert fetched['messages_count'] == 1
        assert fetched['settlement']['refund_to_customer'] == 600.0

        assert db.session.get(Dispute, dispute_id) is not None
        assert DisputeEvidence.query.filter_by(dispute_id=dispute_id).count() == 2
        assert DisputeMessage.query.filter_by(dispute_id=dispute_id).count() == 1

        kpis = DisputeService.get_kpis()
        assert kpis['total_disputes'] >= 1
        assert kpis['settled_disputes'] >= 1
        assert kpis['total_refunded_amount'] >= 600.0


def test_warranty_claim_persistence_and_booking_lookup(app, client, customer_headers):
    """Warranty claims persist in SQLAlchemy and status lookup reflects DB records."""
    with app.app_context():
        recent = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        ok, claim = WarrantyService.file_warranty_claim(
            original_booking_id='BK-1002',
            customer_id=1,
            technician_id=2,
            symptom='Cooling dropped again',
            description='Freezer warm after 7 days',
            completed_at_iso=recent
        )
        assert ok is True
        claim_id = claim['claim_id']

        db.session.expunge_all()

        persisted = db.session.get(WarrantyClaim, claim_id)
        assert persisted is not None
        assert persisted.is_covered is True

        customer_claims = WarrantyService.list_claims_for_customer(1)
        assert any(c['claim_id'] == claim_id for c in customer_claims)

    # HTTP status lookup for existing vs missing booking ID
    res_ok = client.get('/api/warranty/status?completed_at=BK-1002')
    assert res_ok.status_code == 200
    assert res_ok.get_json()['data']['found'] is True
    assert res_ok.get_json()['data']['is_warranty_active'] is True

    res_missing = client.get('/api/warranty/status?completed_at=BK-DOES-NOT-EXIST')
    assert res_missing.status_code == 200
    assert res_missing.get_json()['data']['found'] is False
    assert res_missing.get_json()['data']['is_warranty_active'] is False

    # Repeat problem endpoint persists a WarrantyClaim row
    repeat_res = client.post('/api/complaints/repeat-problem', json={
        'booking_id': 'BK-1002',
        'description': 'Same leak returned within 10 days'
    }, headers=customer_headers)
    assert repeat_res.status_code == 201
    repeat_claim_id = repeat_res.get_json()['data']['claim_id']
    with app.app_context():
        assert db.session.get(WarrantyClaim, repeat_claim_id) is not None
