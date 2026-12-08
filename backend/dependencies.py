import uuid

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import Session

from database import get_session
from models.user import User, UserRole
from config import OIDC_ONLY
from services.auth import decode_token, password_mark

_bearer = HTTPBearer()


_OPEN_BEFORE_A_NEW_PASSWORD = ("/auth/me", "/auth/change-password")


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    session: Session = Depends(get_session),
) -> User:
    payload = decode_token(credentials.credentials)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")

    user = session.get(User, uuid.UUID(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    # Tokens from before this claim existed carry none, and run out within a day.
    if "pwd" in payload and payload["pwd"] != password_mark(user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    if user.must_change_password and OIDC_ONLY is False and request.url.path not in _OPEN_BEFORE_A_NEW_PASSWORD:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Choose a new password first.")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user
