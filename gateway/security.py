import secrets
import time
import uuid
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import update
from sqlalchemy.orm import Session

import config
import limits
import logs
from accounts import digest
from arcade import setting
from db import RefreshToken, User, as_utc, get_db, now

ACCESS_COOKIE = "arcade_access"
REFRESH_COOKIE = "arcade_refresh"
COOKIE_SECURE = setting("COOKIE_SECURE", "true").lower() != "false"
SIGN_IN_AGAIN = "Your session has ended. Please sign in again."


def signing_secret():
    secret = setting("JWT_SECRET")
    if len(secret.encode()) < config.MIN_SECRET_BYTES:
        raise RuntimeError(f"JWT_SECRET must be at least {config.MIN_SECRET_BYTES} bytes long.")
    return secret


def refused():
    return HTTPException(401, SIGN_IN_AGAIN)


def make_access_token(user):
    issued = int(time.time())
    claims = {"sub": str(user.id), "iat": issued, "exp": issued + config.ACCESS_MINUTES * 60,
              "jti": uuid.uuid4().hex, "role": user.role, "ver": user.token_version}
    return jwt.encode(claims, signing_secret(), algorithm=config.JWT_ALGORITHM)


def read_token(token):
    try:
        return jwt.decode(token or "", signing_secret(), algorithms=[config.JWT_ALGORITHM],
                          options={"require": ["exp", "sub", "jti"]})
    except jwt.InvalidTokenError:
        raise refused()


def make_refresh_token(db, user, family=None):
    token = secrets.token_urlsafe(32)
    db.add(RefreshToken(token_hash=digest(token), user_id=user.id, family=family or uuid.uuid4().hex,
                        version=user.token_version,
                        expires_at=now() + timedelta(days=config.REFRESH_DAYS)))
    db.commit()
    return token


def end_family(db, family):
    db.execute(update(RefreshToken).where(RefreshToken.family == family, RefreshToken.used_at.is_(None))
               .values(used_at=now()))
    db.commit()


def rotate_refresh_token(db, token):
    token_hash = digest(token or "")
    row = db.get(RefreshToken, token_hash)
    if row is None or as_utc(row.expires_at) <= now():
        raise refused()
    claimed = db.execute(update(RefreshToken)
                         .where(RefreshToken.token_hash == token_hash, RefreshToken.used_at.is_(None))
                         .values(used_at=now()))
    if claimed.rowcount != 1:
        db.rollback()
        end_family(db, row.family)
        raise refused()
    user = db.get(User, row.user_id)
    if user is None or row.version != user.token_version:
        db.commit()
        raise refused()
    return user, make_refresh_token(db, user, row.family)


def end_refresh_token(db, token):
    row = db.get(RefreshToken, digest(token or ""))
    if row is not None:
        end_family(db, row.family)


def revoke_player(db, user_id):
    db.execute(update(User).where(User.id == user_id).values(token_version=User.token_version + 1))
    db.commit()


def cancel_token(claims):
    seconds = int(claims["exp"]) - int(time.time())
    limits.client.set(f"cancelled:{claims['jti']}", "1", ex=max(1, seconds))


def is_cancelled(claims):
    return bool(limits.client.exists(f"cancelled:{claims['jti']}"))


def current_player(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(401, "Please sign in.")
    claims = read_token(token)
    if is_cancelled(claims):
        raise refused()
    user = db.get(User, int(claims["sub"])) if claims["sub"].isdigit() else None
    if user is None or claims.get("ver") != user.token_version:
        raise refused()
    request.state.claims = claims
    logs.note(request, player=user.game_id)  # the Game ID in the log line, never the email
    return user


def set_session_cookies(response, db, user, refresh_token=None):
    refresh_token = refresh_token or make_refresh_token(db, user)
    response.set_cookie(ACCESS_COOKIE, make_access_token(user), max_age=config.ACCESS_MINUTES * 60,
                        httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/")
    response.set_cookie(REFRESH_COOKIE, refresh_token, max_age=config.REFRESH_DAYS * 24 * 3600,
                        httponly=True, secure=COOKIE_SECURE, samesite="strict", path="/auth")


def clear_session_cookies(response):
    response.delete_cookie(ACCESS_COOKIE, path="/", secure=COOKIE_SECURE, httponly=True, samesite="lax")
    response.delete_cookie(REFRESH_COOKIE, path="/auth", secure=COOKIE_SECURE, httponly=True, samesite="strict")
