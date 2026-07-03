"""Initial schema — QualityOps five core tables

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    evaluation_status = sa.Enum(
        "pending",
        "running",
        "completed",
        "failed",
        name="evaluation_status",
    )

    evaluator_run_status = sa.Enum(
        "completed",
        "failed",
        "skipped",
        name="evaluator_run_status",
    )

    verdict_choice = sa.Enum(
        "approve",
        "warn",
        "retry",
        "escalate",
        "reject",
        name="verdict_choice",
    )

    op.create_table(
        "quality_policies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("use_case", sa.String(100), nullable=False),
        sa.Column("policy_json", JSONB, nullable=False),
        sa.Column("version", sa.Integer, nullable=False, server_default=sa.text("1")),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_quality_policies_use_case",
        "quality_policies",
        ["use_case"],
    )

    op.create_table(
        "quality_evaluation_requests",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", UUID(as_uuid=True), nullable=False),
        sa.Column(
            "policy_id",
            UUID(as_uuid=True),
            sa.ForeignKey("quality_policies.id"),
            nullable=True,
        ),
        sa.Column("request_payload", JSONB, nullable=False),
        sa.Column(
            "status",
            evaluation_status,
            nullable=False,
            server_default=sa.text("'pending'"),
        ),
        sa.Column(
            "simulation_mode",
            sa.Boolean,
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_quality_evaluation_requests_job_id",
        "quality_evaluation_requests",
        ["job_id"],
    )

    op.create_table(
        "evaluator_runs",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "evaluation_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("quality_evaluation_requests.id"),
            nullable=False,
        ),
        sa.Column("evaluator_type", sa.String(50), nullable=False),
        sa.Column(
            "evaluator_version",
            sa.String(20),
            nullable=False,
            server_default=sa.text("'1.0.0'"),
        ),
        sa.Column(
            "policy_version",
            sa.Integer,
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "result_json",
            JSONB,
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column(
            "status",
            evaluator_run_status,
            nullable=False,
            server_default=sa.text("'completed'"),
        ),
        sa.Column("runtime_ms", sa.Integer, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_evaluator_runs_evaluation_request_id",
        "evaluator_runs",
        ["evaluation_request_id"],
    )

    op.create_table(
        "quality_verdicts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "evaluation_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("quality_evaluation_requests.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("scores_json", JSONB, nullable=False),
        sa.Column("verdict", verdict_choice, nullable=False),
        sa.Column(
            "reason_codes",
            JSONB,
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("recommended_next_action", sa.String(100), nullable=False),
        sa.Column("explanation", sa.Text, nullable=False),
        sa.Column(
            "policy_version",
            sa.Integer,
            nullable=False,
            server_default=sa.text("1"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_quality_verdicts_evaluation_request_id",
        "quality_verdicts",
        ["evaluation_request_id"],
    )

    op.create_table(
        "quality_overrides",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "evaluation_request_id",
            UUID(as_uuid=True),
            sa.ForeignKey("quality_evaluation_requests.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("original_verdict", verdict_choice, nullable=False),
        sa.Column("override_verdict", verdict_choice, nullable=False),
        sa.Column("override_reason", sa.Text, nullable=False),
        sa.Column("reviewer_id", sa.String(100), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index(
        "ix_quality_overrides_evaluation_request_id",
        "quality_overrides",
        ["evaluation_request_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_quality_overrides_evaluation_request_id", table_name="quality_overrides")
    op.drop_table("quality_overrides")

    op.drop_index("ix_quality_verdicts_evaluation_request_id", table_name="quality_verdicts")
    op.drop_table("quality_verdicts")

    op.drop_index("ix_evaluator_runs_evaluation_request_id", table_name="evaluator_runs")
    op.drop_table("evaluator_runs")

    op.drop_index("ix_quality_evaluation_requests_job_id", table_name="quality_evaluation_requests")
    op.drop_table("quality_evaluation_requests")

    op.drop_index("ix_quality_policies_use_case", table_name="quality_policies")
    op.drop_table("quality_policies")

    op.execute("DROP TYPE IF EXISTS verdict_choice")
    op.execute("DROP TYPE IF EXISTS evaluator_run_status")
    op.execute("DROP TYPE IF EXISTS evaluation_status")