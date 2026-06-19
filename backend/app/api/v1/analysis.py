"""Analysis result API route factory."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from backend.app.analysis import AnalysisResultRetrievalError, AnalysisResultReviewService
from backend.app.core.errors import build_error_response

try:  # FastAPI is optional until backend dependencies are formally installed.
    from fastapi import APIRouter, HTTPException
except ImportError:  # pragma: no cover - exercised in environments without FastAPI.
    APIRouter = None  # type: ignore[assignment]
    HTTPException = None  # type: ignore[assignment]


def build_analysis_result_response(
    result_service: AnalysisResultReviewService,
    analysis_job_id: str,
) -> dict[str, Any]:
    """Return the persisted analysis result response for API handlers."""

    return result_service.build_response(analysis_job_id)


def create_analysis_router(result_service: AnalysisResultReviewService) -> Any | None:
    """Create the optional FastAPI router for persisted analysis results."""

    if APIRouter is None:
        return None

    router = APIRouter()

    @router.get("/analysis-jobs/{analysis_job_id}/result")
    def get_analysis_result(analysis_job_id: str) -> dict[str, Any]:
        try:
            return build_analysis_result_response(result_service, analysis_job_id)
        except AnalysisResultRetrievalError as exc:
            _raise_api_error(
                status_for_analysis_result_error(exc.error_code),
                exc.error_code,
                exc.user_message,
                exc.developer_message,
                exc.details,
            )

    return router


def status_for_analysis_result_error(error_code: str) -> int:
    """Map analysis result retrieval errors to HTTP status codes."""

    if error_code == "INVALID_ANALYSIS_JOB_ID":
        return 400
    if error_code in {
        "ANALYSIS_JOB_NOT_FOUND",
        "ANALYSIS_RESULT_ARTIFACT_NOT_FOUND",
        "ANALYSIS_CHART_ARTIFACT_NOT_FOUND",
        "ANALYSIS_RESULT_OBJECT_NOT_FOUND",
    }:
        return 404
    if error_code == "ANALYSIS_RESULT_NOT_READY":
        return 409
    return 500


def _raise_api_error(
    http_status: int,
    error_code: str,
    user_message: str,
    developer_message: str,
    details: dict[str, Any],
) -> None:
    if HTTPException is None:
        raise RuntimeError(developer_message)

    request_id = f"req_{uuid4().hex}"
    raise HTTPException(
        status_code=http_status,
        detail=build_error_response(
            code=error_code,
            user_message=user_message,
            developer_message=developer_message,
            request_id=request_id,
            details=details,
        ),
    )
