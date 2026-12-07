"""Add customer feedback, NPS survey templates, review moderation, and detractor recovery tables

Revision ID: 20261207_26
Revises: 20261205_25
Create Date: 2026-12-07 05:15:35
"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_26"
down_revision = "20261205_25"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "cf_survey_templates"):
        op.create_table(
            "cf_survey_templates",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("template_code", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=160), nullable=False),
            sa.Column("appliance_segment", sa.String(length=40), nullable=False, index=True),
            sa.Column("nps_question", sa.String(length=300), nullable=False),
            sa.Column("dimension_weights_json", sa.Text(), nullable=False),
            sa.Column("follow_up_prompts_json", sa.Text(), nullable=False),
            sa.Column("auto_detractor_threshold", sa.Integer(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False, index=True),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cf_survey_responses"):
        op.create_table(
            "cf_survey_responses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("response_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("cf_survey_templates.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("booking_id", sa.String(length=32), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("customer_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("channel", sa.String(length=24), nullable=False),
            sa.Column("nps_score", sa.Integer(), nullable=False, index=True),
            sa.Column("nps_category", sa.String(length=16), nullable=False, index=True),
            sa.Column("punctuality_rating", sa.Integer(), nullable=False),
            sa.Column("cleanliness_rating", sa.Integer(), nullable=False),
            sa.Column("transparency_rating", sa.Integer(), nullable=False),
            sa.Column("explanation_clarity_rating", sa.Integer(), nullable=False),
            sa.Column("weighted_csat_score", sa.Float(), nullable=False),
            sa.Column("review_title", sa.String(length=140), nullable=True),
            sa.Column("review_comment", sa.Text(), nullable=True),
            sa.Column("sentiment_label", sa.String(length=20), nullable=False, index=True),
            sa.Column("sentiment_score", sa.Float(), nullable=False),
            sa.Column("extracted_tags_json", sa.Text(), nullable=False),
            sa.Column("is_public_published", sa.Boolean(), nullable=False, index=True),
            sa.Column("cohort_month", sa.String(length=7), nullable=False, index=True),
            sa.Column("appliance_category", sa.String(length=60), nullable=False, index=True),
            sa.Column("submitted_at", sa.DateTime(), nullable=False, index=True),
        )

    if not _table_exists(bind, "cf_review_moderations"):
        op.create_table(
            "cf_review_moderations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("ticket_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("survey_response_id", sa.Integer(), sa.ForeignKey("cf_survey_responses.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("auto_flagged", sa.Boolean(), nullable=False),
            sa.Column("reason_code", sa.String(length=32), nullable=False),
            sa.Column("flagged_terms_json", sa.Text(), nullable=False),
            sa.Column("toxicity_score", sa.Float(), nullable=False),
            sa.Column("moderator_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("moderator_notes", sa.Text(), nullable=True),
            sa.Column("redacted_comment", sa.Text(), nullable=True),
            sa.Column("decided_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "cf_detractor_recoveries"):
        op.create_table(
            "cf_detractor_recoveries",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("recovery_ref", sa.String(length=64), nullable=False, unique=True, index=True),
            sa.Column("survey_response_id", sa.Integer(), sa.ForeignKey("cf_survey_responses.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
            sa.Column("booking_id", sa.String(length=32), nullable=False, index=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("technicians.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("nps_score", sa.Integer(), nullable=False),
            sa.Column("priority", sa.String(length=16), nullable=False, index=True),
            sa.Column("status", sa.String(length=32), nullable=False, index=True),
            sa.Column("assigned_admin_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("outreach_channel", sa.String(length=32), nullable=True),
            sa.Column("root_cause_category", sa.String(length=64), nullable=True),
            sa.Column("resolution_notes", sa.Text(), nullable=True),
            sa.Column("compensation_inr", sa.Numeric(precision=10, scale=2), nullable=False),
            sa.Column("follow_up_nps_score", sa.Integer(), nullable=True),
            sa.Column("sla_due_at", sa.DateTime(), nullable=False),
            sa.Column("first_contacted_at", sa.DateTime(), nullable=True),
            sa.Column("resolved_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "cf_detractor_recoveries",
        "cf_review_moderations",
        "cf_survey_responses",
        "cf_survey_templates",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
