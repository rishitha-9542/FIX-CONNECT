"""Add supplier profiles, delivery metrics, and CAPA action tables

Revision ID: 20261205_14
Revises: 20261205_13
Create Date: 2026-12-04 16:12:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_14"
down_revision = "20261205_13"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "sup_supplier_profiles"):
        op.create_table(
            "sup_supplier_profiles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("supplier_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("legal_name", sa.String(length=160), nullable=False, index=True),
            sa.Column("gstin", sa.String(length=15), nullable=False, unique=True, index=True),
            sa.Column("pan_number", sa.String(length=10), nullable=True, index=True),
            sa.Column("msme_udyam_ref", sa.String(length=32), nullable=True),
            sa.Column("kyc_verified", sa.Boolean(), nullable=False, index=True),
            sa.Column("tier", sa.String(length=24), nullable=False, index=True),
            sa.Column("blacklist_reason", sa.Text(), nullable=True),
            sa.Column("credit_days", sa.Integer(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "sup_delivery_metrics"):
        op.create_table(
            "sup_delivery_metrics",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("eval_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "supplier_id",
                sa.Integer(),
                sa.ForeignKey("sup_supplier_profiles.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("period_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("total_orders", sa.Integer(), nullable=False),
            sa.Column("on_time_orders", sa.Integer(), nullable=False),
            sa.Column("units_supplied", sa.Integer(), nullable=False),
            sa.Column("defective_units", sa.Integer(), nullable=False),
            sa.Column("invoice_accuracy_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("lead_time_avg_days", sa.Numeric(precision=6, scale=2), nullable=False),
            sa.Column("otd_pct", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("defect_ppm", sa.Numeric(precision=12, scale=2), nullable=False),
            sa.Column("composite_score", sa.Numeric(precision=5, scale=2), nullable=False),
            sa.Column("rating_grade", sa.String(length=16), nullable=False, index=True),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("supplier_id", "period_month", name="uq_sup_metric_supplier_period"),
        )

    if not _table_exists(bind, "sup_capa_actions"):
        op.create_table(
            "sup_capa_actions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("capa_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "supplier_id",
                sa.Integer(),
                sa.ForeignKey("sup_supplier_profiles.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("trigger_reason", sa.String(length=255), nullable=False),
            sa.Column("corrective_plan", sa.Text(), nullable=True),
            sa.Column("target_date", sa.Date(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("issued_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("closed_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "sup_capa_actions",
        "sup_delivery_metrics",
        "sup_supplier_profiles",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
