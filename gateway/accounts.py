import hashlib
import hmac
import re
import secrets
import string
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

import config
import mailer
from db import ResetToken, User, as_utc, now

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))
WRONG_LOGIN = "Email or password is wrong."
BAD_RESET = "This reset link is invalid or has expired. Please ask for a new one."
GAME_ID_LETTERS = string.ascii_uppercase + string.digits


class AccountError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def clean_email(email):
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise AccountError("Type a real email address.")


def check_username(username):
    if not re.fullmatch(config.USERNAME_PATTERN, username):
        raise AccountError("Username must be 3 to 20 characters: letters, numbers or underscore only.")
    lowered = username.lower()
    if lowered in config.RESERVED_NAMES:
        raise AccountError("That username is reserved. Please choose another.")
    if any(word in lowered for word in config.OFFENSIVE_WORDS):
        raise AccountError("Please choose a friendlier username.")
    return username


def check_password(password, email, username):
    if len(password) < config.MIN_PASSWORD:
        raise AccountError(f"Password must be at least {config.MIN_PASSWORD} characters.")
    if len(password) > config.MAX_PASSWORD:
        raise AccountError(f"Password must be at most {config.MAX_PASSWORD} characters.")
    lowered = password.lower()
    if lowered in config.COMMON_PASSWORDS:
        raise AccountError("That password is too common. Please choose another.")
    if lowered in (email.lower(), username.lower()):
        raise AccountError("Password must not be the same as your email or username.")
    return password


def new_game_id():
    return config.GAME_ID_PREFIX + "".join(secrets.choice(GAME_ID_LETTERS) for _ in range(8))


def save(db, thing):
    db.add(thing)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AccountError("That email or username is taken.", 409)
    return thing


def register(db, email, username, password, again):
    email = clean_email(email)
    username = check_username(username.strip())
    check_password(password, email, username)
    if not hmac.compare_digest(password.encode(), again.encode()):
        raise AccountError("The two passwords do not match.")
    user = User(email=email, username=username, game_id=new_game_id(), password_hash=hasher.hash(password))
    return save(db, user)


def find_user(db, email):
    return db.scalar(select(User).where(func.lower(User.email) == email))


def password_ok(user, password):
    try:
        return hasher.verify(user.password_hash if user else DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return False


def login(db, email, password):
    try:
        user = find_user(db, clean_email(email))
    except AccountError:
        user = None
    if not password_ok(user, password) or user is None:
        raise AccountError(WRONG_LOGIN, 401)
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(password)
        db.commit()
    return user


def request_reset(db, email):
    try:
        user = find_user(db, clean_email(email))
    except AccountError:
        return None
    if user is None:
        return None
    token = secrets.token_urlsafe(32)
    db.add(ResetToken(token_hash=digest(token), user_id=user.id,
                      expires_at=now() + timedelta(minutes=config.RESET_MINUTES)))
    db.commit()
    mailer.send_reset_link(user.email, token)
    return None


def end_sessions(user):
    user.token_version += 1


def reset_password(db, token, new_password):
    token_hash = digest(token or "")
    row = db.get(ResetToken, token_hash)
    if row is None or row.used_at is not None or as_utc(row.expires_at) <= now():
        raise AccountError(BAD_RESET)
    user = db.get(User, row.user_id)
    check_password(new_password, user.email, user.username)
    claimed = db.execute(update(ResetToken)
                         .where(ResetToken.token_hash == token_hash, ResetToken.used_at.is_(None))
                         .values(used_at=now()))
    if claimed.rowcount != 1:
        db.rollback()
        raise AccountError(BAD_RESET)
    user.password_hash = hasher.hash(new_password)
    end_sessions(user)
    db.commit()
    return user


def require_password(user, password):
    if not password_ok(user, password):
        raise AccountError("Current password is wrong.", 403)


def change_password(db, user, current_password, new_password, again):
    require_password(user, current_password)
    check_password(new_password, user.email, user.username)
    if not hmac.compare_digest(new_password.encode(), again.encode()):
        raise AccountError("The two passwords do not match.")
    user.password_hash = hasher.hash(new_password)
    end_sessions(user)
    db.commit()
    return user


def change_username(db, user, current_password, new_username):
    require_password(user, current_password)
    user.username = check_username(new_username.strip())
    return save(db, user)


def delete_account(db, user, password):
    require_password(user, password)
    db.delete(user)
    db.commit()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()
