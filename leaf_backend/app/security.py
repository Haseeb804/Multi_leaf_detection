from __future__ import annotations

import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from jose import JWTError, jwt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings


JWT_ALGORITHM = "HS256"
REFRESH_COOKIE = "leafcare_refresh"
PASSWORDS = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)


class SlidingWindowLimiter:
    def __init__(self) -> None:
        self._events: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def allow(self, key: str, bucket: str, limit: int, window_s: int = 60) -> bool:
        now = time.monotonic()
        events = self._events[(key, bucket)]
        while events and events[0] <= now - window_s:
            events.popleft()
        if len(events) >= limit:
            return False
        events.append(now)
        return True


def get_client_ip(request: Any, trust_proxy: bool) -> str:
    if trust_proxy:
        forwarded = request.headers.get("x-forwarded-for", "").split(",", 1)[0].strip()
        if forwarded:
            return forwarded[:64]
    return request.client.host if request.client else "unknown"


def hash_password(password: str) -> str:
    return PASSWORDS.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return PASSWORDS.verify(password_hash, password)
    except (VerificationError, VerifyMismatchError):
        return False


def create_access_token(user_id: str, settings: Settings) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": user_id,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_minutes),
        },
        settings.jwt_secret,
        algorithm=JWT_ALGORITHM,
    )


def decode_access_token(token: str, settings: Settings) -> str:
    try:
        subject = jwt.decode(
            token, settings.jwt_secret, algorithms=[JWT_ALGORITHM]
        ).get("sub")
        return str(UUID(subject))
    except (JWTError, ValueError, TypeError) as exc:
        raise ValueError("Invalid or expired access token") from exc


def make_refresh_token() -> tuple[str, str, str]:
    token = secrets.token_urlsafe(48)
    return token, hashlib.sha256(token.encode()).hexdigest(), str(uuid4())


def store_refresh_token(
    session: Session,
    user_id: str,
    token_hash: str,
    family_id: str,
    expires_at: datetime,
    user_agent: str,
    ip_address: str,
) -> None:
    session.execute(
        text(
            """INSERT INTO refresh_tokens
                (user_id, family_id, token_hash, expires_at, user_agent, ip_address)
                VALUES (:user_id, :family_id, :token_hash, :expires_at,
                        :user_agent, CAST(:ip_address AS inet))"""
        ),
        {
            "user_id": user_id,
            "family_id": family_id,
            "token_hash": token_hash,
            "expires_at": expires_at,
            "user_agent": user_agent[:500],
            "ip_address": ip_address,
        },
    )


def rotate_refresh_token(
    session: Session,
    raw_token: str,
    settings: Settings,
    user_agent: str,
    ip_address: str,
) -> tuple[dict[str, Any], str, int] | None:
    old_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    row = session.execute(
        text(
            """SELECT id, user_id, family_id, expires_at, revoked_at
               FROM refresh_tokens WHERE token_hash=:token_hash FOR UPDATE"""
        ),
        {"token_hash": old_hash},
    ).mappings().first()
    if not row:
        return None
    expires = row["expires_at"]
    if row["revoked_at"] is not None or expires <= datetime.now(timezone.utc):
        session.execute(
            text("UPDATE refresh_tokens SET revoked_at=now() WHERE family_id=:family_id"),
            {"family_id": row["family_id"]},
        )
        return None
    new_token, new_hash, _ = make_refresh_token()
    new_id = session.execute(
        text(
            """INSERT INTO refresh_tokens
                (user_id, family_id, token_hash, expires_at, user_agent, ip_address)
                VALUES (:user_id, :family_id, :token_hash, :expires_at,
                        :user_agent, CAST(:ip_address AS inet)) RETURNING id"""
        ),
        {
            "user_id": str(row["user_id"]),
            "family_id": str(row["family_id"]),
            "token_hash": new_hash,
            "expires_at": datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_days),
            "user_agent": user_agent[:500],
            "ip_address": ip_address,
        },
    ).scalar_one()
    session.execute(
        text(
            "UPDATE refresh_tokens SET revoked_at=now(), replaced_by=:new_id WHERE id=:old_id"
        ),
        {"new_id": new_id, "old_id": row["id"]},
    )
    user = session.execute(
        text(
            "SELECT id, email, full_name, preferred_language, is_active "
            "FROM users WHERE id=:user_id"
        ),
        {"user_id": str(row["user_id"])},
    ).mappings().first()
    if not user or not user["is_active"]:
        session.execute(
            text("UPDATE refresh_tokens SET revoked_at=now() WHERE family_id=:family_id"),
            {"family_id": row["family_id"]},
        )
        return None
    return dict(user), new_token, settings.access_token_minutes * 60