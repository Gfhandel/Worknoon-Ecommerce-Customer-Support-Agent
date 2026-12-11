from typing import Any, Dict, List
from fastapi import Depends, Request
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import UserRole
from app.core.exceptions import (
    AccessTokenRequiredError,
    AccountNotVerifiedError,
    InvalidTokenError,
    RBACPermissionDenied,
    RefreshTokenRequiredError,
)
from app.modules.auth.blocklist import TokenBlocklist
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.utils import decode_token


class TokenBearer(HTTPBearer):
    """Base Bearer JWT authenticator with single-pass decode and blocklist verification."""

    def __init__(self, auto_error: bool = True) -> None:
        super().__init__(auto_error=auto_error)

    async def __call__(  # type: ignore[override]
        self,
        request: Request,
        session: AsyncSession = Depends(get_db),
    ) -> Dict[str, Any]:
        creds = await super().__call__(request)
        if creds is None:
            raise InvalidTokenError("Missing authorization credentials.")

        token_data = decode_token(creds.credentials)
        if token_data is None:
            raise InvalidTokenError()

        jti = token_data.get("jti")
        if not jti:
            raise InvalidTokenError("Invalid token.") # Token is missing jti claim

        blocklist = TokenBlocklist()
        if await blocklist.contains(jti):
            raise InvalidTokenError("Invalid token.") # Token has been revoked

        self.verify_token_data(token_data)
        return token_data

    def verify_token_data(self, token_data: Dict[str, Any]) -> None:
        raise NotImplementedError("Subclasses must implement verify_token_data.")


class AccessTokenBearer(TokenBearer):
    def verify_token_data(self, token_data: Dict[str, Any]) -> None:
        if token_data.get("refresh"):
            raise AccessTokenRequiredError()


class RefreshTokenBearer(TokenBearer):
    def verify_token_data(self, token_data: Dict[str, Any]) -> None:
        if not token_data.get("refresh"):
            raise RefreshTokenRequiredError()


async def get_current_user(
    token_details: Dict[str, Any] = Depends(AccessTokenBearer()),
    session: AsyncSession = Depends(get_db),
) -> User:
    """Resolve the authenticated User ORM record from the verified JWT access token."""
    user_email = (token_details.get("user") or {}).get("email")
    if not user_email:
        raise InvalidTokenError("Invalid token") # Access token is missing user email.

    repo = AuthRepository(session)
    user = await repo.get_user_by_email(user_email)
    if not user:
        raise InvalidTokenError("Invalid token") # User associated with token no longer exists.

    return user


class RoleChecker:
    """Dependency enforcing email verification and allowed UserRole membership."""

    def __init__(self, allowed_roles: List[UserRole]) -> None:
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: User = Depends(get_current_user)) -> bool:
        if not current_user.is_verified:
            raise AccountNotVerifiedError()
        if UserRole(current_user.role) in self.allowed_roles:
            return True
        raise RBACPermissionDenied()
