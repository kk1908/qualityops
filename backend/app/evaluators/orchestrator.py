"""
Evaluator Orchestrator

Runs evaluators in order:
  1. MetadataEvaluator   (always)
  2. RulesEvaluator      (always)
  3. AIEvaluator         (when enabled in policy, always in MVP)

Aggregates dimension scores across evaluator results using a
weighted average where each evaluator's contribution is defined
in the policy's "evaluator_weights" block.

Default weights if not set in policy:
  metadata:    0.20
  rules:       0.50
  ai_assisted: 0.30
"""

from __future__ import annotations

from typing import Any

from app.evaluators.base import EvaluatorResult
from app.evaluators.metadata_evaluator import MetadataEvaluator
from app.evaluators.rules_evaluator import RulesEvaluator
from app.evaluators.ai_evaluator import AIEvaluator


_DEFAULT_WEIGHTS = {
    "metadata": 0.20,
    "rules": 0.50,
    "ai_assisted": 0.30,
}

_DIMENSIONS = ["relevance", "publishability", "brand_fit", "edit_burden", "retry_reason_score"]


class EvaluatorOrchestrator:
    """
    Runs all evaluators and aggregates their results into a single
    set of dimension scores.
    """

    def __init__(self):
        self._metadata = MetadataEvaluator()
        self._rules = RulesEvaluator()
        self._ai = AIEvaluator()

    def run(
        self,
        payload: dict[str, Any],
        policy: dict[str, Any],
    ) -> tuple[list[EvaluatorResult], dict[str, float], list[str]]:
        """
        Returns:
          - list of EvaluatorResult objects (one per evaluator)
          - aggregated dimension scores dict
          - combined deduplicated list of reason codes
        """
        evaluators_enabled = policy.get("enabled_evaluators", ["metadata", "rules", "ai_assisted"])
        weights = {**_DEFAULT_WEIGHTS, **policy.get("evaluator_weights", {})}

        results: list[EvaluatorResult] = []

        if "metadata" in evaluators_enabled:
            results.append(self._metadata.evaluate(payload, policy))

        if "rules" in evaluators_enabled:
            results.append(self._rules.evaluate(payload, policy))

        if "ai_assisted" in evaluators_enabled:
            results.append(self._ai.evaluate(payload, policy))

        aggregated = self._aggregate(results, weights)
        all_reason_codes = self._collect_reason_codes(results)

        return results, aggregated, all_reason_codes

    # ------------------------------------------------------------------
    def _aggregate(
        self,
        results: list[EvaluatorResult],
        weights: dict[str, float],
    ) -> dict[str, float]:
        """
        Weighted average per dimension.
        Only includes evaluators that returned a non-None score for
        that dimension. Weights are re-normalised for each dimension.
        """
        aggregated: dict[str, float] = {}

        for dim in _DIMENSIONS:
            total_weight = 0.0
            weighted_sum = 0.0

            for result in results:
                if result.status != "completed":
                    continue
                score = getattr(result, dim, None)
                if score is None:
                    continue
                w = weights.get(result.evaluator_type, 0.25)
                weighted_sum += score * w
                total_weight += w

            if total_weight > 0:
                aggregated[dim] = round(weighted_sum / total_weight, 2)
            else:
                # No evaluator scored this dimension — set neutral 3.0
                aggregated[dim] = 3.0

        return aggregated

    def _collect_reason_codes(self, results: list[EvaluatorResult]) -> list[str]:
        seen: set[str] = set()
        ordered: list[str] = []
        for result in results:
            for code in result.triggered_reason_codes:
                if code not in seen:
                    seen.add(code)
                    ordered.append(code)
        return ordered
