from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class ResourceNotFound(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class RBACPermissionDenied(Exception):
    def __init__(self, message: str = "Insufficient permissions for requested action"):
        self.message = message
        super().__init__(message)


class InvalidTokenError(Exception):
    def __init__(self, message: str = "Token is invalid or has expired"):
        self.message = message
        super().__init__(message)


class AccessTokenRequiredError(Exception):
    def __init__(self, message: str = "Please provide a valid access token"):
        self.message = message
        super().__init__(message)


class RefreshTokenRequiredError(Exception):
    def __init__(self, message: str = "Please provide a valid refresh token"):
        self.message = message
        super().__init__(message)


class AccountNotVerifiedError(Exception):
    def __init__(self, message: str = "Account is not verified. Please check your email."):
        self.message = message
        super().__init__(message)


class InvalidCredentialsError(Exception):
    def __init__(self, message: str = "Invalid email or password"):
        self.message = message
        super().__init__(message)


class UserAlreadyExistsError(Exception):
    def __init__(self, message: str = "User with this email already exists"):
        self.message = message
        super().__init__(message)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(ResourceNotFound)
    async def resource_not_found_handler(request: Request, exc: ResourceNotFound):
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": exc.message, "error": "NOT_FOUND"},
        )

    @app.exception_handler(RBACPermissionDenied)
    async def rbac_denied_handler(request: Request, exc: RBACPermissionDenied):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": exc.message, "error": "FORBIDDEN"},
        )

    @app.exception_handler(InvalidTokenError)
    async def invalid_token_handler(request: Request, exc: InvalidTokenError):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.message, "error": "INVALID_TOKEN"},
        )

    @app.exception_handler(AccessTokenRequiredError)
    async def access_token_required_handler(request: Request, exc: AccessTokenRequiredError):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.message, "error": "ACCESS_TOKEN_REQUIRED"},
        )

    @app.exception_handler(RefreshTokenRequiredError)
    async def refresh_token_required_handler(request: Request, exc: RefreshTokenRequiredError):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.message, "error": "REFRESH_TOKEN_REQUIRED"},
        )

    @app.exception_handler(AccountNotVerifiedError)
    async def account_not_verified_handler(request: Request, exc: AccountNotVerifiedError):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": exc.message, "error": "ACCOUNT_NOT_VERIFIED"},
        )

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_handler(request: Request, exc: InvalidCredentialsError):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.message, "error": "INVALID_CREDENTIALS"},
        )

    @app.exception_handler(UserAlreadyExistsError)
    async def user_already_exists_handler(request: Request, exc: UserAlreadyExistsError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": exc.message, "error": "USER_ALREADY_EXISTS"},
        )
