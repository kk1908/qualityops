"""
Verdict Engine

Applies stored threshold policy to dimension scores and reason codes
to produce a deterministic final verdict.

Policy JSON shape (stored in quality_policies.policy_json):
{
  "thresholds": {
    "approve_min": 4.0,
    "warn_min":    3.0,
    "retry_max_publishability": 2.5,
    "escalate_max_brand_fit": 2.0,
    "reject_max_relevance": 2.0
  },
  "sensitive_brand": false,
  "rules": { ... },
  "enabled_evaluators": ["metadata", "rules", "ai_assisted"],
  "evaluator_weights": {}
}

Verdict priority order (highest wins):
  reject → escalate → retry → warn → approve
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Maps reason codes to human-readable explanation fragments
_REASON_CODE_DESCRIPTIONS: dict[str, str] = {
    "LOW_RELEVANCE": "Output does not match the brief closely enough",
    "TEXT_OVERLAY_DENSE": "Text load is too high for the target format",
    "BRAND_TONE_MISMATCH": "Tone or style does not fit brand rules",
    "LOW_PUBLISHABILITY": "Output requires too much manual rework",
    "ASSET_QUALITY_WEAK": "Visual or composition quality is weak",
    "UNKNOWN_FAILURE_PATTERN": "Failure does not match any known pattern",
    "CTA_WEAK": "Call-to-action is weak or unclear",
    "NO_ASSET_REFS": "No asset references were provided",
    "INVALID_ASSET_REF_FORMAT": "One or more asset references have invalid format",
    "INPUT_SUMMARY_MISSING_OR_SHORT": "Input summary is missing or too brief",
    "UNKNOWN_TARGET_PLATFORM": "Target platform is not a recognised value",
    "UNEXPECTED_ASSET_COUNT": "Unexpected number of asset references for this use case",
    "LOW_VARIANT_COUNT": "Multi-variant use case has fewer variants than expected",
}

# Maps (verdict, primary reason code) → recommended next action
_NEXT_ACTION_MAP: dict[tuple[str, str], str] = {
    ("retry", "LOW_RELEVANCE"): "retry_with_stronger_prompt",
    ("retry", "TEXT_OVERLAY_DENSE"): "shorten_copy_or_change_template",
    ("retry", "BRAND_TONE_MISMATCH"): "adjust_brand_guidance_and_retry",
    ("retry", "LOW_PUBLISHABILITY"): "escalate_or_retry_with_different_route",
    ("retry", "ASSET_QUALITY_WEAK"): "retry_or_route_differently",
    ("escalate", "BRAND_TONE_MISMATCH"): "escalate_to_brand_review",
    ("reject", "LOW_RELEVANCE"): "human_review_or_discard",
    ("warn", "CTA_WEAK"): "minor_edit_cta_then_publish",
    ("warn", "TEXT_OVERLAY_DENSE"): "minor_edit_text_density_then_publish",
}

_DEFAULT_NEXT_ACTIONS: dict[str, str] = {
    "approve": "publish",
    "warn": "minor_edit_then_publish",
    "retry": "retry_generation",
    "escalate": "escalate_to_human_review",
    "reject": "discard_or_human_review",
}


@dataclass
class VerdictResult:
    verdict: str
    reason_codes: list[str]
    recommended_next_action: str
    explanation: str


def compute_verdict(
    scores: dict[str, float],
    reason_codes: list[str],
    policy: dict[str, Any],
) -> VerdictResult:
    """
    Pure function — takes scores + reason codes + policy, returns a VerdictResult.
    No database access. Fully deterministic.
    """
    thresholds = policy.get("thresholds", {})
    sensitive_brand = policy.get("sensitive_brand", False)

    approve_min = float(thresholds.get("approve_min", 4.0))
    warn_min = float(thresholds.get("warn_min", 3.0))
    retry_max_pub = float(thresholds.get("retry_max_publishability", 2.5))
    escalate_max_brand = float(thresholds.get("escalate_max_brand_fit", 2.0))
    reject_max_rel = float(thresholds.get("reject_max_relevance", 2.0))

    relevance = scores.get("relevance", 3.0)
    publishability = scores.get("publishability", 3.0)
    brand_fit = scores.get("brand_fit", 3.0)

    # Blocker codes elevate severity
    blocker_codes = {
        "NO_ASSET_REFS",
        "LOW_RELEVANCE",
        "BRAND_TONE_MISMATCH",
        "LOW_PUBLISHABILITY",
        "ASSET_QUALITY_WEAK",
    }
    has_blocker = bool(set(reason_codes) & blocker_codes)

    # ----- Determine verdict (priority: reject > escalate > retry > warn > approve) -----

    if relevance <= reject_max_rel and has_blocker:
        verdict = "reject"

    elif (brand_fit <= escalate_max_brand) and sensitive_brand:
        verdict = "escalate"

    elif publishability <= retry_max_pub:
        verdict = "retry"

    elif any(
        warn_min < scores.get(d, 0) < approve_min
        for d in ["relevance", "publishability", "brand_fit", "edit_burden", "retry_reason_score"]
    ):
        verdict = "warn"

    else:
        verdict = "warn"

    # ----- Build explanation -----
    explanation_parts = []
    all_scores_str = ", ".join(
        f"{k.replace('_', ' ')}={v:.1f}" for k, v in scores.items()
    )
    explanation_parts.append(f"Scores: {all_scores_str}.")

    if reason_codes:
        code_descriptions = [
            _REASON_CODE_DESCRIPTIONS.get(c, c) for c in reason_codes
        ]
        explanation_parts.append("Issues: " + "; ".join(code_descriptions) + ".")

    if verdict == "approve":
        explanation_parts.append("All five dimensions are above the quality threshold.")
    elif verdict == "warn":
        explanation_parts.append(
            "One or more dimensions are borderline. Minor edits recommended before publishing."
        )
    elif verdict == "retry":
        explanation_parts.append(
            "Publishability is too low for downstream use. Retry or escalate."
        )
    elif verdict == "escalate":
        explanation_parts.append(
            "Brand fit is critically low on a brand-sensitive job. Human review required."
        )
    elif verdict == "reject":
        explanation_parts.append(
            "Relevance is too low and no clear remediation path exists."
        )

    explanation = " ".join(explanation_parts)

    # ----- Recommended next action -----
    primary_code = reason_codes[0] if reason_codes else ""
    next_action = (
        _NEXT_ACTION_MAP.get((verdict, primary_code))
        or _DEFAULT_NEXT_ACTIONS[verdict]
    )

    return VerdictResult(
        verdict=verdict,
        reason_codes=reason_codes,
        recommended_next_action=next_action,
        explanation=explanation,
    )