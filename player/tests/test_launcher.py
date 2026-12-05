"""Phase 16d: the player build's launcher (brief 10: player build). Only its rules are tested here; the window and
the real start are checked by running the build (player/README.md and the release workflow)."""
import os
import socket
import sys
from pathlib import Path

import pytest

PLAYER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLAYER))

import build  # noqa: E402
import launcher  # noqa: E402

DEFAULTS = {"LLM_PROVIDER": "openai", "LLM_MODEL": "some-model", "PRICE_INPUT_PER_M": "0.1",
            "SMTP_HOST": "smtp.example.com", "SMTP_PORT": "587"}


@pytest.fixture
def install(tmp_path):
    return launcher.Layout(tmp_path / "AI Arcade")


@pytest.fixture
def data(tmp_path):
    folder = tmp_path / "data"
    folder.mkdir()
    return folder


def ports():
    return {"page": 3100, "mystery": 50001, "kitchen": 50002, "quiz": 50003}


# --- where the player's things live ---

def test_data_folder_on_windows_is_the_players_own_local_app_data():
    folder = launcher.data_dir("Windows", {"LOCALAPPDATA": r"C:\Users\amy\AppData\Local"}, Path("C:/Users/amy"))
    assert folder == Path(r"C:\Users\amy\AppData\Local") / "AI Arcade"


def test_data_folder_on_linux_follows_xdg():
    assert launcher.data_dir("Linux", {}, Path("/home/amy")) == Path("/home/amy/.local/share/ai-arcade")
    assert launcher.data_dir("Linux", {"XDG_DATA_HOME": "/data/amy"}, Path("/home/amy")) == Path("/data/amy/ai-arcade")


def test_settings_are_kept_between_starts_and_secrets_are_made_once(data):
    settings = launcher.load_settings(data)
    assert launcher.ensure_secrets(settings) is True
    settings["LLM_API_KEY"] = "the-players-key"
    launcher.save_settings(data, settings)
    again = launcher.load_settings(data)
    assert launcher.ensure_secrets(again) is False, "an update must not make new secrets (players stay signed in)"
    assert again == settings
    assert len(again["JWT_SECRET"]) >= 64 and again["JWT_SECRET"] != again["INTERNAL_SECRET"]


@pytest.mark.skipif(os.name == "nt", reason="file modes are a Linux idea; on Windows the folder is the user's own")
def test_settings_file_is_readable_by_the_player_only(data):
    launcher.save_settings(data, {"LLM_API_KEY": "k"})
    assert (data / launcher.SETTINGS_FILE).stat().st_mode & 0o077 == 0


def test_the_first_run_pop_up_is_needed_until_there_is_a_key():
    assert launcher.needs_setup({}, DEFAULTS) is True
    assert launcher.needs_setup({"LLM_API_KEY": "  "}, DEFAULTS) is True
    assert launcher.needs_setup({"LLM_API_KEY": "k"}, DEFAULTS) is False
    assert launcher.needs_setup({}, {"LLM_PROVIDER": "fake"}) is False, "the practice model needs no key"


def test_defaults_file_never_carries_a_key_or_password(tmp_path):
    path = tmp_path / "defaults.env"
    path.write_text("# model choice\nLLM_PROVIDER=openai\nLLM_MODEL=\"some-model\"\n\nLLM_API_KEY=sk-oops\n"
                    "SMTP_PASSWORD=oops\nINTERNAL_SECRET=oops\n", encoding="utf-8")
    assert launcher.read_defaults(path) == {"LLM_PROVIDER": "openai", "LLM_MODEL": "some-model"}


# --- what each service is told ---

