"""
QualityOps API Routes

Endpoints:
  POST   /api/qualityops/evaluations              — create evaluation
  GET    /api/qualityops/evaluations              — list evaluations
  GET    /api/qualityops/evaluations/{id}         — get evaluation detail
  POST   /api/qualityops/evaluations/{id}/override — human override
  POST   /api/qualityops/simulate                 — run seeded sample
  GET    /api/qualityops/policies                 — list policies
  PATCH  /api/qualityops/policies/{policy_id}     — update policy
  GET    /api/qualityops/sample-jobs              — list available sample job IDs
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.quality import (
    EvaluationRequestCreate,
    EvaluationAcceptResponse,
    EvaluationResponse,
    EvaluationListResponse,
    EvaluationListItem,
    OverrideRequest,
    OverrideResponse,
    SimulateRequest,
    SimulateResponse,
    PolicyOut,
    PolicyUpdate,
    EvaluatorRunOut,
    VerdictOut,
    OverrideOut,
    DimensionScores,
)
from app.services.evaluation_service import (
    create_evaluation,
    get_evaluation,
    list_evaluations,
    override_verdict,
    run_simulation,
    get_policy,
    update_policy,
)
from app.seed.seed_data import SAMPLE_JOBS

router = APIRouter(prefix="/api/qualityops", tags=["QualityOps"])


# ---------------------------------------------------------------------------
# POST /evaluations — create and run an evaluation
# ---------------------------------------------------------------------------

@router.post(
    "/evaluations",
    response_model=EvaluationAcceptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a job for quality evaluation",
)
def post_evaluation(
    body: EvaluationRequestCreate,
    db: Session = Depends(get_db),
):
    payload = body.model_dump()
    # Serialise brand_rules to plain dict for storage
    if payload.get("brand_rules") and hasattr(payload["brand_rules"], "model_dump"):
        payload["brand_rules"] = payload["brand_rules"].model_dump()
    payload["job_id"] = str(payload["job_id"])

    try:
        eval_req = create_evaluation(db, payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        )

    return EvaluationAcceptResponse(
        evaluation_request_id=eval_req.id,
        status=eval_req.status.value,
        message="Evaluation completed synchronously",
    )


# ---------------------------------------------------------------------------
# GET /evaluations — list evaluations
# ---------------------------------------------------------------------------

@router.get(
    "/evaluations",
    response_model=EvaluationListResponse,
    summary="List all evaluations with optional verdict filter",
)
def get_evaluations(
    verdict: Optional[str] = Query(None, description="Filter by verdict"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    allowed_verdicts = {"approve", "warn", "retry", "escalate", "reject"}
    if verdict and verdict not in allowed_verdicts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid verdict filter. Must be one of: {', '.join(sorted(allowed_verdicts))}",
        )

    try:
        total, items = list_evaluations(db, limit=limit, offset=offset, verdict_filter=verdict)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    list_items = []
    for item in items:
        verdict_val = item.verdict.verdict.value if item.verdict else None
        reason_codes = item.verdict.reason_codes if item.verdict else []
        list_items.append(
            EvaluationListItem(
                evaluation_request_id=item.id,
                job_id=item.job_id,
                use_case=item.request_payload.get("use_case", ""),
                status=item.status.value,
                simulation_mode=item.simulation_mode,
                verdict=verdict_val,
                reason_codes=reason_codes,
                created_at=item.created_at,
            )
        )

    return EvaluationListResponse(total=total, items=list_items)


# ---------------------------------------------------------------------------
# GET /evaluations/{id} — get evaluation detail
# ---------------------------------------------------------------------------

@router.get(
    "/evaluations/{evaluation_id}",
    response_model=EvaluationResponse,
    summary="Get full evaluation detail including scores and verdict",
)
def get_evaluation_detail(
    evaluation_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    eval_req = get_evaluation(db, evaluation_id)
    if not eval_req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Evaluation {evaluation_id} not found",
        )

    return _build_evaluation_response(eval_req)


# ---------------------------------------------------------------------------
# POST /evaluations/{id}/override — human reviewer override
# ---------------------------------------------------------------------------

@router.post(
    "/evaluations/{evaluation_id}/override",
    response_model=OverrideResponse,
    summary="Override the system verdict with a reviewer decision",
)
def post_override(
    evaluation_id: uuid.UUID,
    body: OverrideRequest,
    db: Session = Depends(get_db),
):
    try:
        override = override_verdict(
            db=db,
            eval_id=evaluation_id,
            override_verdict_str=body.override_verdict,
            override_reason=body.override_reason,
            reviewer_id=body.reviewer_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return OverrideResponse(
        evaluation_request_id=evaluation_id,
        status="overridden",
        original_verdict=override.original_verdict.value,
        override_verdict=override.override_verdict.value,
    )


# ---------------------------------------------------------------------------
# POST /simulate — run a seeded sample job
# ---------------------------------------------------------------------------

@router.post(
    "/simulate",
    response_model=SimulateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run evaluation against a seeded sample job",
)
def post_simulate(
    body: SimulateRequest,
    db: Session = Depends(get_db),
):
    brand_rules = None
    if body.override_brand_rules:
        brand_rules = body.override_brand_rules.model_dump()

    try:
        eval_req = run_simulation(
            db=db,
            sample_job_id=body.sample_job_id,
            override_brand_rules=brand_rules,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return SimulateResponse(
        evaluation_request_id=eval_req.id,
        sample_job_id=body.sample_job_id,
        status=eval_req.status.value,
    )


# ---------------------------------------------------------------------------
# GET /sample-jobs — list available sample job IDs
# ---------------------------------------------------------------------------

@router.get(
    "/sample-jobs",
    summary="List all seeded sample job IDs available for simulation",
)
def get_sample_jobs():
    return {
        "sample_jobs": [
            {
                "sample_job_id": key,
                "use_case": val.get("use_case"),
                "provider": val.get("provider"),
                "target_platform": val.get("target_platform"),
            }
            for key, val in SAMPLE_JOBS.items()
        ]
    }


# ---------------------------------------------------------------------------
# GET /policies — list all policies
# ---------------------------------------------------------------------------

@router.get(
    "/policies",
    response_model=list[PolicyOut],
    summary="List all quality policies",
)
def get_policies(db: Session = Depends(get_db)):
    from app.models.quality import QualityPolicy
    policies = (
        db.query(QualityPolicy)
        .filter(QualityPolicy.is_active == True)
        .order_by(QualityPolicy.use_case)
        .all()
    )
    return [PolicyOut.model_validate(p) for p in policies]


# ---------------------------------------------------------------------------
# PATCH /policies/{policy_id} — update a policy
# ---------------------------------------------------------------------------

@router.patch(
    "/policies/{policy_id}",
    response_model=PolicyOut,
    summary="Update a quality policy (increments version)",
)
def patch_policy(
    policy_id: uuid.UUID,
    body: PolicyUpdate,
    db: Session = Depends(get_db),
):
    try:
        policy = update_policy(db, policy_id, body.policy_json)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return PolicyOut.model_validate(policy)


# ---------------------------------------------------------------------------
# GET /stats — quick verdict distribution stats
# ---------------------------------------------------------------------------

@router.get("/stats", summary="Verdict distribution stats")
def get_stats(db: Session = Depends(get_db)):
    from sqlalchemy import func
    from app.models.quality import QualityVerdict
    rows = (
        db.query(QualityVerdict.verdict, func.count(QualityVerdict.id))
        .group_by(QualityVerdict.verdict)
        .all()
    )
    return {
        "verdict_distribution": {row[0].value: row[1] for row in rows}
    }


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _build_evaluation_response(eval_req) -> EvaluationResponse:
    verdict_out = None
    if eval_req.verdict:
        v = eval_req.verdict
        verdict_out = VerdictOut(
            id=v.id,
            scores=DimensionScores(**v.scores_json),
            verdict=v.verdict.value,
            reason_codes=v.reason_codes,
            recommended_next_action=v.recommended_next_action,
            explanation=v.explanation,
            policy_version=v.policy_version,
            created_at=v.created_at,
        )

    override_out = None
    if eval_req.override:
        o = eval_req.override
        override_out = OverrideOut(
            id=o.id,
            original_verdict=o.original_verdict.value,
            override_verdict=o.override_verdict.value,
            override_reason=o.override_reason,
            reviewer_id=o.reviewer_id,
            created_at=o.created_at,
        )

    runs_out = []
    for run in eval_req.evaluator_runs:
        runs_out.append(
            EvaluatorRunOut(
                id=run.id,
                evaluator_type=run.evaluator_type,
                evaluator_version=run.evaluator_version,
                policy_version=run.policy_version,
                status=run.status.value,
                result_json=run.result_json,
                runtime_ms=run.runtime_ms,
                created_at=run.created_at,
            )
        )

    return EvaluationResponse(
        evaluation_request_id=eval_req.id,
        job_id=eval_req.job_id,
        use_case=eval_req.request_payload.get("use_case", ""),
        status=eval_req.status.value,
        simulation_mode=eval_req.simulation_mode,
        created_at=eval_req.created_at,
        completed_at=eval_req.completed_at,
        verdict=verdict_out,
        override=override_out,
        evaluator_runs=runs_out,
    )
