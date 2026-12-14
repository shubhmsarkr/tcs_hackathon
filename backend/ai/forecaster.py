"""RandomForestRegressor 2-hour load & wait-time forecaster (Section 5.1 & 6.4)."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from backend.ai.fallback_rules import pressure_level_from_wait

BRANCH_CODE_MAP: dict[str, int] = {
    "BR_01": 0,
    "BR_02": 1,
    "BR_03": 2,
}

FEATURE_COLUMNS = [
    "branch_code",
    "day_of_week",
    "hour",
    "minute_bucket",
    "staff_on_duty",
    "appointment_count",
]

DEFAULT_CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "branch_data.csv"


def _build_synthetic_training_frame() -> pd.DataFrame:
    """Create a deterministic synthetic training dataset when branch_data.csv is absent."""
    rng = np.random.default_rng(42)
    rows: list[dict[str, Any]] = []
    branch_base_load = {"BR_01": 28.0, "BR_02": 7.0, "BR_03": 15.0}

    for branch_id, base_wait in branch_base_load.items():
        branch_code = BRANCH_CODE_MAP[branch_id]
        for day_of_week in range(6):  # Mon-Sat
            monday_boost = 1.25 if day_of_week == 0 else 1.0
            for hour in range(9, 17):
                for minute_bucket in (0, 30):
                    lunch_boost = 1.45 if 13 <= hour <= 14 else (1.15 if hour == 12 else 1.0)
                    for staff_on_duty in (4, 5, 6, 7):
                        appt_count = int(rng.integers(1, 7))
                        staff_factor = 6.0 / max(staff_on_duty, 1)
                        noise = float(rng.normal(0.0, 2.0))
                        wait_mins = max(
                            3,
                            round(base_wait * monday_boost * lunch_boost * staff_factor + appt_count * 0.9 + noise),
                        )
                        visitors = max(
                            2,
                            round((wait_mins * max(staff_on_duty, 1)) / 6.5),
                        )
                        rows.append(
                            {
                                "branch_code": branch_code,
                                "day_of_week": day_of_week,
                                "hour": hour,
                                "minute_bucket": minute_bucket,
                                "staff_on_duty": staff_on_duty,
                                "appointment_count": appt_count,
                                "wait_time_mins": wait_mins,
                                "visitor_count": visitors,
                            }
                        )
    return pd.DataFrame(rows)


def _prepare_training_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Transform raw branch_data.csv rows into model features and targets."""
    if df.empty:
        return _build_synthetic_training_frame()

    work = df.copy()
    if "timestamp" in work.columns:
        ts = pd.to_datetime(work["timestamp"], errors="coerce")
        work = work.loc[ts.notna()].copy()
        ts = ts.loc[work.index]
        work["date_key"] = ts.dt.strftime("%Y-%m-%d")
        work["day_of_week"] = ts.dt.dayofweek
        work["hour"] = ts.dt.hour
        work["minute_bucket"] = np.where(ts.dt.minute < 30, 0, 30)
    else:
        work["date_key"] = "2026-12-14"
        work["day_of_week"] = work.get("day_of_week", 0)
        work["hour"] = work.get("hour", 13)
        work["minute_bucket"] = work.get("minute_bucket", 0)

    if "branch_code" not in work.columns:
        work["branch_code"] = work["branch_id"].map(BRANCH_CODE_MAP).fillna(0).astype(int)

    if "appointment_count" not in work.columns:
        if "appointment_booked" in work.columns:
            appt_bool = work["appointment_booked"].astype(str).str.lower().isin(["true", "1", "yes"])
            work["appt_flag"] = appt_bool.astype(int)
        else:
            work["appt_flag"] = 0

        bucket_cols = ["branch_code", "date_key", "day_of_week", "hour", "minute_bucket"]
        grouped = (
            work.groupby(bucket_cols, as_index=False)
            .agg(
                staff_on_duty=("staff_on_duty", "mean"),
                appointment_count=("appt_flag", "sum"),
                wait_time_mins=("wait_time_mins", "mean"),
                visitor_count=("wait_time_mins", "count"),
            )
        )
        grouped["staff_on_duty"] = grouped["staff_on_duty"].round().clip(lower=1).astype(int)
        grouped["wait_time_mins"] = grouped["wait_time_mins"].round().clip(lower=1).astype(int)
        return grouped

    if "visitor_count" not in work.columns:
        work["visitor_count"] = np.maximum(
            2,
            np.round((work["wait_time_mins"] * np.maximum(work["staff_on_duty"], 1)) / 6.5),
        ).astype(int)

    return work


