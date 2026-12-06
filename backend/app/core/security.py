from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("Password cannot exceed 72 UTF-8 bytes.")

    password_hash = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt(rounds=12)
    )

    return password_hash.decode("utf-8")


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    try:
        password_bytes = plain_password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError, AttributeError):
        return False


def create_access_token(
    user_id: int,
    role: str,
    token_version: int
) -> tuple[str, int]:
    secret_key = settings.JWT_SECRET_KEY

    if not secret_key or len(secret_key) < 32:
        raise RuntimeError("JWT secret configuration is invalid.")

    expires_in = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES

    if expires_in <= 0:
        raise RuntimeError("JWT expiration must be positive.")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=expires_in)

    payload = {
    "sub": str(user_id),
    "role": role,
    "tv": token_version,
    "iat": now,
    "exp": expires_at,
}

    token = jwt.encode(
        payload,
        secret_key,
        algorithm=settings.JWT_ALGORITHM
    )

    return token, expires_in * 60


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM]
        )
    except (JWTError, ValueError, TypeError):
        return None
