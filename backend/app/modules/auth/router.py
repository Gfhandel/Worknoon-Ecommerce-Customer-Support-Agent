from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import APIRouter, Body, Depends, status

from app.core.celery_tasks import send_email
from app.core.deps import UserRole
from app.core.rate_limit import rate_limit
from app.core.schemas import APIResponse
from app.modules.auth.dependencies import (
    AccessTokenBearer,
    RefreshTokenBearer,
    RoleChecker,
    get_current_user,
)
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    AccessTokenResponse,
    EmailRequest,
    LogoutRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    TokenPairResponse,
    UserCreateRequest,
    UserDTO,
    UserLoginRequest,
)
from app.modules.auth.service import AuthService, get_auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])

verified_user_checker = RoleChecker([UserRole.CUSTOMER, UserRole.MANAGER, UserRole.SUPPORT_AGENT])


@router.post("/send_mail", status_code=status.HTTP_202_ACCEPTED, response_model=APIResponse)
async def send_mail(
    payload: EmailRequest,
    _: bool = Depends(RoleChecker([UserRole.MANAGER, UserRole.SUPPORT_AGENT])),
) -> APIResponse:
    """Queue a welcome email via Celery (restricted to verified managers/support agents)."""
    addresses = [str(addr) for addr in payload.addresses]
    send_email.delay(addresses, "Welcome to our store", "<h1>Welcome</h1>")
    return APIResponse(message="Email sent successfully") # email queued


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    response_model=APIResponse[Dict[str, str]],
    dependencies=[Depends(rate_limit("auth_signup", max_requests=10, window_seconds=60))],
)
async def create_user_account(
    payload: UserCreateRequest,
    service: AuthService = Depends(get_auth_service),
) -> APIResponse[Dict[str, str]]:
    """Create a new user account and dispatch a timed verification email via Celery."""
    user = await service.signup(payload)
    return APIResponse(
        message="Account created. Check your email to verify your account.",
        data={"email": user.email},
    )


@router.get("/verify/{token}", response_model=APIResponse[Dict[str, Optional[datetime]]])
async def verify_user_account(
    token: str,
    service: AuthService = Depends(get_auth_service),
) -> APIResponse[Dict[str, Optional[datetime]]]:
    """Verify a user's email address and record verified_at timestamp."""
    user = await service.verify_account(token)
    
    return APIResponse(
        message="Account verified successfully",
        data={"verified_at": user.verified_at},
    )


@router.post(
    "/login",
    response_model=TokenPairResponse,
    dependencies=[Depends(rate_limit("auth_login", max_requests=15, window_seconds=60))],
)
async def login_user(
    payload: UserLoginRequest,
    service: AuthService = Depends(get_auth_service),
) -> TokenPairResponse:
    """Authenticate a verified user and issue access + refresh JWT tokens."""
    return await service.login(payload)


@router.get("/refresh_token", response_model=AccessTokenResponse)
async def get_new_access_token(
    token_details: Dict[str, Any] = Depends(RefreshTokenBearer()),
    service: AuthService = Depends(get_auth_service),
) -> AccessTokenResponse:
    """Rotate refresh token and issue a fresh access token with full user claims."""
    return await service.refresh_access_token(token_details)


@router.get("/me", response_model=UserDTO)
async def read_current_user(
    current_user: User = Depends(get_current_user),
    _: bool = Depends(verified_user_checker),
    service: AuthService = Depends(get_auth_service),
) -> UserDTO:
    """Return the authenticated, verified user's profile."""
    return service.to_dto(current_user)


@router.post("/logout", response_model=APIResponse)
async def revoke_token(
    payload: Optional[LogoutRequest] = Body(default=None),
    token_details: Dict[str, Any] = Depends(AccessTokenBearer()),
    service: AuthService = Depends(get_auth_service),
) -> APIResponse:
    """Revoke the active access token (and optional refresh token) in Redis blocklist."""
    refresh_token = payload.refresh_token if payload else None
    await service.logout(access_jti=token_details["jti"], refresh_token=refresh_token)

    return APIResponse(message="Logged out successfully")


@router.post(
    "/password-reset-request",
    response_model=APIResponse,
    dependencies=[Depends(rate_limit("auth_password_reset", max_requests=5, window_seconds=60))],
)
async def password_reset_request(
    payload: PasswordResetRequest,
    service: AuthService = Depends(get_auth_service),
) -> APIResponse:
    """Send a timed password-reset link to the user's email via Celery."""
    await service.request_password_reset(str(payload.email))
    return APIResponse(message="Please check your email for instructions to reset your password")


@router.post("/password-reset-confirm/{token}", response_model=APIResponse)
async def reset_account_password(
    token: str,
    payload: PasswordResetConfirmRequest,
    service: AuthService = Depends(get_auth_service),
) -> APIResponse:
    """Confirm password reset using a valid, unexpired reset token."""
    await service.confirm_password_reset(token, payload)
    return APIResponse(message="Password reset successfully")
