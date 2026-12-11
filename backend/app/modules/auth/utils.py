import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import bcrypt
import jwt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import settings
from app.core.exceptions import InvalidTokenError

logger = logging.getLogger(__name__)

_url_serializer = URLSafeTimedSerializer(
    secret_key=settings.JWT_SECRET,
    salt="email-configuration",
)


def generate_passwd_hash(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(
    user_data: Dict[str, Any],
    expiry: Optional[timedelta] = None,
    refresh: bool = False,
) -> str:
    """Create a signed JWT access or refresh token using UTC timestamps."""
    now = datetime.now(timezone.utc)
    delta = expiry if expiry is not None else timedelta(seconds=settings.ACCESS_TOKEN_EXPIRY_SECONDS)
        
    payload = {
        "user": user_data,
        "exp": now + delta,
        "iat": now,
        "jti": str(uuid.uuid4()),
        "refresh": refresh,
    }
    
    return jwt.encode(
        payload=payload,
        key=settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT token, returning None if invalid or expired."""
    try:
        return jwt.decode(
            jwt=token,
            key=settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.PyJWTError as exc:
        logger.warning("JWT decode failed: %s", exc)
        return None


def create_url_safe_token(data: Dict[str, Any]) -> str:
    """Create a signed URL-safe token for email verification or password reset."""
    return _url_serializer.dumps(data)


def decode_url_safe_token(token: str, max_age: Optional[int] = None) -> Dict[str, Any]:
    """Decode and enforce expiration on a URL-safe token."""
    ttl = max_age if max_age is not None else settings.EMAIL_TOKEN_EXPIRY_SECONDS
    try:
        data = _url_serializer.loads(token, max_age=ttl)
        if not isinstance(data, dict):
            raise InvalidTokenError("Invalid token payload") # Malformed token payload.
        return data
    except SignatureExpired as exc:
        raise InvalidTokenError("Verification or reset token has expired.") from exc
    except BadSignature as exc:
        raise InvalidTokenError("Invalid verification or reset token.") from exc
