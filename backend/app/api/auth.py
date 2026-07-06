"""Authentication endpoints."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db import MongoUnavailable
from app.middleware.auth import get_current_user
from app.services.auth_service import AuthError, authenticate

router = APIRouter(prefix="/auth", tags=["auth"])
log = get_logger(__name__)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    userId: str
    name: str
    email: EmailStr
    role: str
    department: str = ""
    isActive: bool = True


class LoginResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    expiresInMinutes: int
    user: UserResponse


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest) -> LoginResponse:
    settings = get_settings()
    if not settings.jwt_secret:
        raise HTTPException(status_code=503, detail="Auth not configured: JWT_SECRET missing")
    try:
        token, user = authenticate(str(body.email), body.password)
    except AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except MongoUnavailable:
        raise HTTPException(status_code=503, detail="Auth store unavailable")
    return LoginResponse(
        accessToken=token,
        expiresInMinutes=settings.jwt_expire_minutes,
        user=UserResponse(**{k: user.get(k) for k in UserResponse.model_fields}),
    )


@router.get("/me", response_model=UserResponse)
def me(user: dict[str, Any] = Depends(get_current_user)) -> UserResponse:
    return UserResponse(**{k: user.get(k) for k in UserResponse.model_fields})


@router.post("/logout")
def logout(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, str]:
    # Stateless JWT — client discards the token. Endpoint exists so the
    # frontend has an authenticated hook (audit / future revocation list).
    log.info("User logged out: %s", user.get("email"))
    return {"status": "logged_out"}
