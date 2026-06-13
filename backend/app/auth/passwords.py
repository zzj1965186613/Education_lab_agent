"""Standard-library password hashing helpers."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import secrets


PASSWORD_HASH_SCHEME = "pbkdf2_sha256"
DEFAULT_ITERATIONS = 390_000
SALT_BYTES = 16


class PasswordHashError(ValueError):
    """Raised when password hashing input is invalid."""


def hash_password(password: str, *, iterations: int = DEFAULT_ITERATIONS) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a per-password salt."""

    _validate_password(password)
    if iterations < 100_000:
        raise PasswordHashError("iterations must be at least 100000.")

    salt = secrets.token_bytes(SALT_BYTES)
    digest = _derive_password(password, salt, iterations)
    return "$".join(
        (
            PASSWORD_HASH_SCHEME,
            str(iterations),
            _urlsafe_b64encode(salt),
            _urlsafe_b64encode(digest),
        )
    )


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash."""

    if not isinstance(password, str) or not isinstance(password_hash, str):
        return False

    try:
        scheme, iterations_text, salt_text, digest_text = password_hash.split("$", 3)
        if scheme != PASSWORD_HASH_SCHEME:
            return False
        iterations = int(iterations_text)
        salt = _urlsafe_b64decode(salt_text)
        expected_digest = _urlsafe_b64decode(digest_text)
    except (binascii.Error, ValueError, TypeError):
        return False

    try:
        actual_digest = _derive_password(password, salt, iterations)
    except ValueError:
        return False
    return hmac.compare_digest(actual_digest, expected_digest)


def _validate_password(password: str) -> None:
    if not isinstance(password, str) or not password:
        raise PasswordHashError("password must not be empty.")


def _derive_password(password: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )


def _urlsafe_b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii")


def _urlsafe_b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value.encode("ascii"))
