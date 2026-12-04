"""Add persistent QA audit templates, inspection runs, CAPA rework orders, and technician holds

Revision ID: 20261205_05
Revises: 20261205_04
Create Date: 2026-12-04 14:15:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_05"
down_revision = "20261205_04"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "qa_audit_templates"):
        op.create_table(
            "qa_audit_templates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("device_category", sa.String(length=80), nullable=False, index=True),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("standard_ref", sa.String(length=60), nullable=False),
            sa.Column("checklist_items_json", sa.Text(), nullable=False),
            sa.Column("min_pass_score_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true(), index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "qa_inspection_runs"):
        op.create_table(
            "qa_inspection_runs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("device_category", sa.String(length=80), nullable=False, index=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("qa_audit_templates.id", ondelete="SET NULL"), nullable=True),
            sa.Column("sampling_reason", sa.String(length=40), nullable=False),
            sa.Column("checklist_responses_json", sa.Text(), nullable=False),
            sa.Column("telemetry_metrics_json", sa.Text(), nullable=False),
            sa.Column("compliance_score_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False, index=True),
            sa.Column("failed_items_json", sa.Text(), nullable=False),
            sa.Column("auditor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.Column("audited_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "capa_rework_orders"):
        op.create_table(
            "capa_rework_orders",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("capa_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("qa_run_id", sa.Integer(), sa.ForeignKey("qa_inspection_runs.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("booking_id", sa.String(length=40), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("severity", sa.String(length=24), nullable=False),
            sa.Column("defect_summary", sa.Text(), nullable=False),
            sa.Column("root_cause_category", sa.String(length=60), nullable=True),
            sa.Column("corrective_action", sa.Text(), nullable=True),
            sa.Column("preventive_action", sa.Text(), nullable=True),
            sa.Column("status", sa.String(length=28), nullable=False, index=True),
            sa.Column("customer_revisit_required", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("assigned_owner_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("verified_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("closed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "technician_quality_holds"):
        op.create_table(
            "technician_quality_holds",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("failed_audit_count_30d", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=28), nullable=False, index=True),
            sa.Column("reinstatement_notes", sa.Text(), nullable=True),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("reinstated_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for table_name in (
        "technician_quality_holds",
        "capa_rework_orders",
        "qa_inspection_runs",
        "qa_audit_templates",
    ):
        if _table_exists(bind, table_name):
            op.drop_table(table_name)
