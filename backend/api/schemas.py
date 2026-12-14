"""Pydantic v2 request and response schemas matching architecture.md Section 6."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    error: bool = True
    code: str
    message: str


class HealthResponse(BaseModel):
    status: str
    demo_mode: bool
    model_loaded: bool
    active_branches: int


class BranchSummary(BaseModel):
    branch_id: str
    branch_name: str
    distance_km: float
    avg_wait_mins: int
    total_waiting: int
    active_staff: int
    status: Literal["NORMAL", "ELEVATED", "CRITICAL"]


class BranchesListResponse(BaseModel):
    branches: list[BranchSummary]


class TriageRequest(BaseModel):
    branch_id: str
    customer_tier: Literal["REGULAR", "SENIOR", "VIP"] = "REGULAR"
    request_text: str = Field(min_length=1)


class RedirectBranchInfo(BaseModel):
    branch_id: str
    branch_name: str
    distance_km: float
    wait_mins: int


class TriageResponse(BaseModel):
    triage_id: str
    branch_id: str
    decision: Literal["DIGITAL_DEFLECT", "VIP_FAST_TRACK", "REDIRECT_BRANCH", "STANDARD_QUEUE"]
    detected_service: str
    digitally_resolvable: bool
    token_number: str | None = None
    assigned_counter_id: str | None = None
    current_branch_wait_mins: int
    estimated_resolution_mins: int
    headline: str
    reasoning: str
    qr_payload: str | None = None
    redirect_branch: RedirectBranchInfo | None = None
    queue_updated: bool


class DashboardKPIs(BaseModel):
    avg_wait_mins: int
    predicted_peak_wait_mins: int
    total_waiting: int
    active_staff: int
    digital_deflections_today: int
    vip_waiting: int
    branch_status: Literal["NORMAL", "ELEVATED", "CRITICAL"]


class CounterState(BaseModel):
    counter_id: str
    counter_name: str
    active_staff: int
    queue_length: int
    estimated_wait_mins: int
    status: Literal["GREEN", "YELLOW", "RED"]
    digitally_resolvable_count: int


class ForecastSlot(BaseModel):
    time_label: str
    predicted_visitors: int
    predicted_wait_mins: int
    pressure_level: Literal["NORMAL", "ELEVATED", "CRITICAL"]


class FeedbackTheme(BaseModel):
    theme: str
    mentions: int
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    sample_quote: str


class FeedbackInsights(BaseModel):
    negative_comment_count: int
    themes: list[FeedbackTheme]


class RecommendationItem(BaseModel):
    action_id: str
    action_type: Literal["REALLOCATE_STAFF", "TRIGGER_DIGITAL_DEFLECTION", "OPEN_PRIORITY_DESK"]
    priority: Literal["HIGH", "MEDIUM", "LOW"]
    title: str
    plain_english_reason: str
    projected_wait_before_mins: int
    projected_wait_after_mins: int
    params: dict[str, Any]
    applied: bool = False


class KioskEventItem(BaseModel):
    triage_id: str
    timestamp: str
    decision: str
    detected_service: str
    token_number: str | None = None


class ManagerDashboardResponse(BaseModel):
    branch_id: str
    branch_name: str
    last_updated: str
    active_scenarios: list[str]
    kpis: DashboardKPIs
    counters: list[CounterState]
    forecast_2h: list[ForecastSlot]
    feedback_insights: FeedbackInsights
    recommendations: list[RecommendationItem]
    recent_kiosk_events: list[KioskEventItem]


class ApplyActionRequest(BaseModel):
    branch_id: str
    action_id: str
    action_type: Literal["REALLOCATE_STAFF", "TRIGGER_DIGITAL_DEFLECTION", "OPEN_PRIORITY_DESK"]
    params: dict[str, Any] = Field(default_factory=dict)


class ApplyActionResponse(BaseModel):
    applied: bool
    action_id: str
    summary: str
    avg_wait_before_mins: int
    avg_wait_after_mins: int
    wait_reduction_mins: int


class SimulateRequest(BaseModel):
    branch_id: str
    scenario: Literal["LUNCH_SURGE", "STAFF_SHORTAGE", "SCANNER_SLOWDOWN", "RESET"]


class SimulateResponse(BaseModel):
    branch_id: str
    scenario_applied: str
    message: str
    new_avg_wait_mins: int
