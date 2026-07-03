"""
Pydantic schemas for QualityOps request/response validation.
All field names match the PRD/TRD JSON contracts exactly.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Shared sub-types
# ---------------------------------------------------------------------------

class BrandRules(BaseModel):
    tone: Optional[str] = None
    avoid_words: list[str] = Field(default_factory=list)
    visual_style: Optional[str] = None
    extra: dict[str, Any] = Field(default_factory=dict)

    class Config:
        extra = "allow"


class DimensionScores(BaseModel):
    relevance: Optional[float] = Field(None, ge=1.0, le=5.0)
    publishability: Optional[float] = Field(None, ge=1.0, le=5.0)
    brand_fit: Optional[float] = Field(None, ge=1.0, le=5.0)
    edit_burden: Optional[float] = Field(None, ge=1.0, le=5.0)
    retry_reason_score: Optional[float] = Field(None, ge=1.0, le=5.0)


# ---------------------------------------------------------------------------
# Evaluation Request (POST /evaluations)
# ---------------------------------------------------------------------------

class EvaluationRequestCreate(BaseModel):
    job_id: uuid.UUID = Field(..., description="Parent job UUID")
    use_case: str = Field(
        ...,
        description="Use case key e.g. article_to_short_video",
        examples=["article_to_short_video"],
    )
    provider: Optional[str] = Field(None, description="Provider name e.g. openai")
    model: Optional[str] = Field(None, description="Model name e.g. sora-2")
    input_summary: Optional[str] = Field(
        None, description="Brief summary of the generation brief"
    )
    output_asset_refs: list[str] = Field(
        ...,
        min_length=1,
        description="Asset reference URIs e.g. asset://preview_01.mp4",
    )
    target_platform: Optional[str] = Field(None, description="linkedin, instagram, etc.")
    brand_rules: Optional[BrandRules] = None
    simulation_mode: bool = Field(
        default=False,
        description="When true the system uses mock scores; no live provider calls",
    )

    @field_validator("use_case")
    @classmethod
    def validate_use_case(cls, v: str) -> str:
        allowed = {
            "article_to_short_video",
            "script_to_social",
            "brand_post_to_promo_video",
            "blog_to_explainer_video",
            "multi_variant_campaign",
        }
        if v not in allowed:
            raise ValueError(
                f"use_case must be one of: {', '.join(sorted(allowed))}"
            )
        return v


# ---------------------------------------------------------------------------
# Simulate Request (POST /simulate)
# ---------------------------------------------------------------------------

class SimulateRequest(BaseModel):
    sample_job_id: str = Field(
        ..., description="Key from the seeded sample jobs e.g. sample_01"
    )
    override_brand_rules: Optional[BrandRules] = None


# ---------------------------------------------------------------------------
# Override Request (POST /evaluations/{id}/override)
# ---------------------------------------------------------------------------

class OverrideRequest(BaseModel):
    override_verdict: str = Field(
        ..., description="New verdict: approve | warn | retry | escalate | reject"
    )
    override_reason: str = Field(
        ..., min_length=5, description="Required explanation for the override"
    )
    reviewer_id: Optional[str] = Field(None, description="Reviewer identifier")

    @field_validator("override_verdict")
    @classmethod
    def validate_verdict(cls, v: str) -> str:
        allowed = {"approve", "warn", "retry", "escalate", "reject"}
        if v not in allowed:
            raise ValueError(f"override_verdict must be one of: {', '.join(sorted(allowed))}")
        return v


# ---------------------------------------------------------------------------
# Evaluator Run (response sub-object)
# ---------------------------------------------------------------------------

class EvaluatorRunOut(BaseModel):
    id: uuid.UUID
    evaluator_type: str
    evaluator_version: str
    policy_version: int
    status: str
    result_json: dict[str, Any]
    runtime_ms: Optional[int]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Verdict (response sub-object)
# ---------------------------------------------------------------------------

class VerdictOut(BaseModel):
    id: uuid.UUID
    scores: DimensionScores
    verdict: str
    reason_codes: list[str]
    recommended_next_action: str
    explanation: str
    policy_version: int
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Override (response sub-object)
# ---------------------------------------------------------------------------

class OverrideOut(BaseModel):
    id: uuid.UUID
    original_verdict: str
    override_verdict: str
    override_reason: str
    reviewer_id: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Evaluation Response (GET /evaluations/{id})
# ---------------------------------------------------------------------------

class EvaluationResponse(BaseModel):
    evaluation_request_id: uuid.UUID
    job_id: uuid.UUID
    use_case: str
    status: str
    simulation_mode: bool
    created_at: datetime
    completed_at: Optional[datetime]

    verdict: Optional[VerdictOut] = None
    override: Optional[OverrideOut] = None
    evaluator_runs: list[EvaluatorRunOut] = Field(default_factory=list)

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Create / Accept Response (immediate response after POST)
# ---------------------------------------------------------------------------

class EvaluationAcceptResponse(BaseModel):
    evaluation_request_id: uuid.UUID
    status: str
    message: str = "Evaluation queued and processing synchronously"


# ---------------------------------------------------------------------------
# Override Response
# ---------------------------------------------------------------------------

class OverrideResponse(BaseModel):
    evaluation_request_id: uuid.UUID
    status: str = "overridden"
    original_verdict: str
    override_verdict: str


# ---------------------------------------------------------------------------
# Simulate Response
# ---------------------------------------------------------------------------

class SimulateResponse(BaseModel):
    evaluation_request_id: uuid.UUID
    sample_job_id: str
    status: str


# ---------------------------------------------------------------------------
# List Response (GET /evaluations)
# ---------------------------------------------------------------------------

class EvaluationListItem(BaseModel):
    evaluation_request_id: uuid.UUID
    job_id: uuid.UUID
    use_case: str
    status: str
    simulation_mode: bool
    verdict: Optional[str] = None
    reason_codes: list[str] = Field(default_factory=list)
    created_at: datetime

    class Config:
        from_attributes = True


class EvaluationListResponse(BaseModel):
    total: int
    items: list[EvaluationListItem]


# ---------------------------------------------------------------------------
# Policy schemas
# ---------------------------------------------------------------------------

class PolicyOut(BaseModel):
    id: uuid.UUID
    use_case: str
    policy_json: dict[str, Any]
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PolicyUpdate(BaseModel):
    policy_json: dict[str, Any]
