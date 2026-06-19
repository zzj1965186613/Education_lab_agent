"""Dataset upload API route factory."""

from __future__ import annotations

from typing import Any, Callable
from uuid import uuid4

from backend.app.auth import User
from backend.app.core.errors import build_error_response
from backend.app.datasets import (
    DatasetUploadError,
    DatasetUploadService,
    serialize_upload_result,
)

try:  # FastAPI is optional until backend dependencies are formally installed.
    from fastapi import APIRouter, HTTPException, Request
except ImportError:  # pragma: no cover - exercised in environments without FastAPI.
    APIRouter = None  # type: ignore[assignment]
    HTTPException = None  # type: ignore[assignment]
    Request = Any  # type: ignore[misc,assignment]


ActorResolver = Callable[[Any], User]


def create_dataset_router(
    upload_service: DatasetUploadService,
    actor_resolver: ActorResolver,
) -> Any | None:
    """Create the optional FastAPI router for CSV dataset uploads."""

    if APIRouter is None:
        return None

    router = APIRouter()

    @router.post("/experiments/{experiment_id}/datasets", status_code=201)
    async def upload_dataset(experiment_id: str, request: Request) -> dict[str, Any]:
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key or not idempotency_key.strip():
            _raise_api_error(
                400,
                "IDEMPOTENCY_KEY_REQUIRED",
                "Idempotency-Key is required for dataset upload.",
                "Missing Idempotency-Key header.",
            )

        form = await request.form()
        upload_file = form.get("file")
        metadata = form.get("metadata")
        if upload_file is None or not hasattr(upload_file, "read"):
            _raise_api_error(
                400,
                "VALIDATION_ERROR",
                "Multipart field 'file' is required.",
                "Dataset upload request did not include a readable file field.",
            )

        file_bytes = await upload_file.read()
        if hasattr(upload_file, "close"):
            await upload_file.close()

        try:
            result = upload_service.upload_csv_dataset(
                experiment_id=experiment_id,
                actor=actor_resolver(request),
                file_bytes=file_bytes,
                filename=upload_file.filename,
                content_type=upload_file.content_type,
                metadata=metadata,
                idempotency_key=idempotency_key,
            )
        except DatasetUploadError as exc:
            _raise_api_error(
                _status_for_upload_error(exc.error_code),
                exc.error_code,
                exc.user_message,
                exc.developer_message,
            )
        except PermissionError as exc:
            _raise_api_error(
                403,
                "FORBIDDEN",
                "You are not allowed to upload a dataset for this experiment.",
                str(exc),
            )
        except LookupError as exc:
            _raise_api_error(
                404,
                "RESOURCE_NOT_FOUND",
                "Experiment or dataset resource was not found.",
                str(exc),
            )

        return serialize_upload_result(result)

    return router


def _status_for_upload_error(error_code: str) -> int:
    if error_code == "FILE_TOO_LARGE":
        return 413
    if error_code == "UNSUPPORTED_MEDIA_TYPE":
        return 415
    if error_code in {"RAW_DATASET_ALREADY_EXISTS", "IDEMPOTENCY_KEY_REPLAY_CONFLICT"}:
        return 409
    return 400


def _raise_api_error(
    http_status: int,
    error_code: str,
    user_message: str,
    developer_message: str,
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
        ),
    )
