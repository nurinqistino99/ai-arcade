import re
from datetime import timedelta

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError

import accounts
import config
import db
from accounts import AccountError
from conftest import PASSWORD


def make_player(session, email="nurin@example.com", username="nurin"):
    return accounts.register(session, email, username, PASSWORD, PASSWORD)


def token_from(mail):
    return re.search(r"#token=([A-Za-z0-9_\-]+)", mail["body"]).group(1)


def all_stored_text(session):
    values = []
    for table in db.Base.metadata.sorted_tables:
        for row in session.execute(select(table)).all():
            values.extend(str(v) for v in row)
    return " ".join(values)


# --- check_username ---

@pytest.mark.parametrize("name", ["ab", "a" * 21, "has space", "dash-name", "emoji😀", ""])
def test_username_with_wrong_length_or_characters_is_refused(name):
    with pytest.raises(AccountError):
        accounts.check_username(name)


@pytest.mark.parametrize("name", ["admin", "ADMIN", "Root", "moderator"])
def test_reserved_username_is_refused_in_any_capitals(name):
    with pytest.raises(AccountError, match="reserved"):
        accounts.check_username(name)


def test_offensive_username_is_refused():
    with pytest.raises(AccountError):
        accounts.check_username("big_idiot_99")


@pytest.mark.parametrize("name", ["abc", "Nurin_99", "a" * 20])
def test_good_username_is_accepted(name):
    assert accounts.check_username(name) == name


# --- check_password ---

def test_short_password_is_refused():
    with pytest.raises(AccountError, match=f"at least {config.MIN_PASSWORD}"):
        accounts.check_password("a" * (config.MIN_PASSWORD - 1), "x@example.com", "someone")


def test_too_long_password_is_refused():
    with pytest.raises(AccountError, match=f"at most {config.MAX_PASSWORD}"):
        accounts.check_password("a" * (config.MAX_PASSWORD + 1), "x@example.com", "someone")


@pytest.mark.parametrize("weak", ["password123", "PASSWORD123", "1234567890", "qwertyuiop"])
def test_common_password_is_refused(weak):
    with pytest.raises(AccountError, match="common"):
        accounts.check_password(weak, "x@example.com", "someone")


def test_password_equal_to_email_is_refused():
    with pytest.raises(AccountError, match="email or username"):
        accounts.check_password("Nurin@Example.com", "nurin@example.com", "someone")


def test_password_equal_to_username_is_refused():
    with pytest.raises(AccountError, match="email or username"):
        accounts.check_password("Long_Username_1", "x@example.com", "long_username_1")


def test_good_password_is_accepted():
    assert accounts.check_password(PASSWORD, "x@example.com", "someone") == PASSWORD


# --- register ---

def test_register_saves_a_player_with_lowercase_email_and_game_id(session):
    user = accounts.register(session, "  Nurin@Example.COM ", "  Nurin ", PASSWORD, PASSWORD)
    assert user.email == "nurin@example.com"
    assert user.username == "Nurin"
    assert re.fullmatch(r"AR-[A-Z0-9]{8}", user.game_id)
    assert user.role == "player" and user.token_version == 0


def test_bad_email_is_refused(session):
    with pytest.raises(AccountError, match="real email"):
        accounts.register(session, "not-an-email", "nurin", PASSWORD, PASSWORD)


def test_two_password_boxes_must_match(session):
    with pytest.raises(AccountError, match="do not match"):
        accounts.register(session, "nurin@example.com", "nurin", PASSWORD, PASSWORD + "x")


def test_weak_password_is_refused_at_sign_up(session):
    with pytest.raises(AccountError):
        accounts.register(session, "nurin@example.com", "nurin", "password123", "password123")
    assert session.scalar(select(db.User)) is None


