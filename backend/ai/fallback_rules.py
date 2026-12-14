"""Deterministic offline and DEMO_MODE=true rules for triage and manager advisor."""

from __future__ import annotations

import math
import uuid
from typing import Any

BRANCH_TOPOLOGY: dict[str, dict[str, Any]] = {
    "BR_01": {
        "branch_id": "BR_01",
        "branch_name": "MG Road Main Branch",
        "distance_km": 0.0,
    },
    "BR_02": {
        "branch_id": "BR_02",
        "branch_name": "Tech Park Express Branch",
        "distance_km": 2.1,
    },
    "BR_03": {
        "branch_id": "BR_03",
        "branch_name": "West Market Branch",
        "distance_km": 3.8,
    },
}

COUNTER_CONFIG: dict[str, dict[str, Any]] = {
    "CTR_1": {
        "counter_id": "CTR_1",
        "counter_name": "Cash & Teller",
        "service_categories": ["CASH_DEPOSIT_WITHDRAWAL"],
        "base_service_mins": 4.5,
        "token_prefix": "A",
    },
    "CTR_2": {
        "counter_id": "CTR_2",
        "counter_name": "General Enquiries",
        "service_categories": ["ACCOUNT_ENQUIRY", "PASSBOOK_CHEQUE"],
        "base_service_mins": 5.0,
        "token_prefix": "G",
    },
    "CTR_3": {
        "counter_id": "CTR_3",
        "counter_name": "KYC & Documentation",
        "service_categories": ["KYC_UPDATE"],
        "base_service_mins": 8.5,
        "token_prefix": "K",
    },
    "CTR_4": {
        "counter_id": "CTR_4",
        "counter_name": "Loans & Priority Desk",
        "service_categories": ["LOAN_WEALTH", "FRAUD_DISPUTE"],
        "base_service_mins": 15.0,
        "token_prefix": "VIP",
    },
}

SERVICE_TO_COUNTER: dict[str, str] = {
    "CASH_DEPOSIT_WITHDRAWAL": "CTR_1",
    "ACCOUNT_ENQUIRY": "CTR_2",
    "PASSBOOK_CHEQUE": "CTR_2",
    "KYC_UPDATE": "CTR_3",
    "LOAN_WEALTH": "CTR_4",
    "FRAUD_DISPUTE": "CTR_4",
}


def compute_wait_mins(
    queue_length: int,
    base_service_mins: float,
    active_staff: int,
    slowdown_multiplier: float = 1.0,
) -> int:
    """Shared deterministic wait-time formula from Section 4.4."""
    effective_service_mins = base_service_mins * slowdown_multiplier
    return round((max(queue_length, 0) * effective_service_mins) / max(active_staff, 1))


def counter_status_from_wait(wait_mins: int) -> str:
    """Return GREEN, YELLOW, or RED status based on Section 4.4 thresholds."""
    if wait_mins < 12:
        return "GREEN"
    if wait_mins < 25:
        return "YELLOW"
    return "RED"


def pressure_level_from_wait(wait_mins: int) -> str:
    """Return NORMAL, ELEVATED, or CRITICAL pressure level based on Section 4.4 thresholds."""
    if wait_mins < 12:
        return "NORMAL"
    if wait_mins < 25:
        return "ELEVATED"
    return "CRITICAL"


def _classify_request(request_text: str) -> tuple[str, bool, bool]:
    """Classify customer request into (service_category, digitally_resolvable, is_complex)."""
    text = (request_text or "").lower()

    fraud_keywords = (
        "fraud",
        "scam",
        "unauthorized",
        "dispute",
        "stolen",
        "lost card",
        "chargeback",
        "suspicious",
        "compromised",
    )
    if any(kw in text for kw in fraud_keywords):
        return "FRAUD_DISPUTE", False, True

    loan_keywords = (
        "loan",
        "mortgage",
        "wealth",
        "investment",
        "portfolio",
        "advisory",
        "credit limit",
        "overdraft",
        "business account",
        "lakh",
        "crore",
    )
    if any(kw in text for kw in loan_keywords):
        return "LOAN_WEALTH", False, True

    digital_keywords = (
        "address",
        "mobile",
        "phone",
        "email",
        "statement",
        "cheque book",
        "checkbook",
        "chequebook",
        "passbook",
        "balance",
        "pin reset",
        "netbanking",
        "mobile banking",
    )
    is_digital = any(kw in text for kw in digital_keywords)

    kyc_keywords = (
        "kyc",
        "aadhaar",
        "pan",
        "passport",
        "address",
        "mobile",
        "phone",
        "email",
        "biometric",
        "document",
    )
    if any(kw in text for kw in kyc_keywords):
        # Full in-person KYC/biometric verification is not digital unless routine contact update.
        in_person_kyc = any(kw in text for kw in ("biometric", "passport", "re-kyc", "in-person"))
        return "KYC_UPDATE", is_digital and not in_person_kyc, in_person_kyc

    passbook_keywords = ("passbook", "cheque", "checkbook", "chequebook", "statement")
    if any(kw in text for kw in passbook_keywords):
        return "PASSBOOK_CHEQUE", True, False

    cash_keywords = ("cash", "deposit", "withdraw", "withdrawal", "teller", "draft", "dd", "currency")
    if any(kw in text for kw in cash_keywords):
        return "CASH_DEPOSIT_WITHDRAWAL", False, False

    complex_keywords = ("complex", "closure", "legal", "deceased", "frozen", "blocked", "complaint")
    is_complex = any(kw in text for kw in complex_keywords)
    return "ACCOUNT_ENQUIRY", is_digital and not is_complex, is_complex


