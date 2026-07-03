"""
Rules Evaluator

Applies deterministic checks from the loaded quality policy.
Checks brand tone, banned phrases, text density signals,
CTA strength, and other rule-based criteria.

All checks are driven by the policy_json stored in the DB —
no hard-coded business logic beyond the score arithmetic.
"""

from __future__ import annotations

import re
from typing import Any

from app.evaluators.base import BaseEvaluator, EvaluatorResult


class RulesEvaluator(BaseEvaluator):
    evaluator_type = "rules"
    version = "1.0.0"

    def run(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        result = EvaluatorResult(
            evaluator_type=self.evaluator_type,
            evaluator_version=self.version,
        )
        notes: dict[str, Any] = {}
        reason_codes: list[str] = []

        rules = policy.get("rules", {})
        brand_rules_payload = payload.get("brand_rules") or {}

        # --------------------------------------------------------
        # 1. Brand tone check
        # --------------------------------------------------------
        expected_tone = rules.get("expected_tone") or (
            brand_rules_payload.get("tone") if isinstance(brand_rules_payload, dict) else None
        )
        input_summary: str = (payload.get("input_summary") or "").lower()

        brand_fit_score = 4.5  # start optimistic
        if expected_tone:
            tone_signals = rules.get("tone_signals", {})
            positive_signals: list[str] = tone_signals.get(expected_tone, {}).get("positive", [])
            negative_signals: list[str] = tone_signals.get(expected_tone, {}).get("negative", [])

            matches_positive = sum(1 for s in positive_signals if s.lower() in input_summary)
            matches_negative = sum(1 for s in negative_signals if s.lower() in input_summary)

            notes["tone_check"] = {
                "expected": expected_tone,
                "positive_hits": matches_positive,
                "negative_hits": matches_negative,
            }

            if matches_negative > 0:
                brand_fit_score -= matches_negative * 0.8
                reason_codes.append("BRAND_TONE_MISMATCH")
            if matches_positive >= 2:
                brand_fit_score = min(5.0, brand_fit_score + 0.3)

        # --------------------------------------------------------
        # 2. Banned words check
        # --------------------------------------------------------
        avoid_words_policy: list[str] = rules.get("avoid_words", [])
        avoid_words_payload: list[str] = []
        if isinstance(brand_rules_payload, dict):
            avoid_words_payload = brand_rules_payload.get("avoid_words", [])
        all_avoid_words = list({w.lower() for w in avoid_words_policy + avoid_words_payload})

        found_banned: list[str] = []
        check_text = input_summary + " " + " ".join(
            str(v) for v in payload.values() if isinstance(v, str)
        ).lower()

        for word in all_avoid_words:
            if re.search(r"\b" + re.escape(word) + r"\b", check_text):
                found_banned.append(word)

        if found_banned:
            brand_fit_score -= len(found_banned) * 1.0
            reason_codes.append("BRAND_TONE_MISMATCH")
            notes["banned_words_found"] = found_banned

        brand_fit_score = max(1.0, min(5.0, brand_fit_score))
        result.brand_fit = round(brand_fit_score, 2)

        # --------------------------------------------------------
        # 3. Text density / CTA check (heuristics on input_summary)
        # --------------------------------------------------------
        # Rough proxy: if the summary is very long, it likely means
        # the source content is dense (many words → heavy text overlay risk).
        word_count = len(input_summary.split())
        notes["input_word_count"] = word_count

        text_density_threshold = rules.get("text_density_word_threshold", 80)
        publishability_score = 4.5

        if word_count > text_density_threshold:
            reason_codes.append("TEXT_OVERLAY_DENSE")
            publishability_score -= 1.2
            notes["text_density_warning"] = True

        # CTA check — look for weak CTA signals
        cta_weak_indicators = rules.get("cta_weak_indicators", ["learn more", "click here"])
        cta_found = any(c.lower() in input_summary for c in cta_weak_indicators)
        if cta_found:
            reason_codes.append("CTA_WEAK")
            publishability_score -= 0.5
            notes["cta_warning"] = True

        publishability_score = max(1.0, min(5.0, publishability_score))
        result.publishability = round(publishability_score, 2)

        # --------------------------------------------------------
        # 4. Relevance (rules signal: use_case must match asset refs)
        # --------------------------------------------------------
        use_case = payload.get("use_case", "")
        asset_refs = payload.get("output_asset_refs", [])
        relevance_score = 4.0

        # Simple heuristic: if there are multiple refs for a single-output use case
        multi_output_use_cases = {"multi_variant_campaign"}
        single_output_use_cases = {
            "article_to_short_video", "script_to_social",
            "brand_post_to_promo_video", "blog_to_explainer_video",
        }
        if use_case in single_output_use_cases and len(asset_refs) > 3:
            reason_codes.append("UNEXPECTED_ASSET_COUNT")
            relevance_score -= 0.5
        elif use_case in multi_output_use_cases and len(asset_refs) < 2:
            reason_codes.append("LOW_VARIANT_COUNT")
            relevance_score -= 0.8

        relevance_score = max(1.0, min(5.0, relevance_score))
        result.relevance = round(relevance_score, 2)

        # --------------------------------------------------------
        # 5. Edit burden (from rules signal)
        # --------------------------------------------------------
        # Accumulate penalty from all issues found so far
        issue_count = len(reason_codes)
        edit_burden_score = max(1.0, min(5.0, 5.0 - issue_count * 0.6))
        result.edit_burden = round(edit_burden_score, 2)

        # --------------------------------------------------------
        # 6. Retry reason score (inverse of issue severity)
        # --------------------------------------------------------
        blockers = {"BRAND_TONE_MISMATCH", "TEXT_OVERLAY_DENSE", "LOW_RELEVANCE"}
        blocker_hits = len([r for r in reason_codes if r in blockers])
        result.retry_reason_score = max(1.0, min(5.0, 5.0 - blocker_hits * 1.2))

        result.triggered_reason_codes = list(set(reason_codes))
        result.notes = notes
        return result
