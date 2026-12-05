"""Phase 16d: the player build. One program on 127.0.0.1 serves the built page and its /api (no Node.js),
keeps rate limits in memory, and turns password reset off when the player gave no email."""
import smtplib

import pytest
from fastapi.testclient import TestClient

import limits
import mailer
from conftest import PASSWORD, SIGN_UP


@pytest.fixture
def web_dir(tmp_path):
    (tmp_path / "index.html").write_text("<html>the page</html>", encoding="utf-8")
    (tmp_path / "_nuxt").mkdir()
    (tmp_path / "_nuxt" / "app.js").write_text("console.log('app')", encoding="utf-8")
    return tmp_path


@pytest.fixture
def player(session, web_dir, monkeypatch):
    import player
    import security
    monkeypatch.setattr(security, "COOKIE_SECURE", False)  # the player build is plain http://127.0.0.1, like Docker
    with TestClient(player.make_app(web_dir), base_url="http://127.0.0.1:3100") as c:
        yield c


# --- the page ---

def test_the_page_is_served_from_the_built_files(player):
    page = player.get("/")
    assert page.status_code == 200 and "the page" in page.text
    assert player.get("/_nuxt/app.js").text == "console.log('app')"


def test_every_page_address_opens_the_app_which_then_shows_the_right_screen(player):
    page = player.get("/games/mystery")
    assert page.status_code == 200 and "the page" in page.text


def test_the_page_has_the_same_safety_headers_as_the_nuxt_server(player):
    headers = player.get("/").headers
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["x-frame-options"] == "DENY"


def test_no_file_outside_the_page_folder_can_be_read(player):
    for path in ["/%2e%2e/main.py", "/..%2fmain.py", "/_nuxt/%2e%2e/%2e%2e/main.py"]:
        answer = player.get(path)
        assert "import" not in answer.text, path


# --- the /api, with the same rules as web/server/api/[...path].ts ---

def test_api_paths_reach_the_gateway(player):
    answer = player.get("/api/health")
    assert answer.status_code == 200 and answer.json()["status"] == "ok"


@pytest.mark.parametrize("path", ["/api/docs", "/api/openapi.json", "/api/auth/%2e%2e/docs", "/api/games/../docs",
                                  "/api/", "/api/health/" + "x" * 300])
def test_only_allowed_api_paths_reach_the_gateway(player, path):
    answer = player.get(path)
    assert answer.status_code == 404
    assert answer.json() == {"code": "not_found", "message": "There is no such page."}


def test_the_gateway_documentation_is_not_published(player):
    for path in ["/docs", "/openapi.json"]:
        assert "openapi" not in player.get(path).text.lower()


def test_sign_in_cookies_work_under_api(player):
    player.post("/api/auth/register", json=SIGN_UP)
    answer = player.post("/api/auth/login", json={"email": SIGN_UP["email"], "password": PASSWORD})
    assert answer.status_code == 200
    cookies = answer.headers.get_list("set-cookie")
    refresh = next(cookie for cookie in cookies if cookie.startswith("arcade_refresh="))
    assert "Path=/api/auth" in refresh and "Path=/auth;" not in refresh
    assert player.get("/api/me").json()["username"] == SIGN_UP["username"]
    assert player.post("/api/auth/refresh").status_code == 200, "the refresh cookie comes back to /api/auth"


# --- rate limits in memory ---

def test_memory_redis_url_keeps_the_limits_in_this_program(monkeypatch):
    store = limits.make_client("memory://")
    monkeypatch.setattr(limits, "client", store)
    for _ in range(5):
        limits.take("login", "127.0.0.1")
    with pytest.raises(Exception) as refused:
        limits.take("login", "127.0.0.1")
    assert refused.value.status_code == 429


# --- password reset ---

def test_health_says_whether_password_reset_is_on(client, monkeypatch):
    assert client.get("/health").json()["password_reset"] is True
    monkeypatch.setattr(mailer, "RESET_ON", False)
    assert client.get("/health").json()["password_reset"] is False


def test_forgot_password_says_it_is_off_when_no_email_was_set_up(client, outbox, monkeypatch):
    monkeypatch.setattr(mailer, "RESET_ON", False)
    answer = client.post("/auth/forgot", json={"email": SIGN_UP["email"]})
    assert answer.status_code == 503
    assert answer.json() == {"code": "reset_off", "message": "Password reset is off."}
    assert outbox == []


class FakeServer:
    calls = []

    def __init__(self, host, port, timeout):
        FakeServer.calls = [("connect", host, port)]

    def __enter__(self):
        return self

    def __exit__(self, *problem):
        return False

    def starttls(self, context=None):
        FakeServer.calls.append(("starttls",))

    def login(self, user, password):
        FakeServer.calls.append(("login", user))

    def send_message(self, message):
        FakeServer.calls.append(("send", message["To"]))


def test_mail_with_a_player_email_signs_in_over_tls(monkeypatch):
    monkeypatch.setattr(smtplib, "SMTP", FakeServer)
    monkeypatch.setattr(mailer, "SMTP_USER", "player@example.com")
    monkeypatch.setattr(mailer, "SMTP_PASSWORD", "app-password")
    mailer.send("friend@example.com", "Hi", "Body")
    assert [call[0] for call in FakeServer.calls] == ["connect", "starttls", "login", "send"]


def test_the_local_test_mailbox_needs_no_sign_in(monkeypatch):
    monkeypatch.setattr(smtplib, "SMTP", FakeServer)
    monkeypatch.setattr(mailer, "SMTP_USER", "")
    mailer.send("friend@example.com", "Hi", "Body")
    assert [call[0] for call in FakeServer.calls] == ["connect", "send"]
