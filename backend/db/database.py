"""SQLite connection and schema initialization."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "branch_optimizer.db"


def resolve_db_path() -> str:
    """Resolve SQLite file path from DATABASE_URL or default local path."""
    db_url = os.getenv("DATABASE_URL", "").strip()
    if db_url.startswith("sqlite:///"):
        return db_url.replace("sqlite:///", "", 1)
    if db_url and not db_url.startswith("sqlite"):
        return str(DEFAULT_DB_PATH)
    return db_url or str(DEFAULT_DB_PATH)


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Return a SQLite connection with row_factory enabled."""
    target = db_path or resolve_db_path()
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str | None = None) -> None:
    """Create SQLite tables if they do not already exist."""
    conn = get_connection(db_path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS branches (
                branch_id TEXT PRIMARY KEY,
                branch_name TEXT NOT NULL,
                distance_km REAL NOT NULL,
                digital_deflections_today INTEGER NOT NULL DEFAULT 0,
                vip_waiting INTEGER NOT NULL DEFAULT 0,
                surge_delta INTEGER NOT NULL DEFAULT 0,
                staff_delta INTEGER NOT NULL DEFAULT 0,
                forecast_slowdown REAL NOT NULL DEFAULT 1.0,
                active_scenarios_json TEXT NOT NULL DEFAULT '[]'
            );

            CREATE TABLE IF NOT EXISTS counters (
                branch_id TEXT NOT NULL,
                counter_id TEXT NOT NULL,
                counter_name TEXT NOT NULL,
                active_staff INTEGER NOT NULL,
                queue_length INTEGER NOT NULL,
                base_service_mins REAL NOT NULL,
                slowdown_multiplier REAL NOT NULL DEFAULT 1.0,
                digitally_resolvable_count INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (branch_id, counter_id)
            );

            CREATE TABLE IF NOT EXISTS feedback_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_id TEXT NOT NULL,
                feedback_rating INTEGER NOT NULL,
                feedback_comment TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS kiosk_events (
                triage_id TEXT PRIMARY KEY,
                branch_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                decision TEXT NOT NULL,
                detected_service TEXT NOT NULL,
                token_number TEXT
            );

            CREATE TABLE IF NOT EXISTS applied_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_id TEXT NOT NULL,
                action_id TEXT NOT NULL,
                action_type TEXT NOT NULL,
                params_json TEXT NOT NULL DEFAULT '{}'
            );
            """
        )
        conn.commit()
    finally:
        conn.close()
