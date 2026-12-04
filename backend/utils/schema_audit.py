"""
FIXCONNECT - SQLAlchemy / Alembic Schema Consistency Auditor
Compares registered ORM metadata tables and columns against live database schema
to prevent drift across SQLite and MySQL environments.
"""

import sqlalchemy as sa


def audit_metadata_parity(db, engine=None) -> dict:
    """Inspects live database schema against SQLAlchemy MetaData."""
    target_engine = engine or db.engine
    inspector = sa.inspect(target_engine)
    db_tables = set(inspector.get_table_names())
    orm_tables = set(db.metadata.tables.keys())

    missing_tables = sorted(orm_tables - db_tables)
    column_mismatches = {}

    for table_name in sorted(orm_tables & db_tables):
        expected_cols = set(db.metadata.tables[table_name].columns.keys())
        actual_cols = {col["name"] for col in inspector.get_columns(table_name)}
        missing_cols = sorted(expected_cols - actual_cols)
        if missing_cols:
            column_mismatches[table_name] = missing_cols

    return {
        "orm_table_count": len(orm_tables),
        "db_table_count": len(db_tables),
        "missing_tables": missing_tables,
        "column_mismatches": column_mismatches,
        "is_consistent": len(missing_tables) == 0 and len(column_mismatches) == 0,
    }
