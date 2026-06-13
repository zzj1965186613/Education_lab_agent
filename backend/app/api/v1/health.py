"""Health-check contract for the backend API shell."""

from __future__ import annotations

from typing import Any

from backend.app.core.config import AppConfig, load_config

try:  # FastAPI is optional until backend dependencies are formally installed.
    from fastapi import APIRouter
except ImportError:  # pragma: no cover - exercised in environments without FastAPI.
    APIRouter = None  # type: ignore[assignment]


def build_health_payload(config: AppConfig | None = None) -> dict[str, str]:
    """Return the API shell health payload without checking external services."""

    active_config = config or load_config()
    return {
        "status": "ok",
        "service": active_config.service_name,
        "version": active_config.version,
        "environment": active_config.environment,
    }


def create_health_router(config: AppConfig | None = None) -> Any | None:
    """Create the optional FastAPI health router.

    Returns ``None`` when FastAPI is unavailable so pure-Python validation can
    still pass in no-install environments.
    """

    if APIRouter is None:
        return None

    router = APIRouter()

    @router.get("/health")
    def health() -> dict[str, str]:
        return build_health_payload(config)

    return router

