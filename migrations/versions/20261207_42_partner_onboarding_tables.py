"""Add partner onboarding applications, KYC documents, BGV checks & kit assignment tables

Revision ID: 20261207_42
Revises: 20261207_41
Create Date: 2026-12-07 14:58:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_42"
down_revision = "20261207_41"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "pob_applications"):
        op.create_table(
            "pob_applications",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("application_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("applicant_name", sa.String(length=100), nullable=False),
            sa.Column("phone", sa.String(length=20), nullable=False, index=True),
            sa.Column("city_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("primary_trade", sa.String(length=48), nullable=False),
            sa.Column("experience_years", sa.Integer(), nullable=False),
            sa.Column("stage", sa.String(length=24), nullable=False, index=True),
            sa.Column("readiness_score", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pob_kyc_documents"):
        op.create_table(
            "pob_kyc_documents",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("doc_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("application_id", sa.Integer(), sa.ForeignKey("pob_applications.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("doc_type", sa.String(length=32), nullable=False),
            sa.Column("masked_number", sa.String(length=48), nullable=False),
            sa.Column("verification_status", sa.String(length=24), nullable=False, index=True),
            sa.Column("reviewer_id", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pob_bgv_checks"):
        op.create_table(
            "pob_bgv_checks",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("bgv_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("application_id", sa.Integer(), sa.ForeignKey("pob_applications.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("agency_name", sa.String(length=80), nullable=False),
            sa.Column("police_clearance_ok", sa.Boolean(), nullable=False),
            sa.Column("address_verified_ok", sa.Boolean(), nullable=False),
            sa.Column("result", sa.String(length=24), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "pob_kit_assignments"):
        op.create_table(
            "pob_kit_assignments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("kit_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("application_id", sa.Integer(), sa.ForeignKey("pob_applications.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("kit_sku", sa.String(length=40), nullable=False),
            sa.Column("uniform_size", sa.String(length=8), nullable=False),
            sa.Column("security_deposit_inr", sa.Float(), nullable=False),
            sa.Column("dispatched", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "pob_kit_assignments",
        "pob_bgv_checks",
        "pob_kyc_documents",
        "pob_applications",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