def test_the_gateway_uses_sqlite_memory_limits_and_the_built_page(install, data):
    settings = {"LLM_API_KEY": "k", "INTERNAL_SECRET": "i" * 64, "JWT_SECRET": "j" * 64}
    env = launcher.service_env("gateway", install, data, settings, DEFAULTS, ports(), {})
    assert env["DATABASE_URL"] == "sqlite:///" + (data / "arcade.db").as_posix()
    assert env["REDIS_URL"] == "memory://"
    assert env["WEB_DIR"] == str(install.app / "web")
    assert env["COOKIE_SECURE"] == "false"
    assert env["TRUSTED_PROXIES"] == ""
    assert env["SITE_URL"] == "http://127.0.0.1:3100"
    assert env["MYSTERY_URL"] == "http://127.0.0.1:50001"
    assert env["QUIZ_URL"] == "http://127.0.0.1:50003"
    assert env["JWT_SECRET"] == "j" * 64 and env["INTERNAL_SECRET"] == "i" * 64
    assert env["ARCADE_NO_DOTENV"] == "1"
    assert env["LOG_DIR"] == str(data / "logs")


def test_password_reset_is_off_without_the_players_email(install, data):
    env = launcher.service_env("gateway", install, data, {"LLM_API_KEY": "k"}, DEFAULTS, ports(), {})
    assert env["PASSWORD_RESET"] == "off"
    settings = {"LLM_API_KEY": "k", "SMTP_USER": "amy@example.com", "SMTP_PASSWORD": "app-pass"}
    env = launcher.service_env("gateway", install, data, settings, DEFAULTS, ports(), {})
    assert env["PASSWORD_RESET"] == "on"
    assert (env["SMTP_HOST"], env["SMTP_PORT"], env["SMTP_USER"]) == ("smtp.example.com", "587", "amy@example.com")
    assert env["MAIL_FROM"] == "AI Arcade <amy@example.com>"


def test_games_get_the_model_settings_and_the_key_but_not_the_sign_in_secret(install, data):
    settings = {"LLM_API_KEY": "the-key", "INTERNAL_SECRET": "i" * 64, "JWT_SECRET": "j" * 64}
    env = launcher.service_env("mystery", install, data, settings, DEFAULTS, ports(), {})
    assert (env["LLM_PROVIDER"], env["LLM_MODEL"], env["LLM_API_KEY"]) == ("openai", "some-model", "the-key")
    assert env["PRICE_INPUT_PER_M"] == "0.1"
    assert env["INTERNAL_SECRET"] == "i" * 64
    assert "JWT_SECRET" not in env and "DATABASE_URL" not in env
    assert env["MYSTERY_DB"] == str(data / "mystery.db")


def test_each_service_sees_only_its_own_libraries(install, data):
    env = launcher.service_env("kitchen", install, data, {}, DEFAULTS, ports(), {})
    path = env["PYTHONPATH"].split(os.pathsep)
    assert path[:2] == [str(install.app / "kitchen"), str(install.libs / "kitchen")]
    assert str(install.app / "shared") in path and str(install.app / "harness") in path
    assert not any("mystery" in part or "quiz" in part or "gateway" in part for part in path)


def test_nothing_from_the_computers_own_environment_changes_the_arcade(install, data):
    computer = {"PATH": "/usr/bin", "LLM_API_KEY": "someone-elses", "MODEL_KITCHEN_CRITIC": "x", "DATABASE_URL": "x",
                "PYTHONPATH": "/somewhere", "SYSTEMROOT": r"C:\Windows"}
    env = launcher.service_env("kitchen", install, data, {"LLM_API_KEY": "mine"}, DEFAULTS, ports(), computer)
    assert env["PATH"] == "/usr/bin" and env["SYSTEMROOT"] == r"C:\Windows"
    assert env["LLM_API_KEY"] == "mine"
    assert "MODEL_KITCHEN_CRITIC" not in env and "DATABASE_URL" not in env
    assert "/somewhere" not in env["PYTHONPATH"]


def test_the_practice_mode_needs_no_key(install, data):
    env = launcher.service_env("quiz", install, data, {}, DEFAULTS, ports(), {}, practice=True)
    assert env["LLM_PROVIDER"] == "fake" and env["LLM_MODEL"] == "fake" and env["LLM_API_KEY"] == ""