def test_same_email_in_different_capitals_is_refused(session):
    make_player(session)
    with pytest.raises(AccountError) as error:
        accounts.register(session, "NURIN@example.com", "someone_else", PASSWORD, PASSWORD)
    assert error.value.status == 409
    assert error.value.message == "That email or username is taken."


def test_same_username_in_different_capitals_is_refused(session):
    make_player(session)
    with pytest.raises(AccountError) as error:
        accounts.register(session, "other@example.com", "NURIN", PASSWORD, PASSWORD)
    assert error.value.status == 409


def test_database_itself_refuses_duplicate_email_in_any_capitals(session):
    make_player(session)
    session.add(db.User(email="NURIN@EXAMPLE.COM", username="other", game_id="AR-ZZZZZZZZ", password_hash="x"))
    with pytest.raises(IntegrityError):
        session.commit()


def test_database_itself_refuses_duplicate_username_in_any_capitals(session):
    make_player(session)
    session.add(db.User(email="other@example.com", username="NURIN", game_id="AR-ZZZZZZZZ", password_hash="x"))
    with pytest.raises(IntegrityError):
        session.commit()


# --- password storage ---

def test_stored_value_is_an_argon2_hash_and_not_the_password(session):
    user = make_player(session)
    session.expire_all()
    stored = session.get(db.User, user.id).password_hash
    assert stored.startswith("$argon2")
    assert PASSWORD not in stored
    assert stored != accounts.hasher.hash(PASSWORD), "every hash has its own random salt"


def test_password_never_appears_anywhere_in_the_database(session, outbox):
    make_player(session)
    accounts.login(session, "nurin@example.com", PASSWORD)
    accounts.request_reset(session, "nurin@example.com")
    assert PASSWORD not in all_stored_text(session)


# --- login ---

def test_login_with_the_right_password_returns_the_player(session):
    make_player(session)
    assert accounts.login(session, "  NURIN@example.com ", PASSWORD).username == "nurin"


def test_wrong_password_and_unknown_email_give_the_same_message(session):
    make_player(session)
    with pytest.raises(AccountError) as wrong_password:
        accounts.login(session, "nurin@example.com", "Wrong-Password-1")
    with pytest.raises(AccountError) as unknown_email:
        accounts.login(session, "nobody@example.com", PASSWORD)
    with pytest.raises(AccountError) as broken_email:
        accounts.login(session, "not-an-email", PASSWORD)
    messages = {e.value.message for e in (wrong_password, unknown_email, broken_email)}
    statuses = {e.value.status for e in (wrong_password, unknown_email, broken_email)}
    assert messages == {"Email or password is wrong."}
    assert statuses == {401}


def test_unknown_email_still_checks_a_dummy_hash(session, monkeypatch):
    checked = []
    real = accounts.hasher

    class Spy:
        def verify(self, stored, password):
            checked.append(stored)
            return real.verify(stored, password)

    monkeypatch.setattr(accounts, "hasher", Spy())
    with pytest.raises(AccountError):
        accounts.login(session, "nobody@example.com", PASSWORD)
    assert checked == [accounts.DUMMY_HASH]


# --- forgot and reset ---

def test_forgot_password_for_unknown_email_sends_nothing_and_says_nothing(session, outbox):
    assert accounts.request_reset(session, "nobody@example.com") is None
    assert accounts.request_reset(session, "not-an-email") is None
    assert outbox == []


def test_forgot_password_mails_a_link_and_stores_only_the_hash(session, outbox):
    make_player(session)
    accounts.request_reset(session, "Nurin@example.com")
    assert len(outbox) == 1 and outbox[0]["to"] == "nurin@example.com"
    assert config.SITE_URL in outbox[0]["body"]
    token = token_from(outbox[0])
    assert len(token) >= 43
    row = session.scalar(select(db.ResetToken))
    assert row.token_hash == accounts.digest(token)
    assert token not in all_stored_text(session)


