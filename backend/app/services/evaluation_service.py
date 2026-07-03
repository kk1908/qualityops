"""
Evaluation Service

Coordinates the full evaluation pipeline:
  1. Load policy for the use case
  2. Create evaluation_request record (pending)
  3. Run EvaluatorOrchestrator
  4. Persist each EvaluatorRun
  5. Run VerdictEngine
  6. Persist QualityVerdict
  7. Update evaluation_request status → completed
  8. Return structured response

All DB writes in a single transaction per evaluation.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.quality import (
    QualityEvaluationRequest,
    QualityPolicy,
    EvaluatorRun,
    QualityVerdict,
    QualityOverride,
    EvaluationStatus,
    VerdictChoice,
    EvaluatorRunStatus,
)
from app.evaluators.orchestrator import EvaluatorOrchestrator
from app.evaluators.base import EvaluatorResult
from app.services.verdict_engine import compute_verdict
from app.seed.seed_data import SAMPLE_JOBS, DEFAULT_POLICY


_orchestrator = EvaluatorOrchestrator()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_evaluation(
    db: Session,
    payload: dict[str, Any],
) -> QualityEvaluationRequest:
    """
    Create and synchronously run a full evaluation.
    Returns the completed QualityEvaluationRequest ORM object.
    """
    # 1. Load policy
    policy_obj = _load_policy(db, payload.get("use_case", ""))
    policy = policy_obj.policy_json if policy_obj else DEFAULT_POLICY

    # 2. Create request record
    eval_req = QualityEvaluationRequest(
        id=uuid.uuid4(),
        job_id=uuid.UUID(str(payload["job_id"])),
        policy_id=policy_obj.id if policy_obj else None,
        request_payload=payload,
        status=EvaluationStatus.running,
        simulation_mode=payload.get("simulation_mode", False),
        created_at=datetime.now(timezone.utc),
    )
    db.add(eval_req)
    db.flush()  # get the ID without committing

    try:
        # 3. Run evaluators
        results, aggregated_scores, reason_codes = _orchestrator.run(payload, policy)

        # 4. Persist evaluator runs
        policy_version = policy_obj.version if policy_obj else 1
        for result in results:
            run = EvaluatorRun(
                id=uuid.uuid4(),
                evaluation_request_id=eval_req.id,
                evaluator_type=result.evaluator_type,
                evaluator_version=result.evaluator_version,
                policy_version=policy_version,
                result_json=result.to_result_json(),
                status=EvaluatorRunStatus(result.status),
                runtime_ms=result.runtime_ms,
            )
            db.add(run)

        # 5. Compute verdict
        verdict_result = compute_verdict(aggregated_scores, reason_codes, policy)

        # 6. Persist verdict
        verdict_obj = QualityVerdict(
            id=uuid.uuid4(),
            evaluation_request_id=eval_req.id,
            scores_json=aggregated_scores,
            verdict=VerdictChoice(verdict_result.verdict),
            reason_codes=verdict_result.reason_codes,
            recommended_next_action=verdict_result.recommended_next_action,
            explanation=verdict_result.explanation,
            policy_version=policy_version,
        )
        db.add(verdict_obj)

        # 7. Update status
        eval_req.status = EvaluationStatus.completed
        eval_req.completed_at = datetime.now(timezone.utc)

    except Exception as exc:
        eval_req.status = EvaluationStatus.failed
        db.add(eval_req)
        db.commit()
        raise RuntimeError(f"Evaluation pipeline failed: {exc}") from exc

    db.commit()
    db.refresh(eval_req)
    return eval_req


def get_evaluation(db: Session, eval_id: uuid.UUID) -> QualityEvaluationRequest | None:
    return db.get(QualityEvaluationRequest, eval_id)


def list_evaluations(
    db: Session,
    limit: int = 50,
    offset: int = 0,
    verdict_filter: str | None = None,
) -> tuple[int, list[QualityEvaluationRequest]]:
    query = db.query(QualityEvaluationRequest)
    if verdict_filter:
        query = query.join(QualityVerdict).filter(
            QualityVerdict.verdict == VerdictChoice(verdict_filter)
        )
    total = query.count()
    items = (
        query.order_by(QualityEvaluationRequest.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return total, items


def override_verdict(
    db: Session,
    eval_id: uuid.UUID,
    override_verdict_str: str,
    override_reason: str,
    reviewer_id: str | None = None,
) -> QualityOverride:
    eval_req = db.get(QualityEvaluationRequest, eval_id)
    if not eval_req:
        raise ValueError(f"Evaluation {eval_id} not found")

    verdict_obj = eval_req.verdict
    if not verdict_obj:
        raise ValueError(f"Evaluation {eval_id} has no verdict yet")

    # Reject duplicate overrides
    if eval_req.override:
        raise ValueError(f"Evaluation {eval_id} has already been overridden")

    override = QualityOverride(
        id=uuid.uuid4(),
        evaluation_request_id=eval_id,
        original_verdict=verdict_obj.verdict,
        override_verdict=VerdictChoice(override_verdict_str),
        override_reason=override_reason,
        reviewer_id=reviewer_id,
    )
    db.add(override)
    db.commit()
    db.refresh(override)
    return override


def run_simulation(
    db: Session,
    sample_job_id: str,
    override_brand_rules: dict[str, Any] | None = None,
) -> QualityEvaluationRequest:
    """Run evaluation against a seeded sample job."""
    if sample_job_id not in SAMPLE_JOBS:
        raise ValueError(
            f"Sample job '{sample_job_id}' not found. "
            f"Available: {', '.join(SAMPLE_JOBS.keys())}"
        )

    sample = SAMPLE_JOBS[sample_job_id].copy()
    sample["simulation_mode"] = True
    if override_brand_rules:
        sample["brand_rules"] = override_brand_rules

    return create_evaluation(db, sample)


def get_policy(db: Session, use_case: str) -> QualityPolicy | None:
    return (
        db.query(QualityPolicy)
        .filter(QualityPolicy.use_case == use_case, QualityPolicy.is_active == True)
        .order_by(QualityPolicy.version.desc())
        .first()
    )


def update_policy(
    db: Session,
    policy_id: uuid.UUID,
    policy_json: dict[str, Any],
) -> QualityPolicy:
    policy = db.get(QualityPolicy, policy_id)
    if not policy:
        raise ValueError(f"Policy {policy_id} not found")
    policy.policy_json = policy_json
    policy.version += 1
    db.commit()
    db.refresh(policy)
    return policy


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _load_policy(db: Session, use_case: str) -> QualityPolicy | None:
    if not use_case:
        return None
    return (
        db.query(QualityPolicy)
        .filter(QualityPolicy.use_case == use_case, QualityPolicy.is_active == True)
        .order_by(QualityPolicy.version.desc())
        .first()
    )
