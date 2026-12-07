"""Add skill certification tracks, technician licenses, mentor assessments & eligibility logs tables

Revision ID: 20261207_37
Revises: 20261207_36
Create Date: 2026-12-07 14:40:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_37"
down_revision = "20261207_36"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sc_cert_tracks"):
        op.create_table(
            "sc_cert_tracks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("track_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=64), nullable=False, index=True),
            sa.Column("safety_tier", sa.String(length=24), nullable=False),
            sa.Column("validity_months", sa.Integer(), nullable=False),
            sa.Column("min_practical_score", sa.Integer(), nullable=False),
            sa.Column("requires_mentor_signoff", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sc_tech_licenses"):
        op.create_table(
            "sc_tech_licenses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("license_number", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("track_id", sa.Integer(), sa.ForeignKey("sc_cert_tracks.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("practical_score", sa.Integer(), nullable=False),
            sa.Column("issued_date", sa.String(length=10), nullable=False),
            sa.Column("expires_date", sa.String(length=10), nullable=False, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sc_mentor_assessments"):
        op.create_table(
            "sc_mentor_assessments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("assessment_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("mentor_technician_id", sa.Integer(), nullable=False),
            sa.Column("track_id", sa.Integer(), sa.ForeignKey("sc_cert_tracks.id", ondelete="CASCADE"), nullable=False),
            sa.Column("safety_score", sa.Integer(), nullable=False),
            sa.Column("diagnostics_score", sa.Integer(), nullable=False),
            sa.Column("customer_comms_score", sa.Integer(), nullable=False),
            sa.Column("composite_score", sa.Float(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("notes", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sc_eligibility_checks"):
        op.create_table(
            "sc_eligibility_checks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("check_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=64), nullable=False),
            sa.Column("eligible", sa.Boolean(), nullable=False),
            sa.Column("reason", sa.String(length=200), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in ("sc_eligibility_checks", "sc_mentor_assessments", "sc_tech_licenses", "sc_cert_tracks"):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
