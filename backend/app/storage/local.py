"""Local filesystem object storage provider for tests and development."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from .checksum import sha256_bytes, sha256_file
from .keys import ObjectKeyValidationError, validate_object_key
from .models import ObjectMetadata
from .provider import ObjectNotFoundError


class LocalObjectStorageProvider:
    """Filesystem-backed storage provider for local development and tests.

    The caller must provide the root directory. Object keys remain relative
    provider keys; callers should not pass local filesystem paths as keys.
    """

    _METADATA_SUFFIX = ".metadata.json"
    _DEFAULT_CONTENT_TYPE = "application/octet-stream"

    def __init__(self, root: str | Path) -> None:
        if root is None:
            raise ValueError("root is required.")

        self._root = Path(root).expanduser().resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> ObjectMetadata:
        key = validate_object_key(object_key)
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("data must be bytes.")
        if not isinstance(content_type, str) or not content_type.strip():
            raise ValueError("content_type is required.")

        payload = bytes(data)
        object_path = self._path_for_key(key)
        object_path.parent.mkdir(parents=True, exist_ok=True)
        object_path.write_bytes(payload)

        metadata = ObjectMetadata(
            object_key=key,
            content_type=content_type,
            byte_size=len(payload),
            checksum_sha256=sha256_bytes(payload),
            updated_at=datetime.fromtimestamp(object_path.stat().st_mtime, timezone.utc),
        )
        self._write_metadata(metadata)
        return metadata

    def get_bytes(self, object_key: str) -> bytes:
        object_path = self._path_for_key(validate_object_key(object_key))
        if not object_path.is_file():
            raise ObjectNotFoundError(f"Object not found: {object_key}")
        return object_path.read_bytes()

    def exists(self, object_key: str) -> bool:
        object_path = self._path_for_key(validate_object_key(object_key))
        return object_path.is_file()

    def delete(self, object_key: str) -> bool:
        object_path = self._path_for_key(validate_object_key(object_key))
        metadata_path = self._metadata_path_for_object_path(object_path)

        deleted = False
        if object_path.is_file():
            object_path.unlink()
            deleted = True

        if metadata_path.is_file():
            metadata_path.unlink()

        return deleted

    def stat(self, object_key: str) -> ObjectMetadata:
        key = validate_object_key(object_key)
        object_path = self._path_for_key(key)
        if not object_path.is_file():
            raise ObjectNotFoundError(f"Object not found: {object_key}")

        metadata_payload = self._read_metadata_payload(object_path)
        content_type = str(metadata_payload.get("content_type") or self._DEFAULT_CONTENT_TYPE)

        return ObjectMetadata(
            object_key=key,
            content_type=content_type,
            byte_size=object_path.stat().st_size,
            checksum_sha256=sha256_file(object_path),
            updated_at=datetime.fromtimestamp(object_path.stat().st_mtime, timezone.utc),
        )

    def _path_for_key(self, object_key: str) -> Path:
        path = (self._root / Path(*object_key.split("/"))).resolve()
        if not self._is_within_root(path):
            raise ObjectKeyValidationError("object_key resolves outside the configured storage root.")
        return path

    def _metadata_path_for_object_path(self, object_path: Path) -> Path:
        metadata_path = object_path.with_name(f"{object_path.name}{self._METADATA_SUFFIX}").resolve()
        if not self._is_within_root(metadata_path):
            raise ObjectKeyValidationError("metadata path resolves outside the configured storage root.")
        return metadata_path

    def _write_metadata(self, metadata: ObjectMetadata) -> None:
        object_path = self._path_for_key(metadata.object_key)
        metadata_path = self._metadata_path_for_object_path(object_path)
        payload = {
            "object_key": metadata.object_key,
            "content_type": metadata.content_type,
            "checksum_sha256": metadata.checksum_sha256,
            "updated_at": metadata.updated_at.isoformat(),
        }
        metadata_path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")

    def _read_metadata_payload(self, object_path: Path) -> dict[str, Any]:
        metadata_path = self._metadata_path_for_object_path(object_path)
        if not metadata_path.is_file():
            return {}

        with metadata_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)

        if not isinstance(payload, dict):
            return {}

        return payload

    def _is_within_root(self, path: Path) -> bool:
        try:
            path.relative_to(self._root)
            return True
        except ValueError:
            return False
