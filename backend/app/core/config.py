"""Environment-based backend shell configuration."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Mapping


@dataclass(frozen=True)
class AppConfig:
    """Configuration needed by the backend API shell."""

    service_name: str = "educational-lab-agent-backend"
    version: str = "0.1.0"
    environment: str = "local"
    api_v1_prefix: str = "/api/v1"


def load_config(environ: Mapping[str, str] | None = None) -> AppConfig:
    """Load backend shell configuration from environment variables."""

    source = environ if environ is not None else os.environ
    return AppConfig(
        service_name=source.get("ELA_SERVICE_NAME", AppConfig.service_name),
        version=source.get("ELA_SERVICE_VERSION", AppConfig.version),
        environment=source.get("ELA_ENVIRONMENT", AppConfig.environment),
        api_v1_prefix=_normalize_api_prefix(source.get("ELA_API_V1_PREFIX", AppConfig.api_v1_prefix)),
    )


def _normalize_api_prefix(value: str) -> str:
    prefix = value.strip() or AppConfig.api_v1_prefix
    if not prefix.startswith("/"):
        prefix = f"/{prefix}"
    return prefix.rstrip("/") or AppConfig.api_v1_prefix

