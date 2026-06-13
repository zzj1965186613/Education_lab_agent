"""Object storage provider protocol."""

from __future__ import annotations

from typing import Protocol

from .models import ObjectMetadata


class ObjectStorageError(Exception):
    """Base class for object storage errors."""


class ObjectNotFoundError(ObjectStorageError, LookupError):
    """Raised when an object key does not exist."""


class ObjectStorageProvider(Protocol):
    """Provider-neutral object storage interface."""

    def put_bytes(self, object_key: str, data: bytes, content_type: str) -> ObjectMetadata:
        """Store bytes and return metadata for the stored object."""
        ...

    def get_bytes(self, object_key: str) -> bytes:
        """Return object bytes."""
        ...

    def exists(self, object_key: str) -> bool:
        """Return whether the object exists."""
        ...

    def delete(self, object_key: str) -> bool:
        """Delete an object and return whether bytes were deleted."""
        ...

    def stat(self, object_key: str) -> ObjectMetadata:
        """Return metadata for an object."""
        ...
