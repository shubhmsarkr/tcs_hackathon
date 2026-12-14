"""SQLite-backed live branch, counter, feedback, and simulation state store."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from backend.ai import (
    BRANCH_TOPOLOGY,
    COUNTER_CONFIG,
    compute_wait_mins,
    counter_status_from_wait,
    pressure_level_from_wait,
)
from backend.db.database import get_connection, init_db

DEFAULT_CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "branch_data.csv"

INITIAL_BRANCH_SNAPSHOT: dict[str, dict[str, Any]] = {
    "BR_01": {
        "branch_name": "MG Road Main Branch",
        "distance_km": 0.0,
        "digital_deflections_today": 19,
        "vip_waiting": 3,
        "active_scenarios": ["LUNCH_SURGE"],
        "counters": [
            {
                "counter_id": "CTR_1",
                "counter_name": "Cash & Teller",
                "active_staff": 2,
                "queue_length": 2,
                "base_service_mins": 4.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
            {
                "counter_id": "CTR_2",
                "counter_name": "General Enquiries",
                "active_staff": 1,
                "queue_length": 9,
                "base_service_mins": 5.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 9,
            },
            {
                "counter_id": "CTR_3",
                "counter_name": "KYC & Documentation",
                "active_staff": 1,
                "queue_length": 6,
                "base_service_mins": 8.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 5,
            },
            {
                "counter_id": "CTR_4",
                "counter_name": "Loans & Priority Desk",
                "active_staff": 1,
                "queue_length": 2,
                "base_service_mins": 15.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
        ],
    },
    "BR_02": {
        "branch_name": "Tech Park Express Branch",
        "distance_km": 2.1,
        "digital_deflections_today": 11,
        "vip_waiting": 0,
        "active_scenarios": [],
        "counters": [
            {
                "counter_id": "CTR_1",
                "counter_name": "Cash & Teller",
                "active_staff": 2,
                "queue_length": 2,
                "base_service_mins": 4.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
            {
                "counter_id": "CTR_2",
                "counter_name": "General Enquiries",
                "active_staff": 1,
                "queue_length": 1,
                "base_service_mins": 5.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 1,
            },
            {
                "counter_id": "CTR_3",
                "counter_name": "KYC & Documentation",
                "active_staff": 1,
                "queue_length": 1,
                "base_service_mins": 8.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 1,
            },
            {
                "counter_id": "CTR_4",
                "counter_name": "Loans & Priority Desk",
                "active_staff": 1,
                "queue_length": 0,
                "base_service_mins": 15.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
        ],
    },
    "BR_03": {
        "branch_name": "West Market Branch",
        "distance_km": 3.8,
        "digital_deflections_today": 8,
        "vip_waiting": 1,
        "active_scenarios": [],
        "counters": [
            {
                "counter_id": "CTR_1",
                "counter_name": "Cash & Teller",
                "active_staff": 1,
                "queue_length": 3,
                "base_service_mins": 4.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
            {
                "counter_id": "CTR_2",
                "counter_name": "General Enquiries",
                "active_staff": 1,
                "queue_length": 3,
                "base_service_mins": 5.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 2,
            },
            {
                "counter_id": "CTR_3",
                "counter_name": "KYC & Documentation",
                "active_staff": 1,
                "queue_length": 2,
                "base_service_mins": 8.5,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 1,
            },
            {
                "counter_id": "CTR_4",
                "counter_name": "Loans & Priority Desk",
                "active_staff": 1,
                "queue_length": 1,
                "base_service_mins": 15.0,
                "slowdown_multiplier": 1.0,
                "digitally_resolvable_count": 0,
            },
        ],
    },
}

DEFAULT_NEGATIVE_FEEDBACK = [
    ("BR_01", 1, "Counter 3 scanner froze twice while waiting 35 minutes."),
    ("BR_01", 2, "Too many people waiting just for passbook printing."),
    ("BR_01", 1, "KYC biometric scanner was slow and line did not move for 30 mins."),
    ("BR_01", 2, "Had to wait 40 minutes just to update my phone number."),
    ("BR_01", 3, "Routine cheque book and address update visitors blocked the main line."),
    ("BR_03", 3, "Moderate wait during lunch hour at general enquiries."),
    ("BR_02", 3, "Minor delay at loan counter."),
]


class StateStore:
    """Manages persistent SQLite branch/counter state and operational mutations."""

    def __init__(self, db_path: str | None = None, csv_path: str | Path | None = None) -> None:
        self.db_path = db_path
        self.csv_path = Path(csv_path) if csv_path is not None else DEFAULT_CSV_PATH
        init_db(self.db_path)
        self._ensure_seeded()

    def _ensure_seeded(self) -> None:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM branches").fetchone()
            if row and row["cnt"] > 0:
                return
        finally:
            conn.close()
        self.reset_all()

    def reset_all(self) -> None:
        """Restore all branches, counters, feedback logs, and scenarios to initial demo snapshot."""
        conn = get_connection(self.db_path)
        try:
            conn.execute("DELETE FROM branches")
            conn.execute("DELETE FROM counters")
            conn.execute("DELETE FROM feedback_logs")
            conn.execute("DELETE FROM kiosk_events")
            conn.execute("DELETE FROM applied_actions")

            for branch_id, bdata in INITIAL_BRANCH_SNAPSHOT.items():
                conn.execute(
                    """
                    INSERT INTO branches (
                        branch_id, branch_name, distance_km, digital_deflections_today,
                        vip_waiting, surge_delta, staff_delta, forecast_slowdown, active_scenarios_json
                    ) VALUES (?, ?, ?, ?, ?, 0, 0, 1.0, ?)
                    """,
                    (
                        branch_id,
                        bdata["branch_name"],
                        bdata["distance_km"],
                        bdata["digital_deflections_today"],
                        bdata["vip_waiting"],
                        json.dumps(bdata["active_scenarios"]),
                    ),
                )
                for ctr in bdata["counters"]:
                    conn.execute(
                        """
                        INSERT INTO counters (
                            branch_id, counter_id, counter_name, active_staff,
                            queue_length, base_service_mins, slowdown_multiplier,
                            digitally_resolvable_count
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            branch_id,
                            ctr["counter_id"],
                            ctr["counter_name"],
                            ctr["active_staff"],
                            ctr["queue_length"],
                            ctr["base_service_mins"],
                            ctr["slowdown_multiplier"],
                            ctr["digitally_resolvable_count"],
                        ),
                    )

            now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
            seed_comments = list(DEFAULT_NEGATIVE_FEEDBACK)
            if self.csv_path.exists():
                try:
                    df = pd.read_csv(self.csv_path)
                    neg_df = df[df["feedback_rating"] <= 3].tail(10)
                    csv_rows = [
                        (
                            str(r["branch_id"]),
                            int(r["feedback_rating"]),
                            str(r["feedback_comment"]),
                        )
                        for _, r in neg_df.iterrows()
                    ]
                    if csv_rows:
                        seed_comments = csv_rows
                except Exception:
                    pass

            for bid, rating, comment in seed_comments:
                conn.execute(
                    """
                    INSERT INTO feedback_logs (branch_id, feedback_rating, feedback_comment, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (bid, rating, comment, now_iso),
                )

            conn.commit()
        finally:
            conn.close()

    def branch_exists(self, branch_id: str) -> bool:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT 1 FROM branches WHERE branch_id = ?",
                (branch_id,),
            ).fetchone()
            return row is not None
        finally:
            conn.close()

    def _compute_counter_dict(self, row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
        wait_mins = compute_wait_mins(
            queue_length=int(row["queue_length"]),
            base_service_mins=float(row["base_service_mins"]),
            active_staff=int(row["active_staff"]),
            slowdown_multiplier=float(row["slowdown_multiplier"]),
        )
        return {
            "counter_id": row["counter_id"],
            "counter_name": row["counter_name"],
            "active_staff": int(row["active_staff"]),
            "queue_length": int(row["queue_length"]),
            "estimated_wait_mins": wait_mins,
            "status": counter_status_from_wait(wait_mins),
            "digitally_resolvable_count": int(row["digitally_resolvable_count"]),
            "base_service_mins": float(row["base_service_mins"]),
            "slowdown_multiplier": float(row["slowdown_multiplier"]),
        }

    def get_branch_snapshot(self, branch_id: str) -> dict[str, Any]:
        """Return branch metadata, computed counters, KPIs, and forecast modifiers."""
        conn = get_connection(self.db_path)
        try:
            brow = conn.execute(
                "SELECT * FROM branches WHERE branch_id = ?",
                (branch_id,),
            ).fetchone()
            if brow is None:
                raise KeyError(branch_id)

            crows = conn.execute(
                "SELECT * FROM counters WHERE branch_id = ? ORDER BY counter_id",
                (branch_id,),
            ).fetchall()
            counters = [self._compute_counter_dict(r) for r in crows]

            total_waiting = sum(c["queue_length"] for c in counters)
            active_staff = sum(c["active_staff"] for c in counters)
            avg_wait = (
                round(sum(c["estimated_wait_mins"] for c in counters) / len(counters))
                if counters
                else 0
            )

            applied_rows = conn.execute(
                "SELECT action_id, action_type, params_json FROM applied_actions WHERE branch_id = ?",
                (branch_id,),
            ).fetchall()
            applied_actions = [
                {
                    "action_id": r["action_id"],
                    "action_type": r["action_type"],
                    "params": json.loads(r["params_json"]),
                }
                for r in applied_rows
            ]

            return {
                "branch_id": brow["branch_id"],
                "branch_name": brow["branch_name"],
                "distance_km": float(brow["distance_km"]),
                "digital_deflections_today": int(brow["digital_deflections_today"]),
                "vip_waiting": int(brow["vip_waiting"]),
                "surge_delta": int(brow["surge_delta"]),
                "staff_delta": int(brow["staff_delta"]),
                "forecast_slowdown": float(brow["forecast_slowdown"]),
                "active_scenarios": json.loads(brow["active_scenarios_json"]),
                "counters": counters,
                "avg_wait_mins": avg_wait,
                "total_waiting": total_waiting,
                "active_staff": active_staff,
                "status": pressure_level_from_wait(avg_wait),
                "applied_actions": applied_actions,
            }
        finally:
            conn.close()

    def get_all_branches_summary(self) -> list[dict[str, Any]]:
        """Return Section 6.2 branch summary cards."""
        conn = get_connection(self.db_path)
        try:
            brows = conn.execute("SELECT branch_id FROM branches ORDER BY branch_id").fetchall()
        finally:
            conn.close()

        summaries: list[dict[str, Any]] = []
        for brow in brows:
            snap = self.get_branch_snapshot(brow["branch_id"])
            summaries.append(
                {
                    "branch_id": snap["branch_id"],
                    "branch_name": snap["branch_name"],
                    "distance_km": snap["distance_km"],
                    "avg_wait_mins": snap["avg_wait_mins"],
                    "total_waiting": snap["total_waiting"],
                    "active_staff": snap["active_staff"],
                    "status": snap["status"],
                }
            )
        return summaries

    def get_all_branches_state_map(self) -> dict[str, dict[str, Any]]:
        """Return {branch_id: branch_snapshot} across all branches for triage_engine."""
        conn = get_connection(self.db_path)
        try:
            brows = conn.execute("SELECT branch_id FROM branches ORDER BY branch_id").fetchall()
        finally:
            conn.close()
        return {r["branch_id"]: self.get_branch_snapshot(r["branch_id"]) for r in brows}

    def get_negative_feedback_comments(self, branch_id: str, limit: int = 10) -> list[str]:
        """Return up to last 10 feedback_comment strings with feedback_rating <= 3."""
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT feedback_comment
                FROM feedback_logs
                WHERE branch_id = ? AND feedback_rating <= 3
                ORDER BY id DESC
                LIMIT ?
                """,
                (branch_id, limit),
            ).fetchall()
            if not rows:
                rows = conn.execute(
                    """
                    SELECT feedback_comment
                    FROM feedback_logs
                    WHERE feedback_rating <= 3
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [str(r["feedback_comment"]) for r in rows]
        finally:
            conn.close()

    def get_recent_kiosk_events(self, branch_id: str, limit: int = 8) -> list[dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                """
                SELECT triage_id, timestamp, decision, detected_service, token_number
                FROM kiosk_events
                WHERE branch_id = ?
                ORDER BY rowid DESC
                LIMIT ?
                """,
                (branch_id, limit),
            ).fetchall()
            return [
                {
                    "triage_id": r["triage_id"],
                    "timestamp": r["timestamp"],
                    "decision": r["decision"],
                    "detected_service": r["detected_service"],
                    "token_number": r["token_number"],
                }
                for r in rows
            ]
        finally:
            conn.close()

    def record_triage_result(self, branch_id: str, result: dict[str, Any]) -> None:
        """Update queue or deflection count and log kiosk event."""
        conn = get_connection(self.db_path)
        try:
            queue_updated = bool(result.get("queue_updated"))
            counter_id = result.get("assigned_counter_id")
            if queue_updated and counter_id:
                conn.execute(
                    """
                    UPDATE counters
                    SET queue_length = queue_length + 1
                    WHERE branch_id = ? AND counter_id = ?
                    """,
                    (branch_id, counter_id),
                )
                if result.get("decision") == "VIP_FAST_TRACK":
                    conn.execute(
                        "UPDATE branches SET vip_waiting = vip_waiting + 1 WHERE branch_id = ?",
                        (branch_id,),
                    )
            elif not queue_updated:
                conn.execute(
                    """
                    UPDATE branches
                    SET digital_deflections_today = digital_deflections_today + 1
                    WHERE branch_id = ?
                    """,
                    (branch_id,),
                )

            now_hms = datetime.now(timezone.utc).strftime("%H:%M:%S")
            conn.execute(
                """
                INSERT OR REPLACE INTO kiosk_events (
                    triage_id, branch_id, timestamp, decision, detected_service, token_number
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    result["triage_id"],
                    branch_id,
                    now_hms,
                    result["decision"],
                    result["detected_service"],
                    result.get("token_number"),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def apply_action(
        self,
        branch_id: str,
        action_id: str,
        action_type: str,
        params: dict[str, Any],
    ) -> dict[str, Any]:
        """Apply REALLOCATE_STAFF, TRIGGER_DIGITAL_DEFLECTION, or OPEN_PRIORITY_DESK."""
        before_snap = self.get_branch_snapshot(branch_id)
        avg_before = before_snap["avg_wait_mins"]

        conn = get_connection(self.db_path)
        summary = f"Applied {action_type}."
        try:
            if action_type == "REALLOCATE_STAFF":
                from_id = str(params.get("from_counter_id", "CTR_1"))
                to_id = str(params.get("to_counter_id", "CTR_3"))
                staff_count = max(1, int(params.get("staff_count", 1)))

                donor = conn.execute(
                    "SELECT active_staff, counter_name FROM counters WHERE branch_id = ? AND counter_id = ?",
                    (branch_id, from_id),
                ).fetchone()
                target = conn.execute(
                    "SELECT counter_name FROM counters WHERE branch_id = ? AND counter_id = ?",
                    (branch_id, to_id),
                ).fetchone()
                if donor and target:
                    movable = min(staff_count, max(0, int(donor["active_staff"]) - 1))
                    if movable == 0 and int(donor["active_staff"]) >= 1:
                        movable = 1
                    conn.execute(
                        "UPDATE counters SET active_staff = MAX(1, active_staff - ?) WHERE branch_id = ? AND counter_id = ?",
                        (movable, branch_id, from_id),
                    )
                    conn.execute(
                        "UPDATE counters SET active_staff = active_staff + ? WHERE branch_id = ? AND counter_id = ?",
                        (movable, branch_id, to_id),
                    )
                    summary = f"Moved {movable} staff member from {donor['counter_name']} to {target['counter_name']}."

            elif action_type == "TRIGGER_DIGITAL_DEFLECTION":
                target_ids = list(params.get("target_counter_ids", ["CTR_2", "CTR_3"]))
                ratio = float(params.get("deflect_ratio", 0.5))
                total_deflected = 0
                for cid in target_ids:
                    crow = conn.execute(
                        "SELECT queue_length, digitally_resolvable_count FROM counters WHERE branch_id = ? AND counter_id = ?",
                        (branch_id, cid),
                    ).fetchone()
                    if crow:
                        routine = int(crow["digitally_resolvable_count"]) or int(crow["queue_length"])
                        deflected = max(1, math.floor(routine * ratio)) if routine > 0 else 0
                        deflected = min(deflected, int(crow["queue_length"]))
                        total_deflected += deflected
                        conn.execute(
                            """
                            UPDATE counters
                            SET queue_length = MAX(0, queue_length - ?),
                                digitally_resolvable_count = MAX(0, digitally_resolvable_count - ?)
                            WHERE branch_id = ? AND counter_id = ?
                            """,
                            (deflected, deflected, branch_id, cid),
                        )
                conn.execute(
                    "UPDATE branches SET digital_deflections_today = digital_deflections_today + ? WHERE branch_id = ?",
                    (total_deflected, branch_id),
                )
                summary = f"Deflected {total_deflected} routine visitors to digital self-service."

            elif action_type == "OPEN_PRIORITY_DESK":
                cid = str(params.get("counter_id", "CTR_4"))
                add_staff = max(1, int(params.get("add_staff", 1)))
                conn.execute(
                    "UPDATE counters SET active_staff = active_staff + ? WHERE branch_id = ? AND counter_id = ?",
                    (add_staff, branch_id, cid),
                )
                conn.execute(
                    "UPDATE branches SET staff_delta = staff_delta + ? WHERE branch_id = ?",
                    (add_staff, branch_id),
                )
                summary = f"Opened secondary priority desk at {cid} (+{add_staff} staff)."

            conn.execute(
                """
                INSERT INTO applied_actions (branch_id, action_id, action_type, params_json)
                VALUES (?, ?, ?, ?)
                """,
                (branch_id, action_id, action_type, json.dumps(params)),
            )
            conn.commit()
        finally:
            conn.close()

        after_snap = self.get_branch_snapshot(branch_id)
        avg_after = after_snap["avg_wait_mins"]
        return {
            "applied": True,
            "action_id": action_id,
            "summary": summary,
            "avg_wait_before_mins": avg_before,
            "avg_wait_after_mins": avg_after,
            "wait_reduction_mins": avg_before - avg_after,
        }

    def simulate_disruption(self, branch_id: str, scenario: str) -> dict[str, Any]:
        """Execute LUNCH_SURGE, STAFF_SHORTAGE, SCANNER_SLOWDOWN, or RESET."""
        if scenario == "RESET":
            self.reset_all()
            snap = self.get_branch_snapshot(branch_id)
            return {
                "branch_id": branch_id,
                "scenario_applied": "RESET",
                "message": "Restored all branches and counters to the clean baseline snapshot.",
                "new_avg_wait_mins": snap["avg_wait_mins"],
            }

        conn = get_connection(self.db_path)
        message = ""
        try:
            brow = conn.execute(
                "SELECT active_scenarios_json FROM branches WHERE branch_id = ?",
                (branch_id,),
            ).fetchone()
            scenarios = json.loads(brow["active_scenarios_json"]) if brow else []
            if scenario not in scenarios:
                scenarios.append(scenario)

            if scenario == "LUNCH_SURGE":
                conn.execute(
                    "UPDATE counters SET queue_length = queue_length + 6, digitally_resolvable_count = digitally_resolvable_count + 6 WHERE branch_id = ? AND counter_id = 'CTR_2'",
                    (branch_id,),
                )
                conn.execute(
                    "UPDATE counters SET queue_length = queue_length + 6, digitally_resolvable_count = digitally_resolvable_count + 6 WHERE branch_id = ? AND counter_id = 'CTR_3'",
                    (branch_id,),
                )
                conn.execute(
                    "UPDATE counters SET queue_length = queue_length + 3 WHERE branch_id = ? AND counter_id = 'CTR_1'",
                    (branch_id,),
                )
                conn.execute(
                    "UPDATE branches SET surge_delta = surge_delta + 15, active_scenarios_json = ? WHERE branch_id = ?",
                    (json.dumps(scenarios), branch_id),
                )
                message = "Simulated post-lunch surge (+15 incoming visitors)."

            elif scenario == "STAFF_SHORTAGE":
                # Remove 1 staff from CTR_3 or CTR_2, or if at 1, reduce from highest-staff counter (keeping min 1 total).
                crows = conn.execute(
                    "SELECT counter_id, active_staff FROM counters WHERE branch_id = ? ORDER BY active_staff DESC",
                    (branch_id,),
                ).fetchall()
                chosen = next((r["counter_id"] for r in crows if r["counter_id"] in ("CTR_3", "CTR_2") and int(r["active_staff"]) > 1), None)
                if chosen is None:
                    chosen = next((r["counter_id"] for r in crows if int(r["active_staff"]) > 1), None)
                if chosen is not None:
                    conn.execute(
                        "UPDATE counters SET active_staff = MAX(1, active_staff - 1) WHERE branch_id = ? AND counter_id = ?",
                        (branch_id, chosen),
                    )
                conn.execute(
                    "UPDATE branches SET staff_delta = staff_delta - 1, active_scenarios_json = ? WHERE branch_id = ?",
                    (json.dumps(scenarios), branch_id),
                )
                message = "Simulated staff shortage (-1 active staff member and upward forecast shift)."

            elif scenario == "SCANNER_SLOWDOWN":
                conn.execute(
                    "UPDATE counters SET slowdown_multiplier = 1.4 WHERE branch_id = ? AND counter_id = 'CTR_3'",
                    (branch_id,),
                )
                conn.execute(
                    "UPDATE branches SET forecast_slowdown = 1.4, active_scenarios_json = ? WHERE branch_id = ?",
                    (json.dumps(scenarios), branch_id),
                )
                now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
                conn.execute(
                    """
                    INSERT INTO feedback_logs (branch_id, feedback_rating, feedback_comment, created_at)
                    VALUES (?, 1, ?, ?)
                    """,
                    (
                        branch_id,
                        "Counter 3 biometric scanner degraded and running 40% slower.",
                        now_iso,
                    ),
                )
                message = "Simulated Counter 3 scanner slowdown (1.4x handling time)."

            conn.commit()
        finally:
            conn.close()

        snap = self.get_branch_snapshot(branch_id)
        return {
            "branch_id": branch_id,
            "scenario_applied": scenario,
            "message": message,
            "new_avg_wait_mins": snap["avg_wait_mins"],
        }


_STATE_STORE_INSTANCE: StateStore | None = None


def get_state_store() -> StateStore:
    """Return a singleton StateStore instance."""
    global _STATE_STORE_INSTANCE
    if _STATE_STORE_INSTANCE is None:
        _STATE_STORE_INSTANCE = StateStore()
    return _STATE_STORE_INSTANCE
