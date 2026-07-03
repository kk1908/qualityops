"""
Seed data for QualityOps MVP.

Contains:
  - 25 sample jobs (5 per use case)
  - DEFAULT_POLICY (fallback when no DB policy is found)
  - USE_CASE_POLICIES (one per use case, to be seeded into DB)
  - BRAND_RULE_SETS (3 mock brand configurations)
  - SAMPLE_JOBS dict keyed by sample_job_id
"""

from __future__ import annotations
import uuid
from typing import Any

# ---------------------------------------------------------------------------
# Brand rule sets — 3 mock brands
# ---------------------------------------------------------------------------

BRAND_RULE_SETS: dict[str, dict[str, Any]] = {
    "incubrix_default": {
        "tone": "professional",
        "avoid_words": ["clickbait", "guaranteed", "100%", "free money", "hack"],
        "visual_style": "clean_minimal",
        "extra": {"logo_required": True, "color_palette": "navy_white"},
    },
    "startupboost": {
        "tone": "energetic",
        "avoid_words": ["boring", "traditional", "old", "legacy"],
        "visual_style": "bold_colorful",
        "extra": {"logo_required": True, "color_palette": "orange_black"},
    },
    "fintechpro": {
        "tone": "authoritative",
        "avoid_words": [
            "clickbait", "gamble", "risk-free", "guaranteed returns",
            "moon", "to the moon", "yolo",
        ],
        "visual_style": "corporate_clean",
        "extra": {
            "logo_required": True,
            "color_palette": "midnight_blue_gold",
            "sensitive_brand": True,
        },
    },
}

# ---------------------------------------------------------------------------
# Policy definitions — one per use case
# ---------------------------------------------------------------------------

_POLICY_THRESHOLDS_DEFAULT = {
    "approve_min": 4.0,
    "warn_min": 3.0,
    "retry_max_publishability": 2.5,
    "escalate_max_brand_fit": 2.0,
    "reject_max_relevance": 2.0,
}

DEFAULT_POLICY: dict[str, Any] = {
    "thresholds": _POLICY_THRESHOLDS_DEFAULT,
    "sensitive_brand": False,
    "enabled_evaluators": ["metadata", "rules", "ai_assisted"],
    "evaluator_weights": {"metadata": 0.20, "rules": 0.50, "ai_assisted": 0.30},
    "rules": {
        "expected_tone": "professional",
        "avoid_words": ["clickbait", "guaranteed"],
        "tone_signals": {
            "professional": {
                "positive": ["strategic", "insight", "solution", "efficiency"],
                "negative": ["clickbait", "viral", "hack", "insane"],
            },
            "energetic": {
                "positive": ["launch", "grow", "boost", "explosive"],
                "negative": ["boring", "slow", "legacy"],
            },
            "authoritative": {
                "positive": ["proven", "data-driven", "regulatory", "compliance"],
                "negative": ["gamble", "moon", "yolo", "guaranteed"],
            },
        },
        "text_density_word_threshold": 80,
        "cta_weak_indicators": ["learn more", "click here", "find out"],
    },
}

USE_CASE_POLICIES: dict[str, dict[str, Any]] = {
    "article_to_short_video": {
        **DEFAULT_POLICY,
        "thresholds": {
            **_POLICY_THRESHOLDS_DEFAULT,
            "approve_min": 3.8,          # Slightly lower bar for article conversions
        },
        "rules": {
            **DEFAULT_POLICY["rules"],
            "text_density_word_threshold": 60,  # Stricter — short video needs brevity
        },
    },
    "script_to_social": {
        **DEFAULT_POLICY,
        "thresholds": {
            **_POLICY_THRESHOLDS_DEFAULT,
            "approve_min": 4.2,          # Social content must be polished
        },
    },
    "brand_post_to_promo_video": {
        **DEFAULT_POLICY,
        "sensitive_brand": True,
        "thresholds": {
            **_POLICY_THRESHOLDS_DEFAULT,
            "escalate_max_brand_fit": 2.5,   # Escalate earlier for brand jobs
        },
    },
    "blog_to_explainer_video": {
        **DEFAULT_POLICY,
        "thresholds": {
            **_POLICY_THRESHOLDS_DEFAULT,
            "approve_min": 3.5,
        },
        "rules": {
            **DEFAULT_POLICY["rules"],
            "text_density_word_threshold": 100,  # Explainers tolerate more content
        },
    },
    "multi_variant_campaign": {
        **DEFAULT_POLICY,
        "thresholds": {
            **_POLICY_THRESHOLDS_DEFAULT,
            "approve_min": 4.0,
            "warn_min": 3.2,
        },
    },
}

# ---------------------------------------------------------------------------
# 25 Sample Jobs (5 per use case)
# ---------------------------------------------------------------------------

_JOB_IDS = [str(uuid.UUID(int=i)) for i in range(1, 26)]

