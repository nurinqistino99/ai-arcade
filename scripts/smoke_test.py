"""Play through arcade.json against a running arcade, the way the grader's checker does (brief 10.1).

    python scripts/smoke_test.py                                  (the page at http://localhost:3100)
    python scripts/smoke_test.py --url http://localhost:3199      (another address)
    python scripts/smoke_test.py --closed                         (also check the games cannot be reached directly)

It makes a new test account each time, signs in, starts each game, makes one move, reads the leaderboard and signs
out. Only Python's own library is used, so any Python 3.11+ can run it. Exit code 0 means every step worked.
"""
import argparse
import http.cookiejar
import json
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAIT_SECONDS = 60  # a kitchen order is cooked in the background; this is how long we wait for it


class Arcade:
    def __init__(self, url):
        self.url = url.rstrip("/")
        self.browser = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.url + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"} if data else {})
        try:
            with self.browser.open(request, timeout=90) as answer:
                status, text = answer.status, answer.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as error:
            status, text = error.code, error.read().decode("utf-8", "replace")
        try:
            return status, json.loads(text)
        except ValueError:
            return status, text


def check(steps, name, ok, detail=""):
    steps.append(ok)
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail and not ok else ""))


def play_game(arcade, steps, game, entry):
    status, new = arcade.call("POST", entry["new"], entry.get("new_body", {}))
    check(steps, f"{game}: start a game", status in (200, 201, 202) and isinstance(new, dict), f"{status} {new}")
    if not isinstance(new, dict) or entry["id_field"] not in new:
        return
    game_id = new[entry["id_field"]]
    status, view = arcade.call("GET", entry["get"].replace("{id}", game_id))
    check(steps, f"{game}: read the game", status == 200, f"{status} {view}")
    if game == "kitchen":
        # One dish at a time per player (a kitchen rule): wait for the first order before the next one.
        deadline = time.time() + WAIT_SECONDS
        while time.time() < deadline and view.get("status") not in ("served", "refused", "failed"):
            time.sleep(1)
            status, view = arcade.call("GET", entry["get"].replace("{id}", game_id))
        check(steps, "kitchen: the order is finished", view.get("status") in ("served", "refused"), str(view)[:200])
    method = entry.get("action_method", "POST")  # the kitchen's "move" is reading the order (GET)
    status, moved = arcade.call(method, entry["action"].replace("{id}", game_id),
                                entry.get("action_body", {}) if method == "POST" else None)
    check(steps, f"{game}: make a move", status in (200, 201, 202), f"{status} {moved}")
    status, board = arcade.call("GET", entry["leaderboard"])
    check(steps, f"{game}: read the leaderboard", status == 200, f"{status} {board}")


def closed(url):
    try:
        urllib.request.urlopen(url + "/health", timeout=2)
        return False
    except (urllib.error.URLError, OSError):
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help="the page's address (default: web_url in arcade.json)")
    parser.add_argument("--closed", action="store_true", help="also check the internal_urls cannot be reached")
    args = parser.parse_args()
    config = json.loads((ROOT / "arcade.json").read_text(encoding="utf-8"))
    arcade = Arcade(args.url or config["web_url"])
    steps = []
    print(f"Checking {arcade.url}")

    status, health = arcade.call("GET", config["health_path"])
    check(steps, "the page and the gateway answer", status == 200, f"{status} {health}")
    name = "smoke_" + secrets.token_hex(4)
    email = f"{name}@example.com"
    password = secrets.token_urlsafe(18)  # a new random password each time, never printed
    fields = config["register"]["fields"]
    status, answer = arcade.call("POST", config["register"]["path"], {
        fields["email"]: email, fields["username"]: name, fields["password"]: password, fields["again"]: password})
    check(steps, "sign up", status in (200, 201), f"{status} {answer}")
    fields = config["login"]["fields"]
    status, answer = arcade.call("POST", config["login"]["path"], {fields["email"]: email, fields["password"]: password})
    check(steps, "sign in", status == 200, f"{status} {answer}")
    status, me = arcade.call("GET", config["me_path"])
    check(steps, "who am I", status == 200 and isinstance(me, dict) and me.get("username") == name, f"{status} {me}")

    for game, entry in config["games"].items():
        play_game(arcade, steps, game, entry)

    status, answer = arcade.call("POST", config["logout_path"], {})
    check(steps, "sign out", status == 200, f"{status} {answer}")
    status, answer = arcade.call("GET", config["me_path"])
    check(steps, "signed out really means signed out", status == 401, f"{status} {answer}")
    if args.closed:
        for url in config["internal_urls"]:
            check(steps, f"{url} cannot be reached from outside", closed(url))

    print(f"{sum(steps)} of {len(steps)} steps passed.")
    return 0 if all(steps) else 1


if __name__ == "__main__":
    sys.exit(main())
