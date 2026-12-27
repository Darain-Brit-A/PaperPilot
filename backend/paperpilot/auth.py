"""Who is asking. Supabase JWT when SUPABASE_URL is set; otherwise one fixed local user."""
from functools import lru_cache
from uuid import UUID

import jwt
from fastapi import HTTPException, Request

from . import config

DEV_USER = UUID("00000000-0000-0000-0000-000000000001")


@lru_cache
def _jwks(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{url}/auth/v1/.well-known/jwks.json")


def _signing_key(url: str, token: str):
    return _jwks(url).get_signing_key_from_jwt(token).key


def current_user(request: Request) -> UUID:
    url = config.get("SUPABASE_URL").rstrip("/")
    if not url:
        if config.get("APP_ENV") == "production":
            raise HTTPException(503, "Auth is not configured")
        return DEV_USER
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Sign in first")
    try:
        claims = jwt.decode(token, _signing_key(url, token), algorithms=["ES256", "RS256"],
                            audience="authenticated", issuer=f"{url}/auth/v1", options={"require": ["exp", "sub"]})
        return UUID(claims["sub"])
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(401, "Invalid or expired session")