SAMPLE_JOBS: dict[str, dict[str, Any]] = {
    # ---- article_to_short_video (5 jobs) ----
    "sample_01": {
        "job_id": _JOB_IDS[0],
        "use_case": "article_to_short_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "Article: 'Five strategic insights for SaaS growth in 2025'. "
            "Convert to a 30-second LinkedIn video highlighting efficiency gains."
        ),
        "output_asset_refs": ["asset://preview_sample_01.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_02": {
        "job_id": _JOB_IDS[1],
        "use_case": "article_to_short_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "Blog post on clickbait marketing tactics — guaranteed viral content hacks "
            "for insane growth. Convert to short Instagram reel."
        ),
        "output_asset_refs": ["asset://preview_sample_02.mp4"],
        "target_platform": "instagram",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_03": {
        "job_id": _JOB_IDS[2],
        "use_case": "article_to_short_video",
        "provider": "runway",
        "model": "gen3",
        "input_summary": (
            "Short product launch article about the new solution for data compliance. "
            "Target: LinkedIn carousel video."
        ),
        "output_asset_refs": ["asset://preview_sample_03.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_04": {
        "job_id": _JOB_IDS[3],
        "use_case": "article_to_short_video",
        "provider": "fal",
        "model": "kling-v1",
        "input_summary": (
            "Very brief article. No detail provided about the content scope or audience."
        ),
        "output_asset_refs": [],  # No asset refs — will trigger warning
        "target_platform": "youtube_shorts",
        "brand_rules": None,
        "simulation_mode": True,
    },
    "sample_05": {
        "job_id": _JOB_IDS[4],
        "use_case": "article_to_short_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "In-depth strategic analysis covering regulatory compliance frameworks, "
            "data-driven approaches to enterprise SaaS growth, proven efficiency "
            "improvements from 200+ case studies. Converting to TikTok vertical video "
            "with strong CTA at the end. Learn more to see the full breakdown."
        ),
        "output_asset_refs": ["asset://preview_sample_05a.mp4", "asset://preview_sample_05b.mp4"],
        "target_platform": "tiktok",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },

    # ---- script_to_social (5 jobs) ----
    "sample_06": {
        "job_id": _JOB_IDS[5],
        "use_case": "script_to_social",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "Short script: 'Boost your productivity with our solution. Try it today.'",
        "output_asset_refs": ["asset://preview_sample_06.mp4"],
        "target_platform": "instagram",
        "brand_rules": BRAND_RULE_SETS["startupboost"],
        "simulation_mode": True,
    },
    "sample_07": {
        "job_id": _JOB_IDS[6],
        "use_case": "script_to_social",
        "provider": "runway",
        "model": "gen3-alpha",
        "input_summary": "Script for boring legacy software company. Find out more at our website.",
        "output_asset_refs": ["asset://preview_sample_07.mp4"],
        "target_platform": "twitter",
        "brand_rules": BRAND_RULE_SETS["startupboost"],
        "simulation_mode": True,
    },
    "sample_08": {
        "job_id": _JOB_IDS[7],
        "use_case": "script_to_social",
        "provider": "fal",
        "model": "minimax-video",
        "input_summary": "Launch script: 'Grow explosive results with our bold new platform'",
        "output_asset_refs": ["asset://preview_sample_08.mp4"],
        "target_platform": "instagram",
        "brand_rules": BRAND_RULE_SETS["startupboost"],
        "simulation_mode": True,
    },
    "sample_09": {
        "job_id": _JOB_IDS[8],
        "use_case": "script_to_social",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "Short script without any brand alignment or platform consideration.",
        "output_asset_refs": ["asset://preview_sample_09.mp4"],
        "target_platform": "facebook",
        "brand_rules": None,
        "simulation_mode": True,
    },
    "sample_10": {
        "job_id": _JOB_IDS[9],
        "use_case": "script_to_social",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "Multi-platform script. Strategic positioning for enterprise launch. "
            "Professional tone. Efficiency-focused message for LinkedIn and Instagram."
        ),
        "output_asset_refs": ["asset://preview_sample_10.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },

    # ---- brand_post_to_promo_video (5 jobs) ----
    "sample_11": {
        "job_id": _JOB_IDS[10],
        "use_case": "brand_post_to_promo_video",
        "provider": "runway",
        "model": "gen3",
        "input_summary": "Brand post: 'Introducing our proven, data-driven fintech compliance solution.'",
        "output_asset_refs": ["asset://preview_sample_11.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["fintechpro"],
        "simulation_mode": True,
    },
    "sample_12": {
        "job_id": _JOB_IDS[11],
        "use_case": "brand_post_to_promo_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "Clickbait brand post — guaranteed returns! To the moon! YOLO fintech.",
        "output_asset_refs": ["asset://preview_sample_12.mp4"],
        "target_platform": "instagram",
        "brand_rules": BRAND_RULE_SETS["fintechpro"],
        "simulation_mode": True,
    },
    "sample_13": {
        "job_id": _JOB_IDS[12],
        "use_case": "brand_post_to_promo_video",
        "provider": "fal",
        "model": "kling-v1",
        "input_summary": "Promo video brief for a strategic financial product launch on LinkedIn.",
        "output_asset_refs": ["asset://preview_sample_13.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["fintechpro"],
        "simulation_mode": True,
    },
    "sample_14": {
        "job_id": _JOB_IDS[13],
        "use_case": "brand_post_to_promo_video",
        "provider": "runway",
        "model": "gen3-alpha",
        "input_summary": "",  # Empty summary — triggers metadata warning
        "output_asset_refs": ["asset://preview_sample_14.mp4"],
        "target_platform": "youtube",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_15": {
        "job_id": _JOB_IDS[14],
        "use_case": "brand_post_to_promo_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "Solution-focused brand post. Professional tone. Efficiency insight.",
        "output_asset_refs": ["asset://preview_sample_15.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },

    # ---- blog_to_explainer_video (5 jobs) ----
    "sample_16": {
        "job_id": _JOB_IDS[15],
        "use_case": "blog_to_explainer_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "Blog: 'How AI is transforming data compliance in the enterprise.' "
            "Convert to a 90-second explainer for YouTube."
        ),
        "output_asset_refs": ["asset://preview_sample_16.mp4"],
        "target_platform": "youtube",
        "brand_rules": BRAND_RULE_SETS["fintechpro"],
        "simulation_mode": True,
    },
    "sample_17": {
        "job_id": _JOB_IDS[16],
        "use_case": "blog_to_explainer_video",
        "provider": "fal",
        "model": "stable-video",
        "input_summary": "Blog about startup hacks for explosive viral growth. Click here.",
        "output_asset_refs": ["asset://preview_sample_17.mp4"],
        "target_platform": "tiktok",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_18": {
        "job_id": _JOB_IDS[17],
        "use_case": "blog_to_explainer_video",
        "provider": "runway",
        "model": "gen3",
        "input_summary": (
            "Strategic product explainer blog. Data-driven insight for enterprise buyers. "
            "Regulatory compliance highlights. Professional audience."
        ),
        "output_asset_refs": ["asset://preview_sample_18.mp4"],
        "target_platform": "youtube",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_19": {
        "job_id": _JOB_IDS[18],
        "use_case": "blog_to_explainer_video",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "No real content. Just a test.",
        "output_asset_refs": ["asset://preview_sample_19.mp4"],
        "target_platform": "internal",
        "brand_rules": None,
        "simulation_mode": True,
    },
    "sample_20": {
        "job_id": _JOB_IDS[19],
        "use_case": "blog_to_explainer_video",
        "provider": "replicate",
        "model": "cogvideo",
        "input_summary": (
            "Blog-to-video: efficiency improvements in warehouse logistics. "
            "Solution-focused. Professional narration. B2B audience."
        ),
        "output_asset_refs": ["asset://preview_sample_20.mp4"],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },

    # ---- multi_variant_campaign (5 jobs) ----
    "sample_21": {
        "job_id": _JOB_IDS[20],
        "use_case": "multi_variant_campaign",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "Campaign brief: 3 variants for Q3 product launch. "
            "Professional tone. Strategic messaging. LinkedIn + Instagram."
        ),
        "output_asset_refs": [
            "asset://variant_21a.mp4",
            "asset://variant_21b.mp4",
            "asset://variant_21c.mp4",
        ],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_22": {
        "job_id": _JOB_IDS[21],
        "use_case": "multi_variant_campaign",
        "provider": "runway",
        "model": "gen3",
        "input_summary": "Campaign with only one output asset — missing variants.",
        "output_asset_refs": ["asset://variant_22a.mp4"],  # Too few — triggers warning
        "target_platform": "instagram",
        "brand_rules": BRAND_RULE_SETS["startupboost"],
        "simulation_mode": True,
    },
    "sample_23": {
        "job_id": _JOB_IDS[22],
        "use_case": "multi_variant_campaign",
        "provider": "fal",
        "model": "kling-v1",
        "input_summary": "Explosive growth campaign. Bold launches. Boost results fast.",
        "output_asset_refs": [
            "asset://variant_23a.mp4",
            "asset://variant_23b.mp4",
        ],
        "target_platform": "tiktok",
        "brand_rules": BRAND_RULE_SETS["startupboost"],
        "simulation_mode": True,
    },
    "sample_24": {
        "job_id": _JOB_IDS[23],
        "use_case": "multi_variant_campaign",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": "Campaign brief. Clickbait tone. Guaranteed virality. 100% results.",
        "output_asset_refs": [
            "asset://variant_24a.mp4",
            "asset://variant_24b.mp4",
            "asset://variant_24c.mp4",
        ],
        "target_platform": "facebook",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
    "sample_25": {
        "job_id": _JOB_IDS[24],
        "use_case": "multi_variant_campaign",
        "provider": "openai",
        "model": "sora-2",
        "input_summary": (
            "High-quality multi-variant Q4 campaign. Data-driven insight. "
            "Strategic B2B messaging. Three platform-tailored variants."
        ),
        "output_asset_refs": [
            "asset://variant_25a.mp4",
            "asset://variant_25b.mp4",
            "asset://variant_25c.mp4",
            "asset://variant_25d.mp4",
        ],
        "target_platform": "linkedin",
        "brand_rules": BRAND_RULE_SETS["incubrix_default"],
        "simulation_mode": True,
    },
}