def test_reset_link_expires_after_reset_minutes(session, outbox):
    make_player(session)
    before = db.now()
    accounts.request_reset(session, "nurin@example.com")
    expires = db.as_utc(session.scalar(select(db.ResetToken)).expires_at)
    assert timedelta(minutes=config.RESET_MINUTES - 1) < expires - before <= timedelta(minutes=config.RESET_MINUTES, seconds=5)


def test_reset_link_works_once_then_fails(session, outbox):
    make_player(session)
    accounts.request_reset(session, "nurin@example.com")
    token = token_from(outbox[0])
    accounts.reset_password(session, token, "Brand-New-Pass-7")
    assert accounts.login(session, "nurin@example.com", "Brand-New-Pass-7")
    with pytest.raises(AccountError, match="invalid or has expired"):
        accounts.reset_password(session, token, "Another-Pass-88")
    with pytest.raises(AccountError):
        accounts.login(session, "nurin@example.com", PASSWORD)


def test_expired_reset_link_fails(session, outbox):
    make_player(session)
    accounts.request_reset(session, "nurin@example.com")
    row = session.scalar(select(db.ResetToken))
    row.expires_at = db.now() - timedelta(seconds=1)
    session.commit()
    with pytest.raises(AccountError, match="invalid or has expired"):
        accounts.reset_password(session, token_from(outbox[0]), "Brand-New-Pass-7")


def test_unknown_reset_token_fails(session):
    with pytest.raises(AccountError, match="invalid or has expired"):
        accounts.reset_password(session, "made-up-token", "Brand-New-Pass-7")


def test_reset_checks_the_new_password_with_the_sign_up_rules(session, outbox):
    make_player(session)
    accounts.request_reset(session, "nurin@example.com")
    token = token_from(outbox[0])
    with pytest.raises(AccountError, match="common"):
        accounts.reset_password(session, token, "password123")
    accounts.reset_password(session, token, "Brand-New-Pass-7")


def test_reset_ends_every_session_of_the_player(session, outbox):
    user = make_player(session)
    accounts.request_reset(session, "nurin@example.com")
    accounts.reset_password(session, token_from(outbox[0]), "Brand-New-Pass-7")
    session.expire_all()
    assert session.get(db.User, user.id).token_version == 1


# --- change password, change username, delete account ---

def test_change_password_needs_the_current_password(session):
    user = make_player(session)
    with pytest.raises(AccountError, match="Current password is wrong"):
        accounts.change_password(session, user, "Wrong-Password-1", "Brand-New-Pass-7", "Brand-New-Pass-7")
    accounts.change_password(session, user, PASSWORD, "Brand-New-Pass-7", "Brand-New-Pass-7")
    assert accounts.login(session, "nurin@example.com", "Brand-New-Pass-7")
    assert user.token_version == 1


def test_change_username_needs_the_current_password_and_the_rules(session):
    user = make_player(session)
    with pytest.raises(AccountError, match="Current password is wrong"):
        accounts.change_username(session, user, "Wrong-Password-1", "detective")
    with pytest.raises(AccountError, match="reserved"):
        accounts.change_username(session, user, PASSWORD, "admin")
    accounts.change_username(session, user, PASSWORD, "detective")
    assert user.username == "detective"


def test_change_username_to_a_taken_name_is_refused(session):
    make_player(session, "other@example.com", "taken_name")
    user = make_player(session)
    with pytest.raises(AccountError) as error:
        accounts.change_username(session, user, PASSWORD, "TAKEN_NAME")
    assert error.value.status == 409


def test_delete_account_needs_the_password_and_removes_the_data(session, outbox):
    user = make_player(session)
    accounts.request_reset(session, "nurin@example.com")
    with pytest.raises(AccountError, match="Current password is wrong"):
        accounts.delete_account(session, user, "Wrong-Password-1")
    accounts.delete_account(session, user, PASSWORD)
    assert session.scalar(select(db.User)) is None
    assert session.scalar(select(db.ResetToken)) is None
