"""Add knowledge base CMS tables

Revision ID: 20261207_74
Revises: 20261207_73
Create Date: 2026-12-07 18:45:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "20261207_74"
down_revision = "20261207_73"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "kbc_articles"):
        op.create_table(
            "kbc_articles",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("slug", sa.String(length=80), nullable=False, unique=True, index=True),
            sa.Column("appliance_type", sa.String(length=32), nullable=False, index=True),
            sa.Column("language_code", sa.String(length=12), nullable=False),
            sa.Column("title", sa.String(length=140), nullable=False),
            sa.Column("summary_text", sa.String(length=500), nullable=False),
            sa.Column("safety_warning", sa.String(length=255), nullable=False),
            sa.Column("helpful_votes", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("published_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "kbc_error_codes"):
        op.create_table(
            "kbc_error_codes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("brand_name", sa.String(length=40), nullable=False, index=True),
            sa.Column("appliance_type", sa.String(length=32), nullable=False),
            sa.Column("error_code", sa.String(length=24), nullable=False, index=True),
            sa.Column("diagnosis_hint", sa.String(length=255), nullable=False),
            sa.Column("requires_technician", sa.Boolean(), nullable=False),
            sa.Column("article_id", sa.Integer(), sa.ForeignKey("kbc_articles.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "kbc_feedback_votes"):
        op.create_table(
            "kbc_feedback_votes",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("vote_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("article_id", sa.Integer(), sa.ForeignKey("kbc_articles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("user_id", sa.Integer(), nullable=False, index=True),
            sa.Column("is_helpful", sa.Boolean(), nullable=False),
            sa.Column("comment", sa.String(length=200), nullable=True),
            sa.Column("voted_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "kbc_translations"):
        op.create_table(
            "kbc_translations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("article_id", sa.Integer(), sa.ForeignKey("kbc_articles.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("language_code", sa.String(length=12), nullable=False, index=True),
            sa.Column("translated_title", sa.String(length=140), nullable=False),
            sa.Column("translated_steps", sa.String(length=500), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    for tbl in (
        "kbc_translations",
        "kbc_feedback_votes",
        "kbc_error_codes",
        "kbc_articles",
    ):
        if _table_exists(bind, tbl):
            op.drop_table(tbl)
