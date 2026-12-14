"""Smart Gatekeeper Triage Engine (Section 5.2 & 6.3)."""

from __future__ import annotations

import json
import os
from typing import Any, Literal

from pydantic import BaseModel, Field

from backend.ai.fallback_rules import apply_triage_decision_rules, fallback_triage

GEMINI_TIMEOUT_SECONDS = 12.0


class _GeminiTriageClassification(BaseModel):
    """Structured JSON schema returned by Gemini for customer request classification."""

    detected_service: Literal[
        "KYC_UPDATE",
        "PASSBOOK_CHEQUE",
        "ACCOUNT_ENQUIRY",
        "CASH_DEPOSIT_WITHDRAWAL",
        "LOAN_WEALTH",
        "FRAUD_DISPUTE",
    ]
    digitally_resolvable: bool
    is_complex: bool
    headline: str = Field(description="Concise plain-English headline with zero emojis.")
    reasoning: str = Field(description="1-2 sentence plain-English explanation with zero emojis.")


def _is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes", "on")


def _get_gemini_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if key in ("", "your_gemini_api_key_here", "your_api_key_here"):
        return ""
    return key


def _get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"


class TriageEngine:
    """Classifies customer kiosk requests via Gemini structured JSON with deterministic fallback."""

    def triage(
        self,
        branch_id: str,
        customer_tier: str,
        request_text: str,
        branches_state: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        """Classify request and return Section 6.3 triage response dict."""
        if _is_demo_mode():
            return fallback_triage(
                branch_id=branch_id,
                customer_tier=customer_tier,
                request_text=request_text,
                branches_state=branches_state,
            )

        api_key = _get_gemini_api_key()
        if not api_key:
            return fallback_triage(
                branch_id=branch_id,
                customer_tier=customer_tier,
                request_text=request_text,
                branches_state=branches_state,
            )

        try:
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(timeout=int(GEMINI_TIMEOUT_SECONDS * 1000)),
            )

            current_branch = branches_state.get(branch_id, {})
            prompt = (
                "You are a bank branch smart gatekeeper AI. Classify the customer's request into one of the "
                "six service categories: KYC_UPDATE, PASSBOOK_CHEQUE, ACCOUNT_ENQUIRY, "
                "CASH_DEPOSIT_WITHDRAWAL, LOAN_WEALTH, FRAUD_DISPUTE.\n"
                "Set digitally_resolvable=true ONLY for routine self-service tasks (mobile/address/email update, "
                "statement, cheque book, passbook, balance check). Set is_complex=true for loans, wealth "
                "advisory, fraud disputes, legal/deceased/frozen account issues, or multi-part high-value tasks.\n"
                "Do NOT use any emojis in headline or reasoning.\n\n"
                f"Branch ID: {branch_id}\n"
                f"Customer Tier: {customer_tier}\n"
                f"Branch State Summary: {json.dumps(current_branch, default=str)}\n"
                f"Customer Request: {request_text}"
            )

            response = client.models.generate_content(
                model=_get_gemini_model(),
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=_GeminiTriageClassification,
                    temperature=0.1,
                ),
            )

            parsed = json.loads(response.text)
            validated = _GeminiTriageClassification.model_validate(parsed)
            return apply_triage_decision_rules(
                branch_id=branch_id,
                customer_tier=customer_tier,
                request_text=request_text,
                branches_state=branches_state,
                detected_service=validated.detected_service,
                digitally_resolvable=validated.digitally_resolvable,
                is_complex=validated.is_complex,
                headline_override=validated.headline,
                reasoning_override=validated.reasoning,
            )
        except Exception:
            return fallback_triage(
                branch_id=branch_id,
                customer_tier=customer_tier,
                request_text=request_text,
                branches_state=branches_state,
            )


def triage_customer_request(
    branch_id: str,
    customer_tier: str,
    request_text: str,
    branches_state: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Convenience function for FastAPI routes to call triage directly."""
    return TriageEngine().triage(
        branch_id=branch_id,
        customer_tier=customer_tier,
        request_text=request_text,
        branches_state=branches_state,
    )
