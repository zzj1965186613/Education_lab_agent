"""Backend API shell entry point.

This module intentionally exposes only the health-check route. Business API
routers are introduced by later tasks after auth, persistence, and services
exist.
"""

from __future__ import annotations

from typing import Any

from backend.app.api.v1.health import create_health_router
from backend.app.core.config import AppConfig, load_config

try:  # FastAPI is optional until backend dependencies are formally installed.
    from fastapi import FastAPI
except ImportError:  # pragma: no cover - exercised in environments without FastAPI.
    FastAPI = None  # type: ignore[assignment]


FASTAPI_AVAILABLE = FastAPI is not None


def create_app(config: AppConfig | None = None) -> Any | None:
    """Create the optional FastAPI application shell."""

    active_config = config or load_config()
    if FastAPI is None:
        return None

    app = FastAPI(
        title=active_config.service_name,
        version=active_config.version,
    )
    health_router = create_health_router(active_config)
    if health_router is not None:
        app.include_router(health_router, prefix=active_config.api_v1_prefix)
    return app


app = create_app()

