"""Add comms templates, template variants, and render audit log tables

Revision ID: 20261205_21
Revises: 20261205_20
Create Date: 2026-12-04 17:20:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_21"
down_revision = "20261205_20"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cmt_templates"):
        op.create_table(
            "cmt_templates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_code", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("channel", sa.String(length=20), nullable=False, index=True),
            sa.Column("event_trigger", sa.String(length=30), nullable=False, index=True),
            sa.Column("dlt_template_id", sa.String(length=32), nullable=True, index=True),
            sa.Column("required_vars_json", sa.Text(), nullable=False),
            sa.Column("active_version", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cmt_template_variants"):
        op.create_table(
            "cmt_template_variants",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("variant_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column(
                "template_id",
                sa.Integer(),
                sa.ForeignKey("cmt_templates.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("language", sa.String(length=8), nullable=False, index=True),
            sa.Column("variant_label", sa.String(length=20), nullable=False),
            sa.Column("version_num", sa.Integer(), nullable=False, index=True),
            sa.Column("subject_line", sa.String(length=200), nullable=True),
            sa.Column("body_text", sa.Text(), nullable=False),
            sa.Column("traffic_weight_pct", sa.Integer(), nullable=False),
            sa.Column("sent_count", sa.Integer(), nullable=False),
            sa.Column("delivered_count", sa.Integer(), nullable=False),
            sa.Column("clicked_count", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cmt_render_audit_logs"):
        op.create_table(
            "cmt_render_audit_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("audit_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column(
                "template_id",
                sa.Integer(),
                sa.ForeignKey("cmt_templates.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column(
                "variant_id",
                sa.Integer(),
                sa.ForeignKey("cmt_template_variants.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("channel", sa.String(length=20), nullable=False, index=True),
            sa.Column("language", sa.String(length=8), nullable=False),
            sa.Column("recipient_masked", sa.String(length=120), nullable=False),
            sa.Column("rendered_preview", sa.Text(), nullable=False),
            sa.Column("delivery_status", sa.String(length=20), nullable=False, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "cmt_render_audit_logs",
        "cmt_template_variants",
        "cmt_templates",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
