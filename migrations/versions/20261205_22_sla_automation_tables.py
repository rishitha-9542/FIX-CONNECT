"""Add SLA policy rules, escalation events, and breach waiver tables

Revision ID: 20261205_22
Revises: 20261205_21
Create Date: 2026-12-04 17:41:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_22"
down_revision = "20261205_21"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sla_policy_rules"):
        op.create_table(
            "sla_policy_rules",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rule_code", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("metric_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("city_scope", sa.String(length=80), nullable=False, index=True),
            sa.Column("appliance_category_scope", sa.String(length=80), nullable=False, index=True),
            sa.Column("warn_threshold", sa.Float(), nullable=False),
            sa.Column("breach_threshold", sa.Float(), nullable=False),
            sa.Column("critical_threshold", sa.Float(), nullable=False),
            sa.Column("escalation_target_role", sa.String(length=24), nullable=False, index=True),
            sa.Column("auto_voucher_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("cooldown_minutes", sa.Integer(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sla_escalation_events"):
        op.create_table(
            "sla_escalation_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("escalation_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column(
                "rule_id",
                sa.Integer(),
                sa.ForeignKey("sla_policy_rules.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), nullable=True, index=True),
            sa.Column("observed_value", sa.Float(), nullable=False),
            sa.Column("tier_triggered", sa.String(length=24), nullable=False, index=True),
            sa.Column("target_channel", sa.String(length=24), nullable=False, index=True),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("auto_voucher_issued_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("city_snapshot", sa.String(length=80), nullable=True),
            sa.Column("appliance_category_snapshot", sa.String(length=80), nullable=True),
            sa.Column("acknowledged_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("triggered_at", sa.DateTime(), nullable=False, index=True),
            sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("notes", sa.Text(), nullable=True),
        )

    if not _table_exists(bind, "sla_breach_waivers"):
        op.create_table(
            "sla_breach_waivers",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("waiver_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column(
                "escalation_id",
                sa.Integer(),
                sa.ForeignKey("sla_escalation_events.id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
                index=True,
            ),
            sa.Column("reason_code", sa.String(length=30), nullable=False, index=True),
            sa.Column("justification", sa.Text(), nullable=False),
            sa.Column("prior_status", sa.String(length=24), nullable=False),
            sa.Column("rolled_back", sa.Boolean(), nullable=False, index=True),
            sa.Column("rolled_back_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("rolled_back_at", sa.DateTime(), nullable=True),
            sa.Column("rollback_reason", sa.Text(), nullable=True),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("approved_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "sla_breach_waivers",
        "sla_escalation_events",
        "sla_policy_rules",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
