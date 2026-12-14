"""Manager Command Center, branch summary, and health routes (/api/v1/*)."""

from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.ai import generate_branch_advice, get_forecaster
from backend.api.schemas import (
    ApplyActionRequest,
    ApplyActionResponse,
    BranchesListResponse,
    CounterState,
    DashboardKPIs,
    ErrorResponse,
    HealthResponse,
    ManagerDashboardResponse,
    SimulateRequest,
    SimulateResponse,
)
from backend.db import get_state_store

router = APIRouter(prefix="/api/v1", tags=["manager"])


def _is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes", "on")


def _branch_not_found(branch_id: str) -> JSONResponse:
    err = ErrorResponse(
        code="BRANCH_NOT_FOUND",
        message=f"Branch {branch_id} does not exist.",
    )
    return JSONResponse(status_code=404, content=err.model_dump())


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Health check and active AI mode verification."""
    forecaster = get_forecaster()
    store = get_state_store()
    branches = store.get_all_branches_summary()
    return HealthResponse(
        status="ok",
        demo_mode=_is_demo_mode(),
        model_loaded=forecaster.model_loaded,
        active_branches=len(branches),
    )


@router.get("/branches", response_model=BranchesListResponse)
def get_branches() -> BranchesListResponse:
    """Return summary cards for all branches."""
    store = get_state_store()
    return BranchesListResponse(branches=store.get_all_branches_summary())


@router.get("/manager/dashboard/{branch_id}", response_model=ManagerDashboardResponse)
def get_manager_dashboard(branch_id: str) -> ManagerDashboardResponse | JSONResponse:
    """Return live operational state, 2-hour load forecast, feedback insights, and recommendations."""
    store = get_state_store()
    if not store.branch_exists(branch_id):
        return _branch_not_found(branch_id)

    snap = store.get_branch_snapshot(branch_id)
    forecaster = get_forecaster()
    forecast_2h = forecaster.forecast_2h(
        branch_id=branch_id,
        staff_on_duty=snap["active_staff"],
        current_wait_mins=snap["avg_wait_mins"],
        current_total_waiting=snap["total_waiting"],
        surge_delta=snap["surge_delta"],
        staff_delta=snap["staff_delta"],
        slowdown_multiplier=snap["forecast_slowdown"],
        applied_actions=snap["applied_actions"],
    )

    negative_comments = store.get_negative_feedback_comments(branch_id, limit=10)
    advice = generate_branch_advice(
        counters=snap["counters"],
        forecast_2h=forecast_2h,
        negative_comments=negative_comments,
        vip_waiting=snap["vip_waiting"],
    )

    predicted_peak = max((slot["predicted_wait_mins"] for slot in forecast_2h), default=snap["avg_wait_mins"])
    kpis = DashboardKPIs(
        avg_wait_mins=snap["avg_wait_mins"],
        predicted_peak_wait_mins=predicted_peak,
        total_waiting=snap["total_waiting"],
        active_staff=snap["active_staff"],
        digital_deflections_today=snap["digital_deflections_today"],
        vip_waiting=snap["vip_waiting"],
        branch_status=snap["status"],
    )

    counters = [
        CounterState(
            counter_id=c["counter_id"],
            counter_name=c["counter_name"],
            active_staff=c["active_staff"],
            queue_length=c["queue_length"],
            estimated_wait_mins=c["estimated_wait_mins"],
            status=c["status"],
            digitally_resolvable_count=c["digitally_resolvable_count"],
        )
        for c in snap["counters"]
    ]

    return ManagerDashboardResponse(
        branch_id=snap["branch_id"],
        branch_name=snap["branch_name"],
        last_updated=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        active_scenarios=snap["active_scenarios"],
        kpis=kpis,
        counters=counters,
        forecast_2h=forecast_2h,
        feedback_insights=advice["feedback_insights"],
        recommendations=advice["recommendations"],
        recent_kiosk_events=store.get_recent_kiosk_events(branch_id),
    )


@router.post("/manager/apply-action", response_model=ApplyActionResponse)
def post_apply_action(payload: ApplyActionRequest) -> ApplyActionResponse | JSONResponse:
    """Apply a recommended intervention and return immediate before/after metrics."""
    store = get_state_store()
    if not store.branch_exists(payload.branch_id):
        return _branch_not_found(payload.branch_id)

    result = store.apply_action(
        branch_id=payload.branch_id,
        action_id=payload.action_id,
        action_type=payload.action_type,
        params=payload.params,
    )
    return ApplyActionResponse.model_validate(result)


@router.post("/manager/simulate", response_model=SimulateResponse)
def post_simulate(payload: SimulateRequest) -> SimulateResponse | JSONResponse:
    """Trigger synthetic disruption scenarios or reset all branches to baseline."""
    store = get_state_store()
    if not store.branch_exists(payload.branch_id):
        return _branch_not_found(payload.branch_id)

    result = store.simulate_disruption(
        branch_id=payload.branch_id,
        scenario=payload.scenario,
    )
    return SimulateResponse.model_validate(result)
