"""Synthetic multi-branch historical dataset generator (Section 4.3)."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

OUTPUT_CSV = Path(__file__).resolve().parent / "branch_data.csv"

BRANCH_PROFILES = {
    "BR_01": {"base_wait": 24, "staff_range": (4, 7), "weight": 0.48},
    "BR_02": {"base_wait": 8, "staff_range": (5, 8), "weight": 0.24},
    "BR_03": {"base_wait": 16, "staff_range": (4, 7), "weight": 0.28},
}

SERVICE_CATEGORIES = [
    "KYC_UPDATE",
    "PASSBOOK_CHEQUE",
    "ACCOUNT_ENQUIRY",
    "CASH_DEPOSIT_WITHDRAWAL",
    "LOAN_WEALTH",
    "FRAUD_DISPUTE",
]

SERVICE_WEIGHTS = [0.26, 0.24, 0.18, 0.18, 0.09, 0.05]

SERVICE_DURATION_RANGES = {
    "KYC_UPDATE": (6, 14),
    "PASSBOOK_CHEQUE": (3, 8),
    "ACCOUNT_ENQUIRY": (3, 9),
    "CASH_DEPOSIT_WITHDRAWAL": (2, 7),
    "LOAN_WEALTH": (12, 25),
    "FRAUD_DISPUTE": (10, 22),
}

NEGATIVE_COMMENTS = [
    "Counter 3 scanner froze twice while waiting 35 minutes.",
    "KYC biometric scanner was slow and line did not move for 30 mins.",
    "Too many people waiting just for passbook printing.",
    "Had to wait 40 minutes just to update my phone number.",
    "Only one counter open during lunch rush and queue barely moved.",
    "Routine cheque book and address update visitors blocked the main line.",
    "Priority desk had a 25 minute wait for loan documentation.",
    "Counter 2 staff seemed overwhelmed with balance and statement requests.",
]

POSITIVE_COMMENTS = [
    "Quick teller service and clear queue display.",
    "Staff handled my transaction smoothly in under 10 minutes.",
    "Used the digital self-service option and saved a long wait.",
    "Priority loan advisor was helpful and well prepared.",
    "Clean branch and polite counter staff.",
]


def generate_branch_dataset(num_rows: int = 520, seed: int = 42) -> pd.DataFrame:
    """Generate 400-600 synthetic historical visit rows across 14 days."""
    rng = np.random.default_rng(seed)
    end_date = datetime(2026, 12, 14, 9, 0, 0)
    start_date = end_date - timedelta(days=13)

    branch_ids = list(BRANCH_PROFILES.keys())
    branch_weights = [BRANCH_PROFILES[b]["weight"] for b in branch_ids]

    rows: list[dict] = []
    for idx in range(1, num_rows + 1):
        day_offset = int(rng.integers(0, 14))
        visit_day = start_date + timedelta(days=day_offset)
        hour = int(rng.integers(9, 17))
        minute = int(rng.choice([0, 30]))
        ts = visit_day.replace(hour=hour, minute=minute, second=0)

        branch_id = str(rng.choice(branch_ids, p=branch_weights))
        profile = BRANCH_PROFILES[branch_id]

        is_monday = ts.weekday() == 0
        is_lunch_surge = 13 <= hour <= 14
        staff_drop = bool(rng.random() < 0.14)

        low_s, high_s = profile["staff_range"]
        staff_on_duty = int(rng.integers(low_s, high_s + 1))
        if staff_drop:
            staff_on_duty = max(4, staff_on_duty - 1)

        tier = str(rng.choice(["REGULAR", "SENIOR", "VIP"], p=[0.74, 0.16, 0.10]))
        service_category = str(rng.choice(SERVICE_CATEGORIES, p=SERVICE_WEIGHTS))

        if service_category in ("PASSBOOK_CHEQUE", "ACCOUNT_ENQUIRY"):
            digitally_resolvable = True
        elif service_category == "KYC_UPDATE":
            digitally_resolvable = bool(rng.random() < 0.72)
        else:
            digitally_resolvable = False

        appointment_booked = bool(rng.random() < (0.55 if service_category == "LOAN_WEALTH" else 0.22))

        wait_val = float(profile["base_wait"])
        if is_lunch_surge:
            wait_val *= 1.45
        if is_monday:
            wait_val *= 1.22
        if staff_drop:
            wait_val *= 1.25
        wait_val *= 6.0 / max(staff_on_duty, 1)
        if appointment_booked:
            wait_val *= 0.75
        wait_val += float(rng.normal(0.0, 4.0))
        wait_time_mins = int(np.clip(round(wait_val), 3, 58))

        dur_low, dur_high = SERVICE_DURATION_RANGES[service_category]
        service_duration_mins = int(rng.integers(dur_low, dur_high + 1))

        if wait_time_mins >= 28:
            feedback_rating = int(rng.choice([1, 2, 3], p=[0.45, 0.40, 0.15]))
        elif wait_time_mins >= 15:
            feedback_rating = int(rng.choice([2, 3, 4], p=[0.25, 0.45, 0.30]))
        else:
            feedback_rating = int(rng.choice([4, 5], p=[0.45, 0.55]))

        if feedback_rating <= 3:
            feedback_comment = str(rng.choice(NEGATIVE_COMMENTS))
        else:
            feedback_comment = str(rng.choice(POSITIVE_COMMENTS))

        cust_num = int(rng.integers(1, 250))
        rows.append(
            {
                "visit_id": f"VIS_{idx:04d}",
                "timestamp": ts.isoformat(timespec="seconds"),
                "branch_id": branch_id,
                "customer_id": f"CUST_{cust_num:03d}",
                "customer_tier": tier,
                "service_category": service_category,
                "digitally_resolvable": digitally_resolvable,
                "appointment_booked": appointment_booked,
                "staff_on_duty": staff_on_duty,
                "wait_time_mins": wait_time_mins,
                "service_duration_mins": service_duration_mins,
                "feedback_rating": feedback_rating,
                "feedback_comment": feedback_comment,
            }
        )

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    df["visit_id"] = [f"VIS_{i:04d}" for i in range(1, len(df) + 1)]
    return df


def main() -> None:
    df = generate_branch_dataset()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Generated {len(df)} rows at {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
