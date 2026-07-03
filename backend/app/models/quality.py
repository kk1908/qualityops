"""
ORM models for QualityOps.

Tables:
  quality_policies            — threshold configs per use case
  quality_evaluation_requests — one row per inbound evaluation call
  evaluator_runs              — one row per evaluator execution
  quality_verdicts            — final scored verdict per evaluation
  quality_overrides           — human reviewer overrides
"""

import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, Integer, Text, DateTime,
    ForeignKey, Enum as SAEnum, Float,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import enum

from app.database import Base


def _utcnow():
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class EvaluationStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class VerdictChoice(str, enum.Enum):
    approve = "approve"
    warn = "warn"
    retry = "retry"
    escalate = "escalate"
    reject = "reject"


class EvaluatorRunStatus(str, enum.Enum):
    completed = "completed"
    failed = "failed"
    skipped = "skipped"


# ---------------------------------------------------------------------------
# quality_policies
# ---------------------------------------------------------------------------

class QualityPolicy(Base):
    __tablename__ = "quality_policies"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    use_case = Column(String(100), nullable=False, index=True)
    policy_json = Column(JSONB, nullable=False)
    version = Column(Integer, nullable=False, default=1)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow)

    evaluation_requests = relationship(
        "QualityEvaluationRequest", back_populates="policy"
    )

    def __repr__(self):
        return f"<QualityPolicy use_case={self.use_case!r} v{self.version}>"


# ---------------------------------------------------------------------------
# quality_evaluation_requests
# ---------------------------------------------------------------------------

class QualityEvaluationRequest(Base):
    __tablename__ = "quality_evaluation_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    policy_id = Column(UUID(as_uuid=True), ForeignKey("quality_policies.id"), nullable=True)
    request_payload = Column(JSONB, nullable=False)
    status = Column(
        SAEnum(EvaluationStatus, name="evaluation_status"),
        nullable=False,
        default=EvaluationStatus.pending,
    )
    simulation_mode = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    policy = relationship("QualityPolicy", back_populates="evaluation_requests")
    evaluator_runs = relationship(
        "EvaluatorRun", back_populates="evaluation_request", cascade="all, delete-orphan"
    )
    verdict = relationship(
        "QualityVerdict",
        back_populates="evaluation_request",
        uselist=False,
        cascade="all, delete-orphan",
    )
    override = relationship(
        "QualityOverride",
        back_populates="evaluation_request",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<QualityEvaluationRequest id={self.id} status={self.status}>"


# ---------------------------------------------------------------------------
# evaluator_runs
# ---------------------------------------------------------------------------

class EvaluatorRun(Base):
    __tablename__ = "evaluator_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("quality_evaluation_requests.id"),
        nullable=False,
        index=True,
    )
    evaluator_type = Column(String(50), nullable=False)
    evaluator_version = Column(String(20), nullable=False, default="1.0.0")
    policy_version = Column(Integer, nullable=False, default=1)
    result_json = Column(JSONB, nullable=False, default=dict)
    status = Column(
        SAEnum(EvaluatorRunStatus, name="evaluator_run_status"),
        nullable=False,
        default=EvaluatorRunStatus.completed,
    )
    runtime_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

    evaluation_request = relationship(
        "QualityEvaluationRequest", back_populates="evaluator_runs"
    )

    def __repr__(self):
        return f"<EvaluatorRun type={self.evaluator_type!r} status={self.status}>"


# ---------------------------------------------------------------------------
# quality_verdicts
# ---------------------------------------------------------------------------

class QualityVerdict(Base):
    __tablename__ = "quality_verdicts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("quality_evaluation_requests.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    scores_json = Column(JSONB, nullable=False)
    verdict = Column(
        SAEnum(VerdictChoice, name="verdict_choice"),
        nullable=False,
    )
    reason_codes = Column(JSONB, nullable=False, default=list)
    recommended_next_action = Column(String(100), nullable=False)
    explanation = Column(Text, nullable=False)
    policy_version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

    evaluation_request = relationship(
        "QualityEvaluationRequest", back_populates="verdict"
    )

    def __repr__(self):
        return f"<QualityVerdict verdict={self.verdict} eval={self.evaluation_request_id}>"


# ---------------------------------------------------------------------------
# quality_overrides
# ---------------------------------------------------------------------------

class QualityOverride(Base):
    __tablename__ = "quality_overrides"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_request_id = Column(
        UUID(as_uuid=True),
        ForeignKey("quality_evaluation_requests.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    original_verdict = Column(
        SAEnum(VerdictChoice, name="verdict_choice_orig", create_constraint=False),
        nullable=False,
    )
    override_verdict = Column(
        SAEnum(VerdictChoice, name="verdict_choice_override", create_constraint=False),
        nullable=False,
    )
    override_reason = Column(Text, nullable=False)
    reviewer_id = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_utcnow)

    evaluation_request = relationship(
        "QualityEvaluationRequest", back_populates="override"
    )

    def __repr__(self):
        return (
            f"<QualityOverride {self.original_verdict} → {self.override_verdict}>"
        )
