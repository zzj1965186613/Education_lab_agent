"""Common error response helpers for the backend API shell."""

from __future__ import annotations

from typing import Any, Mapping


def build_error_response(
    *,
    code: str,
    user_message: str,
    developer_message: str,
    request_id: str,
    details: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the base JSON error payload for future API handlers.

    ``error_code`` is included as an alias for the existing API contract while
    ``code`` is the shell-level field named by TASK-110.
    """

    resolved_details = dict(details or {})
    return {
        "error": {
            "code": code,
            "error_code": code,
            "user_message": user_message,
            "developer_message": developer_message,
            "request_id": request_id,
            "details": resolved_details,
        },
        "request_id": request_id,
        "details": resolved_details,
    }

