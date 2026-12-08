import hashlib
import logging
from datetime import datetime, timedelta, timezone

import bcrypt
from joserfc import jwt
from joserfc.errors import JoseError
from joserfc.jwk import OctKey

from config import JWT_SECRET, settings

logger = logging.getLogger(__name__)


def hash_password(password: str) -> str:
    logger.info("[auth]: hashing password")
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed_password: str | None) -> bool:
    if hashed_password is None:
        logger.warning("[auth]: password verification failed — account has no password")
        return False
    try:
        result = bcrypt.checkpw(password.encode(), hashed_password.encode())
    except ValueError:
        logger.warning("[auth]: password verification failed — unreadable password or hash")
        return False
    if result:
        logger.info("[auth]: password verification succeeded")
    else:
        logger.warning("[auth]: password verification failed")
    return result


_KEY = OctKey.import_key(JWT_SECRET)
_CLAIMS = jwt.JWTClaimsRegistry()


def password_mark(hashed_password: str | None) -> str:
    """Changes whenever the password does, so a token can say which one it was issued under."""
    return hashlib.sha256((hashed_password or "").encode()).hexdigest()[:16]


def create_token(user) -> str:
    logger.info("[auth]: creating token for user %s with role %s", user.id, user.role.value)
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expiry_hours)
    payload = {
        "sub": str(user.id),
        "role": user.role.value,
        "exp": int(expire.timestamp()),
        "pwd": password_mark(user.hashed_password),
    }
    return jwt.encode({"alg": "HS256"}, payload, _KEY)


def decode_token(token: str) -> dict | None:
    try:
        decoded = jwt.decode(token, _KEY, algorithms=["HS256"])
        _CLAIMS.validate(decoded.claims)
    except (JoseError, ValueError) as exc:
        logger.warning("[auth]: token decode failed — %s", exc)
        return None
    logger.info("[auth]: token decoded successfully for user %s", decoded.claims.get("sub"))
    return decoded.claims
