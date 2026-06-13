"""Authentication service foundation."""

from __future__ import annotations

from secrets import token_urlsafe

from .models import User
from .passwords import hash_password, verify_password
from .repository import UserNotFoundError, UserRepository
from .types import UserRole


class AuthService:
    """Coordinates local user creation and password authentication."""

    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def create_user(
        self,
        *,
        email: str,
        name: str,
        role: UserRole | str,
        password: str,
        id: str | None = None,
        institution: str | None = None,
        auth_provider: str | None = "local",
    ) -> User:
        user = User(
            id=id or self._generate_user_id(),
            email=email,
            name=name,
            role=role,
            institution=institution,
            auth_provider=auth_provider,
            password_hash=hash_password(password),
        )
        return self._repository.add(user)

    def authenticate_with_password(self, email: str, password: str) -> User | None:
        try:
            user = self._repository.get_by_email(email)
        except UserNotFoundError:
            return None

        if not verify_password(password, user.password_hash):
            return None

        return user

    def get_user(self, user_id: str) -> User:
        return self._repository.get(user_id)

    def _generate_user_id(self) -> str:
        return f"usr_{token_urlsafe(16)}"
