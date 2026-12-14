"""FastAPI application entrypoint for Intelligent Branch Service Load Optimizer."""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(REPO_ROOT / ".env")

from backend.ai import get_forecaster  # noqa: E402
from backend.api import kiosk_router, manager_router  # noqa: E402
from backend.db import get_state_store  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Seed SQLite state and train RandomForest forecaster once on startup."""
    get_state_store()
    get_forecaster()
    yield


app = FastAPI(
    title="Intelligent Branch Service Load Optimizer API",
    version="1.0.0",
    lifespan=lifespan,
)

cors_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]
frontend_url = os.getenv("FRONTEND_URL", "").strip()
if frontend_url and frontend_url not in cors_origins:
    cors_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(kiosk_router)
app.include_router(manager_router)
