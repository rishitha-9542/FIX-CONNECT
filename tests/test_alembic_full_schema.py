"""
Verifies full Alembic migration chain (20261203_01 -> 20261204_04) upgrade/downgrade
roundtrips on SQLite and validates ORM metadata parity across all tables.
"""

import os
from alembic import command
from alembic.config import Config as AlembicConfig
import sqlalchemy as sa

from backend.extensions import db
from backend.utils.schema_audit import audit_metadata_parity


def test_alembic_full_schema_roundtrip_and_orm_parity(tmp_path, app):
    db_file = tmp_path / "alembic_schema_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    alembic_cfg = AlembicConfig(os.path.join(repo_root, "alembic.ini"))
    alembic_cfg.set_main_option("script_location", os.path.join(repo_root, "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    # Upgrade to head on empty DB -> verifies all 4 revisions cleanly apply
    command.upgrade(alembic_cfg, "head")
    engine = sa.create_engine(db_url)
    tables_after_up = set(sa.inspect(engine).get_table_names())
    assert "disputes" in tables_after_up
    assert "complaint_escalation_logs" in tables_after_up
    assert "complaint_compensation_vouchers" in tables_after_up
    assert "warranty_certificates" in tables_after_up
    assert "sla_monitor_incidents" in tables_after_up
    assert "fraud_watchdog_incidents" in tables_after_up

    # Downgrade cleanly back to base, then re-upgrade to head
    command.downgrade(alembic_cfg, "base")
    tables_after_down = set(sa.inspect(engine).get_table_names())
    assert "sla_monitor_incidents" not in tables_after_down
    assert "fraud_watchdog_incidents" not in tables_after_down

    command.upgrade(alembic_cfg, "head")
    assert sa.inspect(engine).has_table("sla_monitor_incidents")
    engine.dispose()

    # Validate full ORM metadata parity inside Flask app context
    with app.app_context():
        report = audit_metadata_parity(db)
        assert report["is_consistent"] is True
        assert report["missing_tables"] == []
        assert report["column_mismatches"] == {}
