from dataclasses import dataclass
from typing import Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import InvalidTokenError, RBACPermissionDenied
from app.modules.auth.enums import UserRole


@dataclass
class SupportDeps:
    """Dependency context injected into all Pydantic AI agent tool runs."""
    user_id: str
    user_role: UserRole
    is_verified: bool = True
    is_suspended: bool = False

    @property
    def is_manager(self) -> bool:
        return self.user_role == UserRole.MANAGER

    def assert_active_verified_account(self, action: str = "perform this action") -> None:
        """Ensure the caller's account is email-verified and not suspended."""
        if not self.is_verified:
            raise RBACPermissionDenied(
                f"Account not verified: please verify your email before you can {action}."
            )
        if self.is_suspended:
            raise RBACPermissionDenied(
                f"Account suspended: suspended accounts cannot {action}."
            )

    def resolve_customer_scope(self, requested_customer_id: Optional[str]) -> Optional[str]:
        """Allow managers to filter/list any customer; restrict non-managers to their own user_id."""
        if self.is_manager:
            return requested_customer_id
        if requested_customer_id and requested_customer_id != self.user_id:
            raise RBACPermissionDenied("Access denied: cannot query another customer's records.")
        return self.user_id


def parse_role(role_str: str) -> UserRole:
    normalized = role_str.upper().strip()
    for role in UserRole:
        if role.value == normalized:
            return role
    raise InvalidTokenError(f"Invalid role '{role_str}' in authentication token.")


def _get_verified_access_token():
    # Imported lazily to avoid circular imports between core.deps and auth.dependencies
    from app.modules.auth.dependencies import AccessTokenBearer
    return AccessTokenBearer()


async def get_support_deps(
    token_details: dict = Depends(_get_verified_access_token()),
    db: AsyncSession = Depends(get_db),
) -> SupportDeps:
    """FastAPI request dependency extracting verified user context from the Bearer JWT and DB."""
    from app.modules.auth.repository import AuthRepository

    user_claims = token_details.get("user") or {}
    user_id = str(user_claims.get("user_uid") or "").strip()
    role_str = str(user_claims.get("role") or "").strip()

    if not user_id or not role_str:
        raise InvalidTokenError("Access token is missing required user or role claims.")

    user = await AuthRepository(db).get_user_by_id(user_id)
    if user is None:
        raise InvalidTokenError("User account not found.")

    return SupportDeps(
        user_id=user_id,
        user_role=parse_role(role_str),
        is_verified=user.is_verified,
        is_suspended=user.is_suspended,
    )
