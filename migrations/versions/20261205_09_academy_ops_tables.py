"""Add academy courses, enrollments, practical signoffs, toolkit assets & calibration log tables

Revision ID: 20261205_09
Revises: 20261205_08
Create Date: 2026-12-04 14:52:00
"""

from alembic import op
import sqlalchemy as sa

revision = "20261205_09"
down_revision = "20261205_08"
branch_labels = None
depends_on = None


def _table_exists(bind, table_name: str) -> bool:
    return sa.inspect(bind).has_table(table_name)


def upgrade() -> None:
    bind = op.get_bind()

    if not _table_exists(bind, "academy_courses"):
        op.create_table(
            "academy_courses",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("course_code", sa.String(length=40), nullable=False, unique=True, index=True),
            sa.Column("title", sa.String(length=180), nullable=False),
            sa.Column("category", sa.String(length=30), nullable=False, index=True),
            sa.Column("duration_hours", sa.Integer(), nullable=False),
            sa.Column("passing_score_pct", sa.Float(), nullable=False),
            sa.Column("badge_name", sa.String(length=120), nullable=False),
            sa.Column("requires_practical_signoff", sa.Boolean(), nullable=False),
            sa.Column("is_mandatory_safety", sa.Boolean(), nullable=False),
            sa.Column("active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "academy_enrollments"):
        op.create_table(
            "academy_enrollments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("enrollment_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column(
                "course_id",
                sa.Integer(),
                sa.ForeignKey("academy_courses.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("exam_score_pct", sa.Float(), nullable=True),
            sa.Column("attempts_count", sa.Integer(), nullable=False),
            sa.Column("certificate_id", sa.String(length=64), nullable=True, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("enrolled_at", sa.DateTime(), nullable=False),
            sa.Column("certified_at", sa.DateTime(), nullable=True),
            sa.Column("expires_at", sa.Date(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "academy_practical_signoffs"):
        op.create_table(
            "academy_practical_signoffs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("signoff_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "enrollment_id",
                sa.Integer(),
                sa.ForeignKey("academy_enrollments.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
            sa.Column("supervisor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("lab_score_pct", sa.Float(), nullable=False),
            sa.Column("safety_checklist_passed", sa.Boolean(), nullable=False),
            sa.Column("remarks", sa.Text(), nullable=True),
            sa.Column("verdict", sa.String(length=24), nullable=False),
            sa.Column("signed_off_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "academy_toolkit_assets"):
        op.create_table(
            "academy_toolkit_assets",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("asset_tag", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column("tool_type", sa.String(length=30), nullable=False, index=True),
            sa.Column("brand_model", sa.String(length=120), nullable=False),
            sa.Column("serial_number", sa.String(length=80), nullable=False, unique=True, index=True),
            sa.Column("assigned_technician_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True),
            sa.Column("requires_calibration", sa.Boolean(), nullable=False),
            sa.Column("calibration_interval_days", sa.Integer(), nullable=False),
            sa.Column("last_calibrated_on", sa.Date(), nullable=True),
            sa.Column("next_calibration_due", sa.Date(), nullable=True, index=True),
            sa.Column("status", sa.String(length=24), nullable=False, index=True),
            sa.Column("assigned_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )

    if not _table_exists(bind, "academy_toolkit_calibration_logs"):
        op.create_table(
            "academy_toolkit_calibration_logs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("calibration_ref", sa.String(length=48), nullable=False, unique=True, index=True),
            sa.Column(
                "toolkit_id",
                sa.Integer(),
                sa.ForeignKey("academy_toolkit_assets.id", ondelete="CASCADE"),
                nullable=False,
                index=True,
            ),
            sa.Column("calibrated_by_lab", sa.String(length=120), nullable=False),
            sa.Column("certificate_number", sa.String(length=80), nullable=False),
            sa.Column("calibrated_on", sa.Date(), nullable=False),
            sa.Column("next_due_on", sa.Date(), nullable=False),
            sa.Column("drift_deviation_pct", sa.Float(), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("recorded_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    for tbl in (
        "academy_toolkit_calibration_logs",
        "academy_toolkit_assets",
        "academy_practical_signoffs",
        "academy_enrollments",
        "academy_courses",
    ):
        if _table_exists(op.get_bind(), tbl):
            op.drop_table(tbl)
