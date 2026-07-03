"""
AI-Assisted Evaluator

When OPENAI_API_KEY is configured, calls the OpenAI API with a
structured JSON schema to score the output against a rubric.

When the key is absent (default for MVP), falls back to a
seeded-random deterministic mock scorer that returns realistic
but synthetic scores based on a hash of the payload content.

The fallback produces DETERMINISTIC results for the same input —
the same job will always get the same mock scores, making it
reliable for QA and regression testing.
"""

from __future__ import annotations

import hashlib
import json
import random
from typing import Any

from app.config import get_settings
from app.evaluators.base import BaseEvaluator, EvaluatorResult

# OpenAI Structured Output schema — guaranteed JSON response shape
_RUBRIC_SCHEMA = {
    "type": "object",
    "properties": {
        "relevance": {"type": "number", "minimum": 1, "maximum": 5},
        "publishability": {"type": "number", "minimum": 1, "maximum": 5},
        "brand_fit": {"type": "number", "minimum": 1, "maximum": 5},
        "edit_burden": {"type": "number", "minimum": 1, "maximum": 5},
        "retry_reason_score": {"type": "number", "minimum": 1, "maximum": 5},
        "reason_codes": {"type": "array", "items": {"type": "string"}},
        "explanation": {"type": "string"},
    },
    "required": [
        "relevance", "publishability", "brand_fit",
        "edit_burden", "retry_reason_score", "reason_codes", "explanation",
    ],
    "additionalProperties": False,
}

_SYSTEM_PROMPT = """
You are a video content quality evaluator for a platform called QualityOps.
Score the described video generation job on a 1–5 scale across five dimensions:
  • relevance        — how well the output matches the brief
  • publishability   — readiness to publish with minimal rework
  • brand_fit        — alignment to brand tone and visual intent
  • edit_burden      — estimated human correction needed (5 = minimal edits)
  • retry_reason_score — clarity of retry/escalation path (5 = clear path)

Return ONLY the JSON object matching the required schema. No prose.
""".strip()


class AIEvaluator(BaseEvaluator):
    evaluator_type = "ai_assisted"
    version = "1.0.0"

    def run(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        settings = get_settings()
        if settings.use_ai_evaluator:
            return self._run_openai(payload, policy)
        return self._run_mock(payload, policy)

    # ------------------------------------------------------------------
    # OpenAI path
    # ------------------------------------------------------------------
    def _run_openai(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        try:
            from openai import OpenAI
        except ImportError:
            return self._run_mock(payload, policy)

        settings = get_settings()
        client = OpenAI(api_key=settings.openai_api_key)

        user_message = (
            f"Use case: {payload.get('use_case', 'unknown')}\n"
            f"Provider: {payload.get('provider', 'unknown')}\n"
            f"Model: {payload.get('model', 'unknown')}\n"
            f"Input summary: {payload.get('input_summary', '')}\n"
            f"Asset refs: {payload.get('output_asset_refs', [])}\n"
            f"Target platform: {payload.get('target_platform', 'unknown')}\n"
            f"Brand rules: {json.dumps(payload.get('brand_rules') or {})}\n"
        )

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_message},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "quality_scores",
                    "strict": True,
                    "schema": _RUBRIC_SCHEMA,
                },
            },
            temperature=0.2,
            max_tokens=400,
        )

        raw = response.choices[0].message.content
        data = json.loads(raw)

        result = EvaluatorResult(
            evaluator_type=self.evaluator_type,
            evaluator_version=self.version,
            relevance=round(float(data["relevance"]), 2),
            publishability=round(float(data["publishability"]), 2),
            brand_fit=round(float(data["brand_fit"]), 2),
            edit_burden=round(float(data["edit_burden"]), 2),
            retry_reason_score=round(float(data["retry_reason_score"]), 2),
            triggered_reason_codes=data.get("reason_codes", []),
            notes={"explanation": data.get("explanation", ""), "source": "openai"},
        )
        return result

    # ------------------------------------------------------------------
    # Deterministic mock path — used when no API key is configured
    # ------------------------------------------------------------------
    def _run_mock(self, payload: dict[str, Any], policy: dict[str, Any]) -> EvaluatorResult:
        """
        Derives mock scores from a hash of the input so the same job
        always produces the same result — reliable for regression tests.
        """
        seed_str = json.dumps(
            {
                "use_case": payload.get("use_case"),
                "input_summary": payload.get("input_summary", ""),
                "provider": payload.get("provider"),
                "model": payload.get("model"),
            },
            sort_keys=True,
        )
        seed_int = int(hashlib.md5(seed_str.encode()).hexdigest(), 16) % (2**32)
        rng = random.Random(seed_int)

        def _score(low: float = 2.0, high: float = 5.0) -> float:
            return round(rng.uniform(low, high), 2)

        # Shape scores by use-case quality expectations
        use_case = payload.get("use_case", "")
        if use_case in ("article_to_short_video", "blog_to_explainer_video"):
            # Generally higher quality use cases
            relevance = _score(3.0, 5.0)
            publishability = _score(2.5, 5.0)
            brand_fit = _score(3.0, 5.0)
            edit_burden = _score(2.5, 5.0)
            retry_reason_score = _score(3.0, 5.0)
        else:
            relevance = _score(2.0, 5.0)
            publishability = _score(2.0, 5.0)
            brand_fit = _score(2.0, 5.0)
            edit_burden = _score(2.0, 5.0)
            retry_reason_score = _score(2.0, 5.0)

        reason_codes = []
        if publishability < 3.0:
            reason_codes.append("LOW_PUBLISHABILITY")
        if brand_fit < 2.5:
            reason_codes.append("BRAND_TONE_MISMATCH")
        if relevance < 2.5:
            reason_codes.append("LOW_RELEVANCE")

        return EvaluatorResult(
            evaluator_type=self.evaluator_type,
            evaluator_version=self.version,
            relevance=relevance,
            publishability=publishability,
            brand_fit=brand_fit,
            edit_burden=edit_burden,
            retry_reason_score=retry_reason_score,
            triggered_reason_codes=reason_codes,
            notes={
                "source": "mock_deterministic",
                "seed": seed_int,
                "explanation": (
                    f"Mock AI score for {use_case}. "
                    "Configure OPENAI_API_KEY to enable real evaluation."
                ),
            },
        )
