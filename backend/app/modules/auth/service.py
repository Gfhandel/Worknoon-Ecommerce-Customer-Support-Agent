from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_tasks import send_email
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import UserRole
from app.core.exceptions import (
    AccountNotVerifiedError,
    InvalidCredentialsError,
    InvalidTokenError,
    ResourceNotFound,
    UserAlreadyExistsError,
)
from app.modules.auth.blocklist import TokenBlocklist
from app.modules.auth.models import User
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import (
    AccessTokenResponse,
    PasswordResetConfirmRequest,
    TokenPairResponse,
    UserCreateRequest,
    UserDTO,
    UserLoginRequest,
)
from app.modules.auth.utils import (
    create_access_token,
    create_url_safe_token,
    decode_token,
    decode_url_safe_token,
    generate_passwd_hash,
    verify_password,
)


class AuthService:
    """Domain service for user registration, email verification, JWT auth, and password resets."""

    def __init__(self, repo: AuthRepository, blocklist: TokenBlocklist) -> None:
        self.repo = repo
        self.blocklist = blocklist

    @staticmethod
    def to_dto(user: User) -> UserDTO:
        return UserDTO(
            id=user.id,
            username=user.username,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            role=UserRole(user.role),
            verified_at=user.verified_at,
            suspended_at=user.suspended_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    @staticmethod
    def _build_token_claims(user: User) -> Dict[str, Any]:
        role_val = user.role.value if isinstance(user.role, UserRole) else str(user.role)
        return {
            "email": user.email,
            "user_uid": str(user.id),
            "role": role_val,
        }

    async def signup(self, payload: UserCreateRequest) -> UserDTO:
        existing_email = await self.repo.get_user_by_email(payload.email.lower().strip())
        if existing_email is not None:
            raise UserAlreadyExistsError()
        existing_username = await self.repo.get_user_by_username(payload.username.strip())
        if existing_username is not None:
            raise UserAlreadyExistsError("User with this username already exists")

        new_user = User(
            username=payload.username.strip(),
            email=payload.email.lower().strip(),
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            role=UserRole.CUSTOMER,
            password_hash=generate_passwd_hash(payload.password),
            verified_at=None,
        )
        new_user = await self.repo.create_user(new_user)
        await self.repo.create_starter_order_for_user(new_user.id)

        token = create_url_safe_token({"email": new_user.email})
        frontend_url = settings.FRONTEND_URL.rstrip("/")
        link = f"{frontend_url}/verify?token={token}"
        html = (
            "<h1>Verify your Email</h1>"
            f'<p>Please click this <a href="{link}">link</a> to verify your account.</p>'
        )
        send_email.delay([new_user.email], "Verify Your Email", html)

        return self.to_dto(new_user)

    async def verify_account(self, token: str) -> UserDTO:
        token_data = decode_url_safe_token(token)
        user_email = token_data.get("email")

        if not user_email:
            raise InvalidTokenError("Invalid verification token") # Verification token is missing email claim.

        user = await self.repo.get_user_by_email(user_email)
        if not user:
            raise ResourceNotFound(f"User '{user_email}' not found.")

        if user.verified_at is not None:
            raise InvalidTokenError("This verification link has already been used.")

        user.verified_at = datetime.now(timezone.utc)
        user = await self.repo.update_user(user)

        return self.to_dto(user)

    async def login(self, payload: UserLoginRequest) -> TokenPairResponse:
        user = await self.repo.get_user_by_email(payload.email.lower().strip())
        if user is None or not verify_password(payload.password, user.password_hash):
            raise InvalidCredentialsError()

        if not user.is_verified:
            raise AccountNotVerifiedError()

        claims = self._build_token_claims(user)
        access_token = create_access_token(user_data=claims)
        refresh_token = create_access_token(
            user_data=claims,
            refresh=True,
            expiry=timedelta(days=settings.REFRESH_TOKEN_EXPIRY_DAYS),
        )

        return TokenPairResponse(
            message="Login successful",
            access_token=access_token,
            refresh_token=refresh_token,
            user=self.to_dto(user),
        )

    async def refresh_access_token(self, token_details: Dict[str, Any]) -> AccessTokenResponse:
        expiry_timestamp = token_details.get("exp")
        if not expiry_timestamp or datetime.fromtimestamp(expiry_timestamp, tz=timezone.utc) <= datetime.now(timezone.utc):
            raise InvalidTokenError("Refresh token has expired.")

        user_claims = token_details.get("user") or {}
        user_email = user_claims.get("email")
        if not user_email:
            raise InvalidTokenError("Invalid refresh token") # Refresh token is missing user identity.

        user = await self.repo.get_user_by_email(user_email)
        if not user:
            raise ResourceNotFound(f"User '{user_email}' not found.")
        if not user.is_verified:
            raise AccountNotVerifiedError()

        jti = token_details.get("jti")
        if jti:
            await self.blocklist.add(jti)

        new_access_token = create_access_token(user_data=self._build_token_claims(user))
        return AccessTokenResponse(access_token=new_access_token)

    async def logout(self, access_jti: str, refresh_token: Optional[str] = None) -> None:
        await self.blocklist.add(access_jti, ttl_seconds=settings.ACCESS_TOKEN_EXPIRY_SECONDS)
        
        if refresh_token:
            refresh_data = decode_token(refresh_token)

            if refresh_data and refresh_data.get("jti"):
                await self.blocklist.add(refresh_data["jti"])

    async def request_password_reset(self, email: str) -> None:
        normalized_email = email.lower().strip()
        token = create_url_safe_token({"email": normalized_email})
        base_url = settings.APP_BASE_URL.rstrip("/")
        link = f"{base_url}{settings.API_V1_PREFIX}/auth/password-reset-confirm/{token}"
        html = (
            "<h1>Reset Your Password</h1>"
            f'<p>Please click this <a href="{link}">link</a> to reset your password.</p>'
        )
        
        send_email.delay([normalized_email], "Reset Your Password", html)

    async def confirm_password_reset(
        self,
        token: str,
        payload: PasswordResetConfirmRequest,
    ) -> None:
        token_data = decode_url_safe_token(token)
        user_email = token_data.get("email")
        if not user_email:
            raise InvalidTokenError("Invalid password reset token") # missing email claims

        user = await self.repo.get_user_by_email(user_email)
        if not user:
            raise ResourceNotFound(f"User '{user_email}' not found.")

        user.password_hash = generate_passwd_hash(payload.new_password)
        await self.repo.update_user(user)


def get_auth_service(session: AsyncSession = Depends(get_db)) -> AuthService:
    """FastAPI dependency wiring AsyncSession -> AuthRepository + Redis TokenBlocklist -> AuthService."""
    return AuthService(repo=AuthRepository(session), blocklist=TokenBlocklist())
