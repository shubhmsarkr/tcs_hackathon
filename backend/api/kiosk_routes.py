"""Customer Kiosk routes (/api/v1/kiosk/*)."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.ai import triage_customer_request
from backend.api.schemas import ErrorResponse, TriageRequest, TriageResponse
from backend.db import get_state_store

router = APIRouter(prefix="/api/v1/kiosk", tags=["kiosk"])


@router.post("/triage", response_model=TriageResponse)
def post_kiosk_triage(payload: TriageRequest) -> TriageResponse | JSONResponse:
    """Classify customer request, update queue/deflections, and return routing decision."""
    store = get_state_store()
    if not store.branch_exists(payload.branch_id):
        err = ErrorResponse(
            code="BRANCH_NOT_FOUND",
            message=f"Branch {payload.branch_id} does not exist.",
        )
        return JSONResponse(status_code=404, content=err.model_dump())

    branches_state = store.get_all_branches_state_map()
    result = triage_customer_request(
        branch_id=payload.branch_id,
        customer_tier=payload.customer_tier,
        request_text=payload.request_text,
        branches_state=branches_state,
    )
    store.record_triage_result(payload.branch_id, result)
    return TriageResponse.model_validate(result)
