"""
FIXCONNECT - Database Performance Index Provisioner
Ensures hot query paths have composite indexes without breaking multi-dialect setups.
"""

from typing import List, Tuple
import sqlalchemy as sa


RECOMMENDED_INDEXES: List[Tuple[str, str, str]] = [
    ('bookings', 'idx_bookings_customer_status', 'customer_id, status'),
    ('bookings', 'idx_bookings_tech_date', 'technician_id, booking_date'),
    ('payments', 'idx_payments_booking_status', 'booking_id, payment_status'),
    ('complaints', 'idx_complaints_customer_status', 'customer_id, status'),
    ('notifications', 'idx_notifications_user_read_created', 'user_id, is_read, created_at'),
    ('activity_logs', 'idx_activity_logs_entity', 'entity_type, entity_id'),
]


def ensure_performance_indexes(db_session) -> dict:
    """Creates missing composite indexes idempotently across inspected tables."""
    bind = db_session.get_bind()
    inspector = sa.inspect(bind)
    created = []
    skipped = []

    for table_name, index_name, cols in RECOMMENDED_INDEXES:
        if not inspector.has_table(table_name):
            skipped.append(index_name)
            continue

        existing_names = {idx['name'] for idx in inspector.get_indexes(table_name)}
        if index_name in existing_names:
            skipped.append(index_name)
            continue

        db_session.execute(sa.text(f"CREATE INDEX {index_name} ON {table_name} ({cols})"))
        created.append(index_name)

    if created:
        db_session.commit()

    return {'created': created, 'skipped': skipped}