class LoadForecaster:
    """2-hour branch load and wait-time predictor using RandomForestRegressor."""

    def __init__(self, csv_path: str | Path | None = None) -> None:
        self.csv_path = Path(csv_path) if csv_path is not None else DEFAULT_CSV_PATH
        self.wait_model = RandomForestRegressor(n_estimators=50, random_state=42)
        self.visitor_model = RandomForestRegressor(n_estimators=50, random_state=42)
        self.model_loaded = False
        self.trained_from_csv = False
        self.train()

    def train(self, dataframe: pd.DataFrame | None = None) -> None:
        """Train the RandomForestRegressor models on branch_data.csv or synthetic fallback."""
        if dataframe is not None:
            raw_df = dataframe
            self.trained_from_csv = True
        elif self.csv_path.exists():
            raw_df = pd.read_csv(self.csv_path)
            self.trained_from_csv = True
        else:
            raw_df = _build_synthetic_training_frame()
            self.trained_from_csv = False

        train_df = _prepare_training_frame(raw_df)
        x_train = train_df[FEATURE_COLUMNS].astype(float)
        y_wait = train_df["wait_time_mins"].astype(float)
        y_visitors = train_df["visitor_count"].astype(float)

        self.wait_model.fit(x_train, y_wait)
        self.visitor_model.fit(x_train, y_visitors)
        self.model_loaded = True

    def forecast_2h(
        self,
        branch_id: str,
        staff_on_duty: int = 5,
        appointment_count: int = 4,
        current_wait_mins: int | None = None,
        current_total_waiting: int | None = None,
        surge_delta: int = 0,
        staff_delta: int = 0,
        slowdown_multiplier: float = 1.0,
        applied_actions: list[Any] | None = None,
        now: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Return 4 future 30-min slots (+30m, +60m, +90m, +120m) matching Section 6.4."""
        if not self.model_loaded:
            self.train()

        ref_time = now or datetime.now()
        branch_code = BRANCH_CODE_MAP.get(branch_id, 0)
        effective_staff = max(1, int(staff_on_duty) + int(staff_delta))

        # Compute cumulative mitigation impact from applied actions.
        action_wait_multiplier = 1.0
        action_visitor_multiplier = 1.0
        extra_staff_from_actions = 0
        for action in applied_actions or []:
            action_type = (
                action.get("action_type", "") if isinstance(action, dict) else str(action)
            ).upper()
            if action_type == "REALLOCATE_STAFF":
                action_wait_multiplier *= 0.72
            elif action_type == "TRIGGER_DIGITAL_DEFLECTION":
                action_visitor_multiplier *= 0.65
                action_wait_multiplier *= 0.68
            elif action_type == "OPEN_PRIORITY_DESK":
                extra_staff_from_actions += 1
                action_wait_multiplier *= 0.85

        model_staff = max(1, effective_staff + extra_staff_from_actions)
        slot_offsets = (30, 60, 90, 120)
        decay_weights = (0.85, 1.0, 0.78, 0.52)

        slots: list[dict[str, Any]] = []
        for offset_mins, decay in zip(slot_offsets, decay_weights):
            target_dt = ref_time + timedelta(minutes=offset_mins)
            minute_bucket = 0 if target_dt.minute < 30 else 30
            # Clamp business hours to 9..16 so off-hours testing still produces realistic branch curves.
            hour_clamped = min(max(target_dt.hour, 9), 16)

            features = pd.DataFrame(
                [
                    {
                        "branch_code": branch_code,
                        "day_of_week": target_dt.weekday(),
                        "hour": hour_clamped,
                        "minute_bucket": minute_bucket,
                        "staff_on_duty": model_staff,
                        "appointment_count": max(0, int(appointment_count)),
                    }
                ]
            )

            base_wait = float(self.wait_model.predict(features)[0])
            base_visitors = float(self.visitor_model.predict(features)[0])

            # Anchor gently toward live branch state so Apply Action / Simulate Disruption shift smoothly.
            if current_wait_mins is not None:
                base_wait = 0.55 * base_wait + 0.45 * float(current_wait_mins)
            if current_total_waiting is not None:
                base_visitors = 0.50 * base_visitors + 0.50 * float(current_total_waiting)

            # Apply live surge, staff shortage, slowdown, and mitigation actions.
            surge_visitors = float(surge_delta) * decay
            surge_wait = (surge_visitors * 5.5) / max(model_staff, 1)
            staff_pressure = 1.0 + max(0, -int(staff_delta)) * 0.22 - max(0, int(staff_delta)) * 0.12
            staff_pressure = max(0.65, staff_pressure)

            predicted_visitors = max(
                2,
                round((base_visitors + surge_visitors) * action_visitor_multiplier),
            )
            predicted_wait = max(
                2,
                round(
                    (base_wait + surge_wait)
                    * staff_pressure
                    * max(1.0, float(slowdown_multiplier))
                    * action_wait_multiplier
                ),
            )

            slots.append(
                {
                    "time_label": f"+{offset_mins}m",
                    "predicted_visitors": int(predicted_visitors),
                    "predicted_wait_mins": int(predicted_wait),
                    "pressure_level": pressure_level_from_wait(int(predicted_wait)),
                }
            )

        return slots


_FORECASTER_INSTANCE: LoadForecaster | None = None


def get_forecaster(csv_path: str | Path | None = None) -> LoadForecaster:
    """Return a cached LoadForecaster instance trained once on startup."""
    global _FORECASTER_INSTANCE
    if _FORECASTER_INSTANCE is None:
        _FORECASTER_INSTANCE = LoadForecaster(csv_path=csv_path)
    return _FORECASTER_INSTANCE
