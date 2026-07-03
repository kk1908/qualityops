"""
Base class for all QualityOps evaluators.
Every evaluator receives a structured payload dict and returns an EvaluatorResult.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvaluatorResult:
    """Structured output from a single evaluator run."""

    evaluator_type: str
    evaluator_version: str = "1.0.0"
    status: str = "completed"          # completed | failed | skipped
    runtime_ms: int = 0

    # Dimension score contributions — None means "not assessed by this evaluator"
    relevance: float | None = None
    publishability: float | None = None
    brand_fit: float | None = None
    edit_burden: float | None = None
    retry_reason_score: float | None = None

    # Reason codes triggered by this evaluator
    triggered_reason_codes: list[str] = field(default_factory=list)

    # Arbitrary structured notes
    notes: dict[str, Any] = field(default_factory=dict)

    error: str | None = None

    def to_result_json(self) -> dict[str, Any]:
        return {
            "evaluator_type": self.evaluator_type,
            "evaluator_version": self.evaluator_version,
            "scores": {
                "relevance": self.relevance,
                "publishability": self.publishability,
                "brand_fit": self.brand_fit,
                "edit_burden": self.edit_burden,
                "retry_reason_score": self.retry_reason_score,
            },
            "triggered_reason_codes": self.triggered_reason_codes,
            "notes": self.notes,
            "error": self.error,
        }


class BaseEvaluator(ABC):
    """Abstract base — all evaluators implement `run()`."""

    evaluator_type: str = "base"
    version: str = "1.0.0"

    def evaluate(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        """Public entry point — wraps run() with timing."""
        start = time.monotonic()
        try:
            result = self.run(payload, policy)
        except Exception as exc:
            result = EvaluatorResult(
                evaluator_type=self.evaluator_type,
                evaluator_version=self.version,
                status="failed",
                error=str(exc),
            )
        result.runtime_ms = int((time.monotonic() - start) * 1000)
        return result

    @abstractmethod
    def run(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        """Override in each concrete evaluator."""
        ...
