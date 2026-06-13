"""User repository protocol and in-memory implementation."""

from __future__ import annotations

from typing import Protocol

from .models import User, normalize_email


class UserNotFoundError(LookupError):
    """Raised when a user cannot be found."""


class DuplicateUserEmailError(ValueError):
    """Raised when a user email already exists."""


class UserRepository(Protocol):
    """Minimal user repository interface for the auth foundation."""

    def add(self, user: User) -> User:
        """Persist a new user."""
        ...

    def get(self, user_id: str) -> User:
        """Return a user by id."""
        ...

    def get_by_email(self, email: str) -> User:
        """Return a user by normalized email."""
        ...


class InMemoryUserRepository:
    """In-memory repository for unit tests and early auth validation only."""

    def __init__(self) -> None:
        self._users: dict[str, User] = {}
        self._email_index: dict[str, str] = {}

    def add(self, user: User) -> User:
        email = normalize_email(user.email)
        if email in self._email_index:
            raise DuplicateUserEmailError(f"User email already exists: {email}")
        if user.id in self._users:
            raise DuplicateUserEmailError(f"User id already exists: {user.id}")

        self._users[user.id] = user
        self._email_index[email] = user.id
        return user

    def get(self, user_id: str) -> User:
        try:
            return self._users[user_id]
        except KeyError as exc:
            raise UserNotFoundError(f"User not found: {user_id}") from exc

    def get_by_email(self, email: str) -> User:
        normalized = normalize_email(email)
        try:
            user_id = self._email_index[normalized]
        except KeyError as exc:
            raise UserNotFoundError(f"User not found for email: {normalized}") from exc
        return self._users[user_id]
