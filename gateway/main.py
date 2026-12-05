from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

import accounts
import config
import db
import limits
import logs
import mailer
import proxy
import results
import security
from limits import client_ip
from security import current_player

FORGOT_REPLY = "If that email has an account, a link is on its way."
CODES = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 405: "not_allowed", 413: "too_large",
         409: "conflict", 422: "bad_request", 429: "too_many_requests", 502: "game_error",
         503: "game_unavailable", 504: "game_timeout"}


@asynccontextmanager
async def lifespan(app):
    db.Base.metadata.create_all(db.engine)
    yield
    await proxy.close_all()


app = FastAPI(title="AI Arcade gateway", lifespan=lifespan)
logs.watch(app, "gateway")  # one JSON line per request, and a new request ID for every click


@app.middleware("http")
async def do_not_store(request: Request, call_next):
    # Every gateway answer is about a signed-in player or the server, so no browser or proxy may keep a copy.
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def error(status, message, headers=None):
    return JSONResponse({"code": CODES.get(status, "error"), "message": message},
                        status_code=status, headers=headers)


@app.exception_handler(accounts.AccountError)
async def account_error(request: Request, exc: accounts.AccountError):
    logs.note(request, reason=exc.message)
    return error(exc.status, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    logs.note(request, reason=str(exc.detail))
    return error(exc.status_code, str(exc.detail), getattr(exc, "headers", None))


@app.exception_handler(RequestValidationError)
async def bad_body(request: Request, exc: RequestValidationError):
    logs.note(request, reason="invalid body")
    return error(422, "Some fields are missing or too long.")


class SignUp(BaseModel):
    email: str = Field(max_length=320)
    username: str = Field(max_length=100)
    password: str = Field(max_length=1000)
    password_again: str = Field(max_length=1000)


class SignIn(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=1000)


class Forgot(BaseModel):
    email: str = Field(max_length=320)


class Reset(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=1000)
    password_again: str = Field(max_length=1000)


class NewPassword(BaseModel):
    current_password: str = Field(max_length=1000)
    password: str = Field(max_length=1000)
    password_again: str = Field(max_length=1000)


class NewUsername(BaseModel):
    current_password: str = Field(max_length=1000)
    username: str = Field(max_length=100)


class Confirm(BaseModel):
    password: str = Field(max_length=1000)


def public(user):
    return {"username": user.username, "game_id": user.game_id}


@app.get("/health")
def health():
    # password_reset tells the sign-in page whether to offer "Forgot password?" (off in a player build with no email)
    return {"status": "ok", "password_reset": mailer.RESET_ON}


@app.post("/auth/register", status_code=201)
def register(body: SignUp, request: Request, session: Session = Depends(db.get_db)):
    limits.take("register", client_ip(request))
    user = accounts.register(session, body.email, body.username, body.password, body.password_again)
    return public(user)


@app.post("/auth/login")
def login(body: SignIn, request: Request, response: Response, session: Session = Depends(db.get_db)):
    limits.take("login", client_ip(request) + "|" + body.email.strip().lower())
    user = accounts.login(session, body.email, body.password)
    security.set_session_cookies(response, session, user)
    return public(user)


@app.post("/auth/refresh")
def refresh(request: Request, response: Response, session: Session = Depends(db.get_db)):
    user, new_refresh = security.rotate_refresh_token(session, request.cookies.get(security.REFRESH_COOKIE))
    security.set_session_cookies(response, session, user, new_refresh)
    return public(user)


@app.post("/auth/logout")
def logout(request: Request, response: Response, session: Session = Depends(db.get_db)):
    try:
        security.cancel_token(security.read_token(request.cookies.get(security.ACCESS_COOKIE)))
    except HTTPException:
        pass
    security.end_refresh_token(session, request.cookies.get(security.REFRESH_COOKIE))
    security.clear_session_cookies(response)
    return {"message": "You are signed out."}


@app.post("/auth/logout-all")
def logout_all(response: Response, user=Depends(current_player), session: Session = Depends(db.get_db)):
    security.revoke_player(session, user.id)
    security.clear_session_cookies(response)
    return {"message": "You are signed out on every device."}


def reset_in_background(email):
    with db.SessionLocal() as session:
        accounts.request_reset(session, email)


@app.post("/auth/forgot")
def forgot(body: Forgot, request: Request, background: BackgroundTasks):
    if not mailer.RESET_ON:
        logs.note(request, reason="password reset is off")
        return JSONResponse({"code": "reset_off", "message": "Password reset is off."}, status_code=503)
    limits.take("forgot", client_ip(request))
    background.add_task(reset_in_background, body.email)
    return {"message": FORGOT_REPLY}


@app.post("/auth/reset")
def reset(body: Reset, session: Session = Depends(db.get_db)):
    if body.password != body.password_again:
        raise accounts.AccountError("The two passwords do not match.")
    accounts.reset_password(session, body.token, body.password)
    return {"message": "Your password has been changed. Please sign in again."}


@app.get("/me")
def me(response: Response, user=Depends(current_player)):
    response.headers["Cache-Control"] = "no-store"
    return {**public(user), "role": user.role}


@app.get("/me/results")
def my_results(response: Response, user=Depends(current_player), session: Session = Depends(db.get_db)):
    response.headers["Cache-Control"] = "no-store"
    return results.my_results(session, user.id)


@app.get("/me/recent")
def my_recent(response: Response, user=Depends(current_player), session: Session = Depends(db.get_db)):
    response.headers["Cache-Control"] = "no-store"
    return results.recent(session, user.id)


@app.get("/me/achievements")
def my_achievements(response: Response, user=Depends(current_player), session: Session = Depends(db.get_db)):
    response.headers["Cache-Control"] = "no-store"
    return results.achievements(session, user.id)


@app.post("/account/password")
def change_password(body: NewPassword, response: Response, user=Depends(current_player),
                    session: Session = Depends(db.get_db)):
    user = session.merge(user)
    accounts.change_password(session, user, body.current_password, body.password, body.password_again)
    security.set_session_cookies(response, session, user)
    return {"message": "Your password has been changed. Other devices are signed out."}


@app.post("/account/username")
def change_username(body: NewUsername, user=Depends(current_player), session: Session = Depends(db.get_db)):
    user = session.merge(user)
    return public(accounts.change_username(session, user, body.current_password, body.username))


@app.post("/account/delete")
def delete_account(body: Confirm, response: Response, user=Depends(current_player),
                   session: Session = Depends(db.get_db)):
    user = session.merge(user)
    accounts.delete_account(session, user, body.password)
    results.forget_cache()  # the player leaves every board now, not after the cache runs out
    security.clear_session_cookies(response)
    return {"message": "Your account and its data have been deleted."}


def check_game_limits(game, path, method, user):
    limits.take("action", user.id)
    if method == "POST":
        if path == proxy.NEW_GAME_PATHS[game]:
            limits.take("new_game", user.id)
        limits.take_daily_model_action(user.id)


async def play(game, path, request, user):
    """Sign-in has already run (current_player). Then the limits, then the call goes on to the game."""
    await run_in_threadpool(check_game_limits, game, path, request.method, user)
    body = await request.body()
    if len(body) > proxy.MAX_BODY_BYTES:
        raise HTTPException(413, "That is too much text.")

    async def on_report(report):
        await run_in_threadpool(save_report, game, path, user.id, report)

    return await proxy.forward(game, path, request.method, user.game_id, body, on_report)


def save_report(game, path, user_id, report):
    clean = results.check_report(game, path, report)
    if clean:
        with db.SessionLocal() as session:
            results.record_result(session, user_id, game, **clean)


@app.api_route("/games/mystery/{path:path}", methods=["GET", "POST"])
async def mystery(path: str, request: Request, user=Depends(current_player)):
    return await play("mystery", path, request, user)


@app.api_route("/games/kitchen/{path:path}", methods=["GET", "POST"])
async def kitchen(path: str, request: Request, user=Depends(current_player)):
    return await play("kitchen", path, request, user)


@app.api_route("/games/quiz/{path:path}", methods=["GET", "POST"])
async def quiz(path: str, request: Request, user=Depends(current_player)):
    return await play("quiz", path, request, user)


@app.get("/leaderboard/{game}")
def leaderboard(game: str, user=Depends(current_player), session: Session = Depends(db.get_db)):
    if game not in results.GAMES:
        raise HTTPException(404, "There is no game with that name.")
    return results.board(session, game, user.id)


@app.get("/health/games")
async def games_health():
    return await proxy.health()
