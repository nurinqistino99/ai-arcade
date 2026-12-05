import asyncio
import re

import httpx
from fastapi import HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

import logs
from arcade import setting

SERVICES = {
    "mystery": setting("MYSTERY_URL", "http://127.0.0.1:8301"),
    "kitchen": setting("KITCHEN_URL", "http://127.0.0.1:8302"),
    "quiz": setting("QUIZ_URL", "http://127.0.0.1:8303"),
}
INTERNAL_SECRET = setting("INTERNAL_SECRET")
TIMEOUT_SECONDS = 60
HEALTH_SECONDS = 2
MAX_BODY_BYTES = 16_000

# Every path a player may reach in each game. Anything not listed is 404 and never reaches the game.
ALLOWED_PATHS = {
    "mystery": ["case", "games", "games/{id}", "games/{id}/ask", "games/{id}/ask/stream", "games/{id}/search",
                "games/{id}/files", "games/{id}/accuse", "games/{id}/confirm"],
    "kitchen": ["allergens", "orders", "orders/{id}"],
    "quiz": ["topics", "games", "games/{id}", "games/{id}/next", "games/{id}/answer", "games/{id}/finish"],
}
NEW_GAME_PATHS = {"mystery": "games", "kitchen": "orders", "quiz": "games"}
ID = r"[A-Za-z0-9_-]{1,64}"

NOT_RUNNING = "This game is not running right now. Please try again later."
TOO_SLOW = "The game took too long to answer. Please try again."
BROKEN = "Something went wrong inside the game. Please try again."
CODES = {400: "bad_request", 403: "forbidden", 404: "not_found", 409: "conflict", 422: "bad_request"}
NO_STORE = {"Cache-Control": "no-store"}


def pattern(path):
    return re.compile(re.escape(path).replace(re.escape("{id}"), ID))


PATTERNS = {game: [pattern(path) for path in paths] for game, paths in ALLOWED_PATHS.items()}


def allowed(game, path):
    return any(rule.fullmatch(path) for rule in PATTERNS.get(game, []))


CLIENTS = {}


def make_client(game):
    """One client per game, made once and reused: making a client takes about a second."""
    if game not in CLIENTS:
        CLIENTS[game] = httpx.AsyncClient(base_url=SERVICES[game], timeout=TIMEOUT_SECONDS)
    return CLIENTS[game]


async def close_all():
    for client in CLIENTS.values():
        await client.aclose()
    CLIENTS.clear()


def shaped(data):
    return isinstance(data, dict) and set(data) == {"code", "message"}


def passthrough(response):
    try:
        data = response.json()
    except ValueError:
        data = None
    if response.status_code >= 500:
        if response.status_code == 503 and shaped(data):
            return JSONResponse(data, status_code=503, headers=NO_STORE)
        raise HTTPException(502, BROKEN)
    if response.status_code >= 400:
        if not shaped(data):
            data = {"code": CODES.get(response.status_code, "error"), "message": "That did not work."}
        return JSONResponse(data, status_code=response.status_code, headers=NO_STORE)
    return JSONResponse(data, status_code=response.status_code, headers=NO_STORE)


async def relay(response):
    try:
        async for text in response.aiter_text():
            yield text
    finally:
        await response.aclose()


async def forward(game, path, method, player, body, on_report=None):
    if not allowed(game, path):
        raise HTTPException(404, "There is no such page in this game.")
    headers = {"x-internal-secret": INTERNAL_SECRET, "x-player-id": player,
               "x-request-id": logs.current_request_id() or logs.new_request_id()}  # the same ID in the game
    if body:
        headers["content-type"] = "application/json"
    client = make_client(game)
    request = client.build_request(method, "/" + path, content=body or None, headers=headers)
    try:
        async with asyncio.timeout(TIMEOUT_SECONDS):
            if not path.endswith("/stream"):
                response = await client.send(request)  # reads the whole answer, and closes it even on failure
            else:
                response = await client.send(request, stream=True)
                if response.status_code == 200:
                    return StreamingResponse(relay(response), media_type=response.headers.get("content-type"),
                                             headers=NO_STORE)
                try:
                    await response.aread()
                finally:
                    await response.aclose()
    except (TimeoutError, httpx.TimeoutException):
        raise HTTPException(504, TOO_SLOW)
    except httpx.HTTPError:
        raise HTTPException(503, NOT_RUNNING)
    if on_report and 200 <= response.status_code < 300:
        await pass_on_report(response, on_report)
    return passthrough(response)


async def pass_on_report(response, on_report):
    """A finished game puts a "report" in its answer. Only the game's answer is read here, never the page's."""
    try:
        data = response.json()
    except ValueError:
        return
    if isinstance(data, dict) and data.get("report") is not None:
        await on_report(data["report"])


async def is_up(game):
    client = make_client(game)  # made before the clock starts: the first one is slow to make
    try:
        async with asyncio.timeout(HEALTH_SECONDS):
            return (await client.get("/health")).status_code == 200
    except (TimeoutError, httpx.HTTPError):
        return False


async def health():
    states = await asyncio.gather(*(is_up(game) for game in SERVICES))
    return {game: "up" if up else "down" for game, up in zip(SERVICES, states)}
