"""
Metadata Evaluator

Checks required field completeness, output asset references,
duration class, and platform intent signals. Fully deterministic.

Scoring:
  - relevance:      based on input_summary quality and job metadata completeness
  - publishability: penalised if asset refs are missing or look invalid
  - edit_burden:    penalised if critical metadata fields are absent
"""

from __future__ import annotations

from typing import Any

from app.evaluators.base import BaseEvaluator, EvaluatorResult

# URI schemes we accept for asset references
VALID_ASSET_PREFIXES = ("asset://", "https://", "http://", "s3://", "mock://")

# Known target platforms
KNOWN_PLATFORMS = {
    "linkedin", "instagram", "twitter", "x", "facebook",
    "tiktok", "youtube", "youtube_shorts", "internal",
}

# Valid use-case duration classifications (from PRD §6.2)
USE_CASE_DURATION_MAP = {
    "article_to_short_video": "short",
    "script_to_social": "short",
    "brand_post_to_promo_video": "medium",
    "blog_to_explainer_video": "medium",
    "multi_variant_campaign": "variable",
}


class MetadataEvaluator(BaseEvaluator):
    evaluator_type = "metadata"
    version = "1.0.0"

    def run(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        result = EvaluatorResult(
            evaluator_type=self.evaluator_type,
            evaluator_version=self.version,
        )
        issues: list[str] = []
        notes: dict[str, Any] = {}

        # --- Asset refs ---
        asset_refs: list[str] = payload.get("output_asset_refs", [])
        if not asset_refs:
            issues.append("NO_ASSET_REFS")
        else:
            valid_refs = [
                r for r in asset_refs
                if any(r.startswith(p) for p in VALID_ASSET_PREFIXES)
            ]
            notes["asset_refs_count"] = len(asset_refs)
            notes["asset_refs_valid"] = len(valid_refs)
            if len(valid_refs) < len(asset_refs):
                issues.append("INVALID_ASSET_REF_FORMAT")

        # --- Input summary ---
        input_summary: str = payload.get("input_summary") or ""
        notes["input_summary_length"] = len(input_summary)
        if len(input_summary) < 10:
            issues.append("INPUT_SUMMARY_MISSING_OR_SHORT")

        # --- Provider / model ---
        if not payload.get("provider"):
            notes["provider_missing"] = True
        if not payload.get("model"):
            notes["model_missing"] = True

        # --- Target platform ---
        target_platform: str = (payload.get("target_platform") or "").lower()
        notes["target_platform"] = target_platform or "unspecified"
        if target_platform and target_platform not in KNOWN_PLATFORMS:
            issues.append("UNKNOWN_TARGET_PLATFORM")

        # --- Duration class ---
        use_case: str = payload.get("use_case", "")
        expected_duration_class = USE_CASE_DURATION_MAP.get(use_case, "unknown")
        notes["expected_duration_class"] = expected_duration_class

        # --- Derive scores ---
        # Relevance: full credit if input_summary is present, partial otherwise
        if len(input_summary) >= 30:
            result.relevance = 4.5
        elif len(input_summary) >= 10:
            result.relevance = 3.5
        else:
            result.relevance = 2.0

        # Publishability: penalise for missing/invalid assets
        if "NO_ASSET_REFS" in issues:
            result.publishability = 1.5
        elif "INVALID_ASSET_REF_FORMAT" in issues:
            result.publishability = 3.0
        else:
            result.publishability = 4.0

        # Edit burden: penalise for missing metadata
        missing_count = sum(
            1 for flag in ("INPUT_SUMMARY_MISSING_OR_SHORT",) if flag in issues
        )
        if not payload.get("provider"):
            missing_count += 1
        result.edit_burden = max(1.0, 5.0 - missing_count * 0.8)

        result.triggered_reason_codes = issues
        result.notes = notes
        return result
