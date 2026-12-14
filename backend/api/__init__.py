"""FastAPI routers and Pydantic schemas package."""

from backend.api.kiosk_routes import router as kiosk_router
from backend.api.manager_routes import router as manager_router

__all__ = [
    "kiosk_router",
    "manager_router",
]
