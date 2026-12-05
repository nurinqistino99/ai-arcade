"""The player build's one address: the built Nuxt page and its /api, in one program, on 127.0.0.1.

In the developer build the Nuxt server passes /api/... on to the gateway (web/server/api/[...path].ts).
The player build has no Node.js, so this file does the same job with the same rules:
- only the areas the page uses (health, auth, me, account, games, leaderboard), plain path parts only;
- no query string is passed on;
- the refresh cookie the gateway sets on /auth is moved to /api/auth, where the page calls it;
- every other address is the page itself: index.html opens, and the app shows the right screen.
Run with:  uvicorn player:app   (WEB_DIR is the folder `nuxt generate` made).
"""
import re
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, JSONResponse
from starlette.staticfiles import StaticFiles

from arcade import setting

AREAS = {"health", "auth", "me", "account", "games", "leaderboard"}
SEGMENT = re.compile(r"[A-Za-z0-9_-]{1,64}")
NOT_FOUND = {"code": "not_found", "message": "There is no such page."}
# The same headers the Nuxt server adds to every page (web/nuxt.config.ts, routeRules).
PAGE_HEADERS = [(b"cache-control", b"no-store"), (b"x-content-type-options", b"nosniff"),
                (b"referrer-policy", b"no-referrer"), (b"x-frame-options", b"DENY")]


def allowed_path(path):
    """The same rule as allowedPath() in web/server/utils/forwarding.ts."""
    if not path or len(path) > 200:
        return False
    parts = path.split("/")
    return parts[0] in AREAS and all(SEGMENT.fullmatch(part) for part in parts)


def page_cookie(set_cookie):
    """The same rule as pageCookie() in forwarding.ts: Path=/auth becomes Path=/api/auth."""
    return re.sub(r";\s*Path=/auth\b", "; Path=/api/auth", set_cookie, flags=re.IGNORECASE)


class Page(StaticFiles):
    """The built page. An address that is not a file opens index.html. StaticFiles itself refuses any path that
    leads outside the folder (such as /../main.py), so those also just open the page."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except HTTPException as problem:
            if problem.status_code != 404:
                return JSONResponse({"code": "not_allowed", "message": "That did not work."}, problem.status_code)
            return FileResponse(Path(self.directory) / "index.html")


def make_app(web_dir=None, api=None):
    if api is None:
        import main
        api = main.app
    page = Page(directory=str(web_dir or setting("WEB_DIR")))

    async def app(scope, receive, send):
        if scope["type"] != "http":
            return await api(scope, receive, send)  # start and stop go to the gateway (it makes its tables)
        path = scope["path"]
        if path == "/api" or path.startswith("/api/"):
            inner = path[len("/api/"):]
            if not allowed_path(inner):
                answer = JSONResponse(NOT_FOUND, status_code=404, headers={"cache-control": "no-store"})
                return await answer(scope, receive, send)
            scope = dict(scope, path="/" + inner, raw_path=("/" + inner).encode(), query_string=b"")

            async def send_api(message):
                if message["type"] == "http.response.start":
                    message["headers"] = [
                        (name, page_cookie(value.decode("latin-1")).encode("latin-1")
                         if name.lower() == b"set-cookie" else value)
                        for name, value in message["headers"]]
                await send(message)
            return await api(scope, receive, send_api)

        async def send_page(message):
            if message["type"] == "http.response.start":
                ours = {name for name, _ in PAGE_HEADERS}
                message["headers"] = [header for header in message["headers"]
                                      if header[0].lower() not in ours] + PAGE_HEADERS
            await send(message)
        return await page(scope, receive, send_page)

    return app


def __getattr__(name):
    # "uvicorn player:app" asks this module for `app`; it is made only then, so the tests can call make_app().
    if name == "app":
        return make_app()
    raise AttributeError(name)
