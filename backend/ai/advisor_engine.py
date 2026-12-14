"""Explainable Bottleneck & Action Advisor Engine (Section 5.3 & 6.4)."""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.ai.fallback_rules import (
    fallback_advisor,
    generate_fallback_recommendations,
)

GEMINI_TIMEOUT_SECONDS = 12.0


class _FeedbackTheme(BaseModel):
    theme: str = Field(description="Concise root cause theme without emojis.")
    mentions: int = Field(ge=1)
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    sample_quote: str = Field(description="Representative customer quote without emojis.")


class _RecommendationCopy(BaseModel):
    action_type: Literal[
        "REALLOCATE_STAFF",
        "TRIGGER_DIGITAL_DEFLECTION",
        "OPEN_PRIORITY_DESK",
    ]
    title: str = Field(description="Short action title without emojis.")
    plain_english_reason: str = Field(description="Clear operational explanation without emojis.")


class _GeminiAdvisorOutput(BaseModel):
    themes: list[_FeedbackTheme] = Field(min_length=1, max_length=3)
    recommendation_copy: list[_RecommendationCopy] = Field(default_factory=list)


def _is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes", "on")


def _get_gemini_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key in ("", "your_gemini_api_key_here", "your_api_key_here"):
        return ""
    return key


def _get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"


class AdvisorEngine:
    """Extracts feedback root causes and generates ranked operational recommendations."""

    def advise(
        self,
        counters: list[dict[str, Any]],
        forecast_2h: list[dict[str, Any]],
        negative_comments: list[Any],
        vip_waiting: int = 0,
    ) -> dict[str, Any]:
        """Return Section 6.4 feedback_insights and recommendations."""
        trimmed_comments = list(negative_comments or [])[:10]

        if _is_demo_mode():
            return fallback_advisor(
                counters=counters,
                forecast_2h=forecast_2h,
                negative_comments=trimmed_comments,
                vip_waiting=vip_waiting,
            )

        api_key = _get_gemini_api_key()
        if not api_key:
            return fallback_advisor(
                counters=counters,
                forecast_2h=forecast_2h,
                negative_comments=trimmed_comments,
                vip_waiting=vip_waiting,
            )

        try:
            from google import genai
            from google.genai import types

            base_recs = generate_fallback_recommendations(
                counters=counters,
                forecast_2h=forecast_2h,
                vip_waiting=vip_waiting,
            )

            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=int(GEMINI_TIMEOUT_SECONDS * 1000)),
            )

            prompt = (
                "You are a bank branch operations AI advisor.\n"
                "1. Analyze the negative customer feedback comments (rating <= 3) and extract 2-3 concise "
                "root-cause themes with mention counts, severity (HIGH/MEDIUM/LOW), and a sample quote.\n"
                "2. For each candidate action_type in the provided recommendations, write a crisp manager-facing "
                "title and plain_english_reason grounded in the counter wait times, 2-hour forecast, and feedback.\n"
                "Do NOT use any emojis anywhere.\n\n"
                f"Counters: {json.dumps(counters, default=str)}\n"
                f"Forecast 2h: {json.dumps(forecast_2h, default=str)}\n"
                f"Negative Comments: {json.dumps(trimmed_comments, default=str)}\n"
                f"Candidate Actions: {json.dumps([r['action_type'] for r in base_recs])}"
            )

            response = client.models.generate_content(
                model=_get_gemini_model(),
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=_GeminiAdvisorOutput,
                    temperature=0.2,
                ),
            )

            parsed = json.loads(response.text)
            validated = _GeminiAdvisorOutput.model_validate(parsed)

            copy_by_type = {item.action_type: item for item in validated.recommendation_copy}
            for rec in base_recs:
                override = copy_by_type.get(rec["action_type"])
                if override is not None:
                    rec["title"] = override.title
                    rec["plain_english_reason"] = override.plain_english_reason
                rec["applied"] = False

            themes = [th.model_dump() for th in validated.themes[:3]]
            return {
                "feedback_insights": {
                    "negative_comment_count": len(trimmed_comments),
                    "themes": themes,
                },
                "recommendations": base_recs,
            }
        except Exception:
            return fallback_advisor(
                counters=counters,
                forecast_2h=forecast_2h,
                negative_comments=trimmed_comments,
                vip_waiting=vip_waiting,
            )


def generate_branch_advice(
    counters: list[dict[str, Any]],
    forecast_2h: list[dict[str, Any]],
    negative_comments: list[Any],
    vip_waiting: int = 0,
) -> dict[str, Any]:
    """Convenience function for FastAPI routes to call advisor directly."""
    return AdvisorEngine().advise(
        counters=counters,
        forecast_2h=forecast_2h,
        negative_comments=negative_comments,
        vip_waiting=vip_waiting,
    )
