"""Object storage data models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import re

from .keys import validate_object_key


CHECKSUM_SHA256_PATTERN = re.compile(r"^[A-Fa-f0-9]{64}$")


class ObjectMetadataValidationError(ValueError):
    """Raised when object metadata violates the storage contract."""


@dataclass(frozen=True)
class ObjectMetadata:
    """Provider-neutral metadata for stored object bytes."""

    object_key: str
    content_type: str
    byte_size: int
    checksum_sha256: str
    updated_at: datetime

    def __post_init__(self) -> None:
        validate_object_key(self.object_key)

        if not isinstance(self.content_type, str) or not self.content_type.strip():
            raise ObjectMetadataValidationError("content_type is required.")

        if not isinstance(self.byte_size, int) or self.byte_size < 0:
            raise ObjectMetadataValidationError("byte_size must be a nonnegative integer.")

        if not isinstance(self.checksum_sha256, str) or not CHECKSUM_SHA256_PATTERN.fullmatch(
            self.checksum_sha256
        ):
            raise ObjectMetadataValidationError(
                "checksum_sha256 must be a 64-character hexadecimal SHA-256 digest."
            )

        if not isinstance(self.updated_at, datetime):
            raise ObjectMetadataValidationError("updated_at must be a datetime.")
