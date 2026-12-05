from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import case
import games
import logs
import tracing
from arcade import from_gateway
from graph import ModelDown

app = FastAPI(title="Midnight Mansion")
tracing.enable('mystery')  # full prompts to Phoenix, only if PHOENIX_COLLECTOR_ENDPOINT is set
logs.watch(app, "mystery", from_gateway=True)  # one JSON line per request, with the request ID the gateway sent
CODES = {400: "bad_request", 403: "forbidden", 404: "not_found", 409: "conflict", 422: "bad_request",
         503: "model_unavailable"}


def error(status, message):
    return JSONResponse({"code": CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(games.GameError)
async def game_error(request: Request, exc: games.GameError):
    logs.note(request, reason=exc.message)
    return error(exc.status, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    logs.note(request, reason=str(exc.detail))
    return error(exc.status_code, str(exc.detail))


class Ask(BaseModel):
    suspect: str = Field(max_length=10)
    question: str = Field(max_length=1000)


class Search(BaseModel):
    room: str = Field(max_length=10)


class Files(BaseModel):
    question: str = Field(max_length=1000)


class Accuse(BaseModel):
    suspect: str = Field(max_length=10)
    weapon: str = Field(max_length=10)


class Confirm(BaseModel):
    sure: bool


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/case")
def public_case(player: str = Depends(from_gateway)):
    return case.public_case()


@app.post("/games")
def new_game(player: str = Depends(from_gateway)):
    return games.new_game(player)


@app.get("/games/{game_id}")
def view(game_id: str, player: str = Depends(from_gateway)):
    return games.view(game_id, player)


@app.post("/games/{game_id}/ask")
def ask(game_id: str, body: Ask, player: str = Depends(from_gateway)):
    return games.act(game_id, player, {"action": "ask", **body.model_dump()})


@app.post("/games/{game_id}/ask/stream")
def ask_stream(game_id: str, body: Ask, player: str = Depends(from_gateway)):
    words = games.stream_ask(game_id, player, {"action": "ask", **body.model_dump()})

    def safe():
        try:
            yield from words
        except ModelDown:
            yield "\n(The suspect stopped talking. Please try again.)"

    return StreamingResponse(safe(), media_type="text/plain; charset=utf-8")


@app.post("/games/{game_id}/search")
def search(game_id: str, body: Search, player: str = Depends(from_gateway)):
    return games.act(game_id, player, {"action": "search", **body.model_dump()})


@app.post("/games/{game_id}/files")
def files(game_id: str, body: Files, player: str = Depends(from_gateway)):
    return games.act(game_id, player, {"action": "files", **body.model_dump()})


@app.post("/games/{game_id}/accuse")
def accuse(game_id: str, body: Accuse, player: str = Depends(from_gateway)):
    return games.act(game_id, player, {"action": "accuse", **body.model_dump()})


@app.post("/games/{game_id}/confirm")
def confirm(game_id: str, body: Confirm, player: str = Depends(from_gateway)):
    return games.confirm(game_id, player, body.sure)