def test_a_busy_port_is_replaced_by_a_free_one():
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        busy = taken.getsockname()[1]
        other = launcher.free_port(busy)
        assert other != busy and other > 0


def test_each_service_is_started_through_the_launcher_so_its_libraries_are_a_site_folder(install):
    # A site folder also runs the libraries' .pth files (pywin32, used by CrewAI on Windows, needs them).
    command = launcher.command("gateway", install, 3100)
    assert command == [str(install.python), str(install.app / "player" / "launcher.py"),
                       "--serve", "gateway", "--port", "3100"]


def test_serve_registers_the_libraries_and_picks_the_right_app(install, monkeypatch):
    added, ran = [], {}
    monkeypatch.setattr(launcher.site, "addsitedir", added.append)
    monkeypatch.setattr(launcher.os, "chdir", lambda folder: ran.setdefault("folder", folder))
    fake_uvicorn = type("Uvicorn", (), {"run": staticmethod(lambda app, **options: ran.update(app=app, **options))})
    monkeypatch.setitem(sys.modules, "uvicorn", fake_uvicorn)
    launcher.serve("gateway", 3100, install)
    assert added == [str(install.libs / "gateway")]
    assert ran["app"] == "player:app" and ran["host"] == "127.0.0.1" and ran["port"] == 3100
    assert ran["folder"] == install.app / "gateway"
    launcher.serve("quiz", 50003, install)
    assert ran["app"] == "main:app"


# --- the build ---

def test_the_build_refuses_a_bundle_with_a_secret_in_it(tmp_path):
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "fine.py").write_text("print('hello')", encoding="utf-8")
    assert build.problems(tmp_path) == []
    (tmp_path / "libs").mkdir()
    (tmp_path / "libs" / ".env.example").write_text("X=", encoding="utf-8")  # a library's blank template is fine
    assert build.problems(tmp_path) == []
    (tmp_path / "app" / ".env").write_text("X=1", encoding="utf-8")
    (tmp_path / "app" / "oops.py").write_text("KEY = 'sk-" + "a" * 30 + "'", encoding="utf-8")
    (tmp_path / "app" / "games.db").write_text("", encoding="utf-8")
    found = build.problems(tmp_path)
    assert any(".env" in problem for problem in found)
    assert any("oops.py" in problem for problem in found)
    assert any("games.db" in problem for problem in found)


def test_the_build_defaults_take_only_model_choices_from_the_environment():
    environment = {"LLM_PROVIDER": "openai", "LLM_MODEL": "m", "MODEL_QUIZ_PROFESSOR": "p",
                   "PRICE_OUTPUT_PER_M": "0.5", "LLM_API_KEY": "sk-secret", "SMTP_HOST": "smtp.example.com",
                   "JWT_SECRET": "x", "HOME": "/home/ci"}
    lines = build.defaults_text(environment)
    assert "LLM_PROVIDER=openai" in lines and "MODEL_QUIZ_PROFESSOR=p" in lines and "SMTP_HOST=smtp.example.com" in lines
    assert "sk-secret" not in lines and "JWT_SECRET" not in lines and "HOME" not in lines


def test_compiling_skips_library_templates_and_never_stops_the_build(tmp_path):
    # CrewAI ships templates such as "class {{crew_name}}():" that are not Python; our code never runs them.
    (tmp_path / "lib" / "templates").mkdir(parents=True)
    (tmp_path / "lib" / "good.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "lib" / "templates" / "crew.py").write_text("class {{crew_name}}():\n    pass\n", encoding="utf-8")
    assert build.precompile(sys.executable, [tmp_path / "lib"]) is True
    assert list((tmp_path / "lib" / "__pycache__").glob("good*.pyc"))
    (tmp_path / "lib" / "broken.py").write_text("def (:\n", encoding="utf-8")
    assert build.precompile(sys.executable, [tmp_path / "lib"]) is False  # a warning, not a stop
