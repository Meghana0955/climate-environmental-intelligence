"""Registration, login (password + Google), token refresh and logout."""

from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import client_ip, enforce
from app.core.security import ACCESS, REFRESH, create_token, decode_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import GoogleLoginRequest, LoginRequest, RegisterRequest, UserOut
from app.services.google_auth import GoogleAuthError, verify_google_credential

router = APIRouter(prefix="/auth", tags=["auth"])

# Hash of a throwaway password so a login for an unknown email costs the same
# time as a real one (avoids revealing which emails are registered).
_DUMMY_HASH = hash_password("not-a-real-password")


def _set_session_cookies(response: Response, user_id: int) -> None:
    s = get_settings()
    common = dict(httponly=True, secure=s.cookie_secure, samesite="lax")
    response.set_cookie("access_token", create_token(user_id, ACCESS),
                        max_age=s.access_token_minutes * 60, path="/", **common)
    # The refresh cookie is only ever sent to the refresh endpoint.
    response.set_cookie("refresh_token", create_token(user_id, REFRESH),
                        max_age=s.refresh_token_days * 86400, path="/api/auth/refresh", **common)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce(f"register:{client_ip(request)}", 10, 3600)
    user = User(email=body.email.lower(), name=body.name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "An account with this email already exists.")
    _set_session_cookies(response, user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    # Per account (stops guessing one password list) and per IP (stops spraying many accounts).
    enforce(f"login:{body.email.lower()}", 8, 60)
    enforce(f"login-ip:{client_ip(request)}", 30, 60)
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    _set_session_cookies(response, user.id)
    return user


@router.post("/google", response_model=UserOut)
def google_login(body: GoogleLoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce(f"google:{client_ip(request)}", 30, 3600)
    try:
        claims = verify_google_credential(body.credential)
    except GoogleAuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc))

    user = db.scalar(select(User).where(User.google_sub == claims["sub"]))
    if user is None:
        # Link to an existing password account with the same verified email,
        # otherwise create a new Google-only account.
        user = db.scalar(select(User).where(User.email == claims["email"]))
        if user:
            user.google_sub = claims["sub"]
        else:
            user = User(email=claims["email"], name=claims["name"], google_sub=claims["sub"])
            db.add(user)
        db.commit()
    _set_session_cookies(response, user.id)
    return user


@router.post("/refresh", response_model=UserOut)
def refresh(response: Response, refresh_token: Optional[str] = Cookie(default=None), db: Session = Depends(get_db)):
    user_id = decode_token(refresh_token, REFRESH) if refresh_token else None
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired. Please sign in again.")
    _set_session_cookies(response, user.id)
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/api/auth/refresh")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
