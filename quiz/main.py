from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import engine
import logs
import tracing
import rules
from arcade import from_gateway

app = FastAPI(title="Quiz Showdown")
tracing.enable('quiz')  # full prompts to Phoenix, only if PHOENIX_COLLECTOR_ENDPOINT is set
logs.watch(app, "quiz", from_gateway=True)  # one JSON line per request, with the request ID the gateway sent
CODES = {400: "bad_request", 403: "forbidden", 404: "not_found", 422: "bad_request", 503: "model_unavailable"}


def error(status, message):
    return JSONResponse({"code": CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(rules.BadMove)
async def bad_move(request: Request, exc: rules.BadMove):
    logs.note(request, reason=str(exc))
    return error(400, str(exc))


@app.exception_handler(engine.NotFound)
async def not_found(request: Request, exc: engine.NotFound):
    logs.note(request, reason=str(exc))
    return error(404, str(exc))


@app.exception_handler(engine.ModelDown)
async def model_down(request: Request, exc: engine.ModelDown):
    logs.note(request, reason=str(exc))
    return error(503, str(exc))


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    logs.note(request, reason=str(exc.detail))
    return error(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def bad_body(request: Request, exc: RequestValidationError):
    logs.note(request, reason="invalid body")
    return error(422, "Please check what you sent.")


class NewGame(BaseModel):
    topic: str = Field(max_length=40)


class Pick(BaseModel):
    choice: int = Field(strict=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/topics")
def topics(player: str = Depends(from_gateway)):
    return {"topics": rules.TOPICS, "rounds": rules.ROUNDS, "seconds": rules.ANSWER_SECONDS}


@app.post("/games", status_code=201)
def new_game(body: NewGame, player: str = Depends(from_gateway)):
    return engine.new_game(player, body.topic).view()


@app.get("/games/{game_id}")
def show(game_id: str, player: str = Depends(from_gateway)):
    return engine.get(game_id, player).view()


@app.post("/games/{game_id}/next")
def next_round(game_id: str, player: str = Depends(from_gateway)):
    return engine.get(game_id, player).next_round()


@app.post("/games/{game_id}/answer")
def answer(game_id: str, body: Pick, player: str = Depends(from_gateway)):
    return engine.get(game_id, player).answer(player, body.choice)


@app.post("/games/{game_id}/finish")
def finish(game_id: str, player: str = Depends(from_gateway)):
    return engine.get(game_id, player).finish_round()
