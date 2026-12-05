"""Phase 16: arcade.json tells the grader's checker where the pages and endpoints are (brief 10.1).
Every path in it must be a path the website passes on and the gateway really has."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ARCADE = json.loads((ROOT / "arcade.json").read_text(encoding="utf-8"))
GATEWAY = (ROOT / "gateway" / "main.py").read_text(encoding="utf-8")
PROXY = (ROOT / "gateway" / "proxy.py").read_text(encoding="utf-8")
WEB_AREAS = {"health", "auth", "me", "account", "games", "leaderboard"}  # web/server/utils/forwarding.ts


def gateway_path(path):
    assert path.startswith("/api/"), path
    return path[len("/api"):]


def gateway_routes():
    return set(re.findall(r'@app\.(?:get|post|api_route)\("([^"]+)"', GATEWAY))


def test_the_top_level_fields_the_checker_reads_are_there():
    for field in ["web_url", "health_path", "register", "login", "logout_path", "forgot", "me_path", "games",
                  "internal_urls", "eval_command", "report_command"]:
        assert field in ARCADE, field
    assert ARCADE["web_url"] == "http://localhost:3100"
    assert ARCADE["eval_command"] == "python evals/run.py --model fake"
    assert ARCADE["report_command"] == "python report.py --runs 20 --yes"


def test_account_paths_are_real_gateway_routes():
    routes = gateway_routes()
    for path in [ARCADE["health_path"], ARCADE["register"]["path"], ARCADE["login"]["path"], ARCADE["logout_path"],
                 ARCADE["forgot"]["path"], ARCADE["me_path"]]:
        assert gateway_path(path) in routes, path
        assert gateway_path(path).split("/")[1] in WEB_AREAS


def test_form_field_names_match_the_gateway():
    assert set(ARCADE["register"]["fields"].values()) == {"email", "username", "password", "password_again"}
    assert re.search(r"class SignUp\(BaseModel\):[^@]*password_again", GATEWAY)
    assert set(ARCADE["login"]["fields"].values()) == {"email", "password"}
    assert ARCADE["forgot"]["field"] == "email"


@pytest.mark.parametrize("game", ["mystery", "kitchen", "quiz"])
def test_game_paths_are_on_the_gateway_allow_list(game):
    entry = ARCADE["games"][game]
    allowed = re.search(rf'"{game}": \[([^\]]*)\]', PROXY).group(1)
    allowed = set(re.findall(r'"([^"]+)"', allowed))
    for key in ["new", "get", "action"]:
        prefix = f"/api/games/{game}/"
        assert entry[key].startswith(prefix), entry[key]
        assert entry[key][len(prefix):] in allowed, entry[key]
    assert entry["leaderboard"] == f"/api/leaderboard/{game}"
    assert entry["id_field"] == "id"


def test_the_internal_urls_are_the_three_game_ports():
    assert ARCADE["internal_urls"] == [f"http://127.0.0.1:{port}" for port in (8301, 8302, 8303)]