def _generate_triage_id() -> str:
    return f"TRG_{uuid.uuid4().hex[:6].upper()}"


def _generate_token(counter_id: str, queue_length: int) -> str:
    prefix = COUNTER_CONFIG.get(counter_id, {}).get("token_prefix", "G")
    number = max(1, queue_length + 1)
    return f"{prefix}-{number:02d}"


def _extract_counter_state(
    branch_state: dict[str, Any],
    counter_id: str,
) -> dict[str, Any]:
    counters = branch_state.get("counters", [])
    if isinstance(counters, dict):
        return counters.get(counter_id, {})
    for ctr in counters:
        if ctr.get("counter_id") == counter_id:
            return ctr
    return {}


def _branch_avg_wait(branch_state: dict[str, Any]) -> int:
    if "avg_wait_mins" in branch_state:
        return int(branch_state["avg_wait_mins"])
    kpis = branch_state.get("kpis", {})
    if "avg_wait_mins" in kpis:
        return int(kpis["avg_wait_mins"])
    counters = branch_state.get("counters", [])
    if isinstance(counters, dict):
        counters = list(counters.values())
    waits = [int(c.get("estimated_wait_mins", 0)) for c in counters]
    return round(sum(waits) / len(waits)) if waits else 0


def _find_redirect_branch(
    current_branch_id: str,
    branches_state: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Find a nearby branch within 5 km with wait < 12 mins."""
    current_dist = float(BRANCH_TOPOLOGY.get(current_branch_id, {}).get("distance_km", 0.0))
    candidates: list[dict[str, Any]] = []

    for bid, state in branches_state.items():
        if bid == current_branch_id:
            continue
        topo = BRANCH_TOPOLOGY.get(bid, {})
        dist = float(state.get("distance_km", topo.get("distance_km", 99.0)))
        if current_branch_id == "BR_01":
            relative_dist = dist
        else:
            relative_dist = abs(dist - current_dist) if dist != current_dist else dist
        if relative_dist > 5.0:
            continue
        wait_mins = _branch_avg_wait(state)
        if wait_mins < 12:
            candidates.append(
                {
                    "branch_id": bid,
                    "branch_name": state.get("branch_name", topo.get("branch_name", bid)),
                    "distance_km": round(relative_dist, 1),
                    "wait_mins": wait_mins,
                }
            )

    if not candidates:
        return None
    candidates.sort(key=lambda b: (b["wait_mins"], b["distance_km"]))
    return candidates[0]


def apply_triage_decision_rules(
    branch_id: str,
    customer_tier: str,
    request_text: str,
    branches_state: dict[str, dict[str, Any]],
    detected_service: str | None = None,
    digitally_resolvable: bool | None = None,
    is_complex: bool | None = None,
    headline_override: str | None = None,
    reasoning_override: str | None = None,
    triage_id: str | None = None,
) -> dict[str, Any]:
    """Apply frozen Section 5.2 decision priority and Section 6.3 output contract."""
    tier = (customer_tier or "REGULAR").upper()
    rule_service, rule_digital, rule_complex = _classify_request(request_text)

    service = detected_service or rule_service
    if service not in SERVICE_TO_COUNTER:
        service = rule_service

    can_deflect = rule_digital if digitally_resolvable is None else bool(digitally_resolvable)
    # Never digitally deflect high-risk or specialist categories.
    if service in ("LOAN_WEALTH", "FRAUD_DISPUTE", "CASH_DEPOSIT_WITHDRAWAL"):
        can_deflect = False

    complex_req = rule_complex if is_complex is None else bool(is_complex)

    current_branch = branches_state.get(branch_id, {})
    target_counter_id = SERVICE_TO_COUNTER[service]
    target_counter = _extract_counter_state(current_branch, target_counter_id)
    target_wait = int(target_counter.get("estimated_wait_mins", _branch_avg_wait(current_branch)))
    target_queue = int(target_counter.get("queue_length", 0))
    branch_wait = _branch_avg_wait(current_branch)
    tid = triage_id or _generate_triage_id()

    # Priority (a): LOAN_WEALTH / FRAUD_DISPUTE, or VIP with complex request -> VIP_FAST_TRACK
    if service in ("LOAN_WEALTH", "FRAUD_DISPUTE") or (tier == "VIP" and complex_req):
        ctr4 = _extract_counter_state(current_branch, "CTR_4")
        ctr4_queue = int(ctr4.get("queue_length", 0))
        ctr4_wait = int(ctr4.get("estimated_wait_mins", 5))
        token = _generate_token("CTR_4", ctr4_queue)
        est_res = min(max(ctr4_wait, 3), 10) if tier == "VIP" else max(ctr4_wait, 5)
        headline = headline_override or f"Priority Fast-Track Token Issued: {token}"
        reasoning = reasoning_override or (
            f"{service.replace('_', ' ').title()} requests require specialist handling and have been "
            "routed directly to the Loans & Priority Desk (Counter 4) ahead of routine queues."
        )
        return {
            "triage_id": tid,
            "branch_id": branch_id,
            "decision": "VIP_FAST_TRACK",
            "detected_service": service,
            "digitally_resolvable": False,
            "token_number": token,
            "assigned_counter_id": "CTR_4",
            "current_branch_wait_mins": branch_wait,
            "estimated_resolution_mins": est_res,
            "headline": headline,
            "reasoning": reasoning,
            "qr_payload": None,
            "redirect_branch": None,
            "queue_updated": True,
        }

    # Priority (b): Digitally resolvable AND current counter wait > 10 mins -> DIGITAL_DEFLECT
    if can_deflect and target_wait > 10:
        ctr_num = target_counter_id.split("_")[-1]
        headline = headline_override or (
            f"Skip the {target_wait}-minute queue - complete this on your phone in 2 minutes"
        )
        reasoning = reasoning_override or (
            f"This request is self-service enabled. Deflecting this visit avoids a {target_queue}-person "
            f"queue at Counter {ctr_num}."
        )
        qr_payload = f"https://bank-selfservice.demo/quick-action?service={service}&ref={tid}"
        return {
            "triage_id": tid,
            "branch_id": branch_id,
            "decision": "DIGITAL_DEFLECT",
            "detected_service": service,
            "digitally_resolvable": True,
            "token_number": None,
            "assigned_counter_id": None,
            "current_branch_wait_mins": target_wait,
            "estimated_resolution_mins": 2,
            "headline": headline,
            "reasoning": reasoning,
            "qr_payload": qr_payload,
            "redirect_branch": None,
            "queue_updated": False,
        }

    # Priority (c): Target counter wait > 25 mins AND nearby branch within 5 km has wait < 12 mins -> REDIRECT_BRANCH
    if target_wait > 25:
        redirect = _find_redirect_branch(branch_id, branches_state)
        if redirect is not None:
            token = _generate_token(target_counter_id, target_queue)
            current_name = current_branch.get(
                "branch_name",
                BRANCH_TOPOLOGY.get(branch_id, {}).get("branch_name", branch_id),
            )
            headline = headline_override or (
                f"Faster service available {redirect['distance_km']} km away ({redirect['wait_mins']} min wait)"
            )
            reasoning = reasoning_override or (
                f"{current_name} has a {target_wait}-minute wait at {COUNTER_CONFIG[target_counter_id]['counter_name']}. "
                f"{redirect['branch_name']} currently has a {redirect['wait_mins']}-minute wait with open counters."
            )
            return {
                "triage_id": tid,
                "branch_id": branch_id,
                "decision": "REDIRECT_BRANCH",
                "detected_service": service,
                "digitally_resolvable": can_deflect,
                "token_number": token,
                "assigned_counter_id": target_counter_id,
                "current_branch_wait_mins": target_wait,
                "estimated_resolution_mins": redirect["wait_mins"],
                "headline": headline,
                "reasoning": reasoning,
                "qr_payload": None,
                "redirect_branch": redirect,
                "queue_updated": True,
            }

    # Priority (d): STANDARD_QUEUE
    token = _generate_token(target_counter_id, target_queue)
    ctr_name = COUNTER_CONFIG[target_counter_id]["counter_name"]
    headline = headline_override or f"Queue Token Issued: {token} ({ctr_name})"
    reasoning = reasoning_override or (
        f"Your request has been routed to {ctr_name} ({target_counter_id}) with an estimated wait "
        f"of {target_wait} minutes."
    )
    return {
        "triage_id": tid,
        "branch_id": branch_id,
        "decision": "STANDARD_QUEUE",
        "detected_service": service,
        "digitally_resolvable": can_deflect,
        "token_number": token,
        "assigned_counter_id": target_counter_id,
        "current_branch_wait_mins": target_wait,
        "estimated_resolution_mins": max(target_wait, 2),
        "headline": headline,
        "reasoning": reasoning,
        "qr_payload": None,
        "redirect_branch": None,
        "queue_updated": True,
    }


def fallback_triage(
    branch_id: str,
    customer_tier: str,
    request_text: str,
    branches_state: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Deterministic offline triage used when DEMO_MODE=true or Gemini fails."""
    return apply_triage_decision_rules(
        branch_id=branch_id,
        customer_tier=customer_tier,
        request_text=request_text,
        branches_state=branches_state,
    )


def _extract_comment_text(item: Any) -> str:
    if isinstance(item, str):
        return item.strip()
    if isinstance(item, dict):
        return str(item.get("feedback_comment") or item.get("comment") or item.get("text") or "").strip()
    return str(item).strip()


def extract_fallback_feedback_insights(negative_comments: list[Any]) -> dict[str, Any]:
    """Extract 2-3 deterministic feedback themes from negative customer comments."""
    comments = [_extract_comment_text(c) for c in (negative_comments or [])[:10]]
    comments = [c for c in comments if c]
    count = len(comments)
    if count == 0:
        return {"negative_comment_count": 0, "themes": []}

    theme_defs = [
        {
            "theme": "Slow KYC Document Scanner at Counter 3",
            "keywords": ("scanner", "biometric", "froze", "freeze", "kyc", "counter 3"),
            "severity": "HIGH",
        },
        {
            "theme": "Routine Passbook & Phone Updates Blocking Queue",
            "keywords": ("passbook", "cheque", "mobile", "phone", "address", "routine", "self-service"),
            "severity": "MEDIUM",
        },
        {
            "theme": "Long Queue Wait & Understaffed Service Counters",
            "keywords": ("wait", "long", "line", "staff", "slow", "delay", "minutes", "moved"),
            "severity": "HIGH",
        },
        {
            "theme": "Priority & Loan Advisory Desk Bottleneck",
            "keywords": ("loan", "vip", "priority", "counter 4", "wealth", "dispute"),
            "severity": "MEDIUM",
        },
    ]

    themes: list[dict[str, Any]] = []
    for tdef in theme_defs:
        matched = [c for c in comments if any(kw in c.lower() for kw in tdef["keywords"])]
        if matched:
            themes.append(
                {
                    "theme": tdef["theme"],
                    "mentions": len(matched),
                    "severity": tdef["severity"],
                    "sample_quote": matched[0],
                }
            )

    if not themes:
        themes.append(
            {
                "theme": "Extended Counter Wait Times",
                "mentions": count,
                "severity": "MEDIUM",
                "sample_quote": comments[0],
            }
        )

    themes.sort(key=lambda t: t["mentions"], reverse=True)
    return {
        "negative_comment_count": count,
        "themes": themes[:3],
    }


def generate_fallback_recommendations(
    counters: list[dict[str, Any]],
    forecast_2h: list[dict[str, Any]] | None = None,
    vip_waiting: int = 0,
    feedback_themes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Generate 1-3 ranked operational recommendations using Section 5.3 & 6.4 rules."""
    recommendations: list[dict[str, Any]] = []
    normalized = [dict(c) for c in counters]

    # 1. REALLOCATE_STAFF: any counter is RED and another has active_staff >= 1 and queue_length <= 3
    red_counters = [
        c for c in normalized
        if c.get("status") == "RED" or int(c.get("estimated_wait_mins", 0)) >= 25
    ]
    donor_counters = [
        c for c in normalized
        if int(c.get("active_staff", 0)) >= 1
        and int(c.get("queue_length", 0)) <= 3
        and c not in red_counters
    ]
    if red_counters and donor_counters:
        target = max(red_counters, key=lambda c: int(c.get("estimated_wait_mins", 0)))
        donor = max(
            donor_counters,
            key=lambda c: (int(c.get("active_staff", 0)), -int(c.get("queue_length", 0))),
        )
        t_id = target["counter_id"]
        d_id = donor["counter_id"]
        t_queue = int(target.get("queue_length", 0))
        t_staff = int(target.get("active_staff", 1))
        t_base = float(
            target.get("base_service_mins", COUNTER_CONFIG.get(t_id, {}).get("base_service_mins", 8.5))
        )
        t_mult = float(target.get("slowdown_multiplier", 1.0))
        if "estimated_wait_mins" in target:
            before_wait = int(target["estimated_wait_mins"])
            if "base_service_mins" in target:
                after_wait = compute_wait_mins(t_queue, t_base, t_staff + 1, t_mult)
            else:
                after_wait = max(1, round(before_wait * (t_staff / (t_staff + 1))))
        else:
            before_wait = compute_wait_mins(t_queue, t_base, t_staff, t_mult)
            after_wait = compute_wait_mins(t_queue, t_base, t_staff + 1, t_mult)

        d_name = donor.get("counter_name", COUNTER_CONFIG.get(d_id, {}).get("counter_name", d_id))
        t_name = target.get("counter_name", COUNTER_CONFIG.get(t_id, {}).get("counter_name", t_id))
        d_wait = int(donor.get("estimated_wait_mins", 5))
        d_queue = int(donor.get("queue_length", 0))
        d_staff = int(donor.get("active_staff", 1))

        scanner_note = ""
        if feedback_themes and any("scanner" in th.get("theme", "").lower() for th in feedback_themes):
            scanner_note = " and recent complaints about slow processing"

        recommendations.append(
            {
                "action_id": f"ACT_REALLOC_{d_id}_{t_id}",
                "action_type": "REALLOCATE_STAFF",
                "priority": "HIGH",
                "title": f"Move 1 Staff Member from {d_name} ({d_id}) to {t_name} ({t_id})",
                "plain_english_reason": (
                    f"{d_id} has {d_staff} staff serving only {d_queue} visitors ({d_wait} min wait), "
                    f"while {t_id} has {t_queue} visitors ({before_wait} min wait){scanner_note}."
                ),
                "projected_wait_before_mins": before_wait,
                "projected_wait_after_mins": after_wait,
                "params": {
                    "from_counter_id": d_id,
                    "to_counter_id": t_id,
                    "staff_count": 1,
                },
                "applied": False,
            }
        )

    # 2. TRIGGER_DIGITAL_DEFLECTION: CTR_2 or CTR_3 has > 8 routine visitors
    deflect_targets: list[dict[str, Any]] = []
    for c in normalized:
        if c.get("counter_id") in ("CTR_2", "CTR_3"):
            routine_count = int(c.get("digitally_resolvable_count", c.get("queue_length", 0)))
            if routine_count > 8:
                deflect_targets.append(c)

    if deflect_targets:
        target_ids = [c["counter_id"] for c in deflect_targets]
        total_routine = sum(int(c.get("digitally_resolvable_count", c.get("queue_length", 0))) for c in deflect_targets)
        avg_before = round(
            sum(int(c.get("estimated_wait_mins", 0)) for c in deflect_targets) / len(deflect_targets)
        )
        deflect_ratio = 0.5
        after_waits: list[int] = []
        for c in deflect_targets:
            cid = c["counter_id"]
            q_len = int(c.get("queue_length", 0))
            routine = int(c.get("digitally_resolvable_count", q_len))
            deflected = math.floor(routine * deflect_ratio)
            new_q = max(0, q_len - deflected)
            if "estimated_wait_mins" in c and "base_service_mins" not in c:
                c_wait = int(c["estimated_wait_mins"])
                after_waits.append(max(1, round(c_wait * (new_q / max(q_len, 1)))))
            else:
                base_m = float(c.get("base_service_mins", COUNTER_CONFIG.get(cid, {}).get("base_service_mins", 6.5)))
                mult = float(c.get("slowdown_multiplier", 1.0))
                after_waits.append(compute_wait_mins(new_q, base_m, int(c.get("active_staff", 1)), mult))
        avg_after = round(sum(after_waits) / len(after_waits))

        recommendations.append(
            {
                "action_id": f"ACT_DEFLECT_{'_'.join(target_ids)}",
                "action_type": "TRIGGER_DIGITAL_DEFLECTION",
                "priority": "HIGH",
                "title": "Activate Digital Kiosk Deflection for Routine KYC & Passbook Visits",
                "plain_english_reason": (
                    f"{total_routine} waiting visitors across {', '.join(target_ids)} have digitally resolvable "
                    "requests (mobile updates, passbooks, cheque books)."
                ),
                "projected_wait_before_mins": avg_before,
                "projected_wait_after_mins": avg_after,
                "params": {
                    "target_counter_ids": target_ids,
                    "deflect_ratio": deflect_ratio,
                },
                "applied": False,
            }
        )

    # 3. OPEN_PRIORITY_DESK: CTR_4 wait > 15 mins or VIP queue >= 2
    ctr4 = next((c for c in normalized if c.get("counter_id") == "CTR_4"), None)
    if ctr4 is not None:
        ctr4_wait = int(ctr4.get("estimated_wait_mins", 0))
        ctr4_queue = int(ctr4.get("queue_length", 0))
        if ctr4_wait > 15 or vip_waiting >= 2 or ctr4_queue >= 2:
            ctr4_staff = int(ctr4.get("active_staff", 1))
            ctr4_base = float(ctr4.get("base_service_mins", 15.0))
            ctr4_mult = float(ctr4.get("slowdown_multiplier", 1.0))
            if "estimated_wait_mins" in ctr4 and "base_service_mins" not in ctr4:
                after_wait = max(1, round(ctr4_wait * (ctr4_staff / (ctr4_staff + 1))))
            else:
                after_wait = compute_wait_mins(ctr4_queue, ctr4_base, ctr4_staff + 1, ctr4_mult)
            recommendations.append(
                {
                    "action_id": "ACT_OPEN_PRIORITY_DESK_CTR4",
                    "action_type": "OPEN_PRIORITY_DESK",
                    "priority": "MEDIUM" if len(recommendations) >= 2 else "HIGH",
                    "title": "Open Secondary Priority & Loan Desk at Counter 4",
                    "plain_english_reason": (
                        f"Counter 4 currently has a {ctr4_wait}-minute wait with {ctr4_queue} specialist/VIP "
                        f"visitors waiting; adding a dedicated officer cuts handling backlog in half."
                    ),
                    "projected_wait_before_mins": ctr4_wait,
                    "projected_wait_after_mins": after_wait,
                    "params": {
                        "counter_id": "CTR_4",
                        "add_staff": 1,
                    },
                    "applied": False,
                }
            )

    # Ensure 1-3 actions when forecast shows elevated/critical peak even if counters are borderline
    if not recommendations and forecast_2h:
        peak_slot = max(forecast_2h, key=lambda s: int(s.get("predicted_wait_mins", 0)))
        peak_wait = int(peak_slot.get("predicted_wait_mins", 0))
        if peak_wait >= 12:
            recommendations.append(
                {
                    "action_id": "ACT_DEFLECT_PROACTIVE",
                    "action_type": "TRIGGER_DIGITAL_DEFLECTION",
                    "priority": "MEDIUM",
                    "title": "Pre-emptively Enable Lobby QR Self-Service Routing",
                    "plain_english_reason": (
                        f"2-hour load forecast projects a peak wait of {peak_wait} minutes at "
                        f"{peak_slot.get('time_label', '+60m')}; early QR deflection keeps queues below 12 minutes."
                    ),
                    "projected_wait_before_mins": peak_wait,
                    "projected_wait_after_mins": max(6, round(peak_wait * 0.65)),
                    "params": {
                        "target_counter_ids": ["CTR_2", "CTR_3"],
                        "deflect_ratio": 0.4,
                    },
                    "applied": False,
                }
            )

    return recommendations[:3]


def fallback_advisor(
    counters: list[dict[str, Any]],
    forecast_2h: list[dict[str, Any]],
    negative_comments: list[Any],
    vip_waiting: int = 0,
) -> dict[str, Any]:
    """Deterministic offline manager advisor used when DEMO_MODE=true or Gemini fails."""
    feedback_insights = extract_fallback_feedback_insights(negative_comments)
    recommendations = generate_fallback_recommendations(
        counters=counters,
        forecast_2h=forecast_2h,
        vip_waiting=vip_waiting,
        feedback_themes=feedback_insights["themes"],
    )
    return {
        "feedback_insights": feedback_insights,
        "recommendations": recommendations,
    }
