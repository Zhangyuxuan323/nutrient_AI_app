from datetime import datetime, timedelta, timezone

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from foodtaste_api.config import Settings
from foodtaste_api.models import User

password_hash = PasswordHash.recommended()
TOKEN_ISSUER = "foodtaste-api"


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, encoded: str) -> bool:
    return password_hash.verify(password, encoded)


def issue_access_token(user: User, settings: Settings) -> tuple[str, int]:
    expires_in_seconds = settings.auth_token_minutes * 60
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": user.id,
            "iss": TOKEN_ISSUER,
            "iat": now,
            "exp": now + timedelta(seconds=expires_in_seconds),
        },
        settings.auth_secret,
        algorithm="HS256",
    )
    return token, expires_in_seconds


def decode_access_token(token: str, settings: Settings) -> str | None:
    try:
        payload = jwt.decode(
            token,
            settings.auth_secret,
            algorithms=["HS256"],
            issuer=TOKEN_ISSUER,
        )
    except InvalidTokenError:
        return None
    subject = payload.get("sub")
    return subject if isinstance(subject, str) else None