"""Add fine-grained RBAC matrix and maker-checker governance tables

Revision ID: 20261207_29
Revises: 20261207_28
Create Date: 2026-12-07 05:25:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_29"
down_revision = "20261207_28"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "rg_role_permissions"):
        op.create_table(
            "rg_role_permissions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("role_name", sa.String(length=30), nullable=False, index=True),
            sa.Column("permission_key", sa.String(length=120), nullable=False, index=True),
            sa.Column("resource_scope", sa.String(length=80), nullable=False, index=True),
            sa.Column("effect", sa.String(length=16), nullable=False),
            sa.Column("risk_tier", sa.String(length=16), nullable=False, index=True),
            sa.Column("requires_maker_checker", sa.Boolean(), nullable=False),
            sa.Column("min_checker_quorum", sa.Integer(), nullable=False),
            sa.Column("description", sa.String(length=255), nullable=True),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("role_name", "permission_key", "resource_scope", name="uq_rg_role_perm_scope"),
        )

    if not _table_exists(bind, "rg_maker_checker_requests"):
        op.create_table(
            "rg_maker_checker_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("request_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("action_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("permission_key", sa.String(length=120), nullable=False, index=True),
            sa.Column("resource_scope", sa.String(length=80), nullable=False),
            sa.Column("risk_tier", sa.String(length=16), nullable=False, index=True),
            sa.Column("target_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("maker_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("checker_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("required_quorum", sa.Integer(), nullable=False),
            sa.Column("approvals_count", sa.Integer(), nullable=False),
            sa.Column("approver_ids_json", sa.Text(), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("justification", sa.String(length=500), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("decision_notes", sa.String(length=500), nullable=True),
            sa.Column("sla_deadline_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("decided_at", sa.DateTime(), nullable=True),
            sa.Column("executed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "rg_user_grants"):
        op.create_table(
            "rg_user_grants",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("grant_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("permission_key", sa.String(length=120), nullable=False, index=True),
            sa.Column("resource_scope", sa.String(length=80), nullable=False, index=True),
            sa.Column("effect", sa.String(length=16), nullable=False),
            sa.Column("elevation_mode", sa.String(length=28), nullable=False),
            sa.Column("reason", sa.String(length=255), nullable=False),
            sa.Column("granted_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("maker_checker_request_id", sa.Integer(), sa.ForeignKey("rg_maker_checker_requests.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("starts_at", sa.DateTime(), nullable=False),
            sa.Column("expires_at", sa.DateTime(), nullable=True, index=True),
            sa.Column("revoked", sa.Boolean(), nullable=False, index=True),
            sa.Column("revoked_at", sa.DateTime(), nullable=True),
            sa.Column("revoked_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("revoke_reason", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "rg_sensitive_audits"):
        op.create_table(
            "rg_sensitive_audits",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("actor_role", sa.String(length=40), nullable=False),
            sa.Column("target_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("permission_key", sa.String(length=120), nullable=False, index=True),
            sa.Column("resource_scope", sa.String(length=80), nullable=False),
            sa.Column("decision", sa.String(length=24), nullable=False, index=True),
            sa.Column("risk_tier", sa.String(length=16), nullable=False, index=True),
            sa.Column("reason_code", sa.String(length=80), nullable=False, index=True),
            sa.Column("context_json", sa.Text(), nullable=False),
            sa.Column("prev_hash", sa.String(length=64), nullable=False),
            sa.Column("record_hash", sa.String(length=64), nullable=False, index=True),
            sa.Column("ip_address", sa.String(length=64), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False, index=True),
        )


def downgrade() -> None:
    for tbl in (
        "rg_sensitive_audits",
        "rg_user_grants",
        "rg_maker_checker_requests",
        "rg_role_permissions",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
