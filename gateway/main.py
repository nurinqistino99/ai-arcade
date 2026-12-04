from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import accounts
import db

FORGOT_REPLY = "If that email has an account, a link is on its way."
CODES = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict",
         422: "bad_request", 429: "too_many_requests"}


@asynccontextmanager
async def lifespan(app):
    db.Base.metadata.create_all(db.engine)
    yield


app = FastAPI(title="AI Arcade gateway", lifespan=lifespan)


def error(status, message):
    return JSONResponse({"code": CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(accounts.AccountError)
async def account_error(request: Request, exc: accounts.AccountError):
    return error(exc.status, exc.message)


@app.exception_handler(RequestValidationError)
async def bad_body(request: Request, exc: RequestValidationError):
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


def public(user):
    return {"username": user.username, "game_id": user.game_id}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", status_code=201)
def register(body: SignUp, session: Session = Depends(db.get_db)):
    user = accounts.register(session, body.email, body.username, body.password, body.password_again)
    return public(user)


@app.post("/auth/login")
def login(body: SignIn, session: Session = Depends(db.get_db)):
    return public(accounts.login(session, body.email, body.password))


def reset_in_background(email):
    with db.SessionLocal() as session:
        accounts.request_reset(session, email)


@app.post("/auth/forgot")
def forgot(body: Forgot, background: BackgroundTasks):
    background.add_task(reset_in_background, body.email)
    return {"message": FORGOT_REPLY}


@app.post("/auth/reset")
def reset(body: Reset, session: Session = Depends(db.get_db)):
    if body.password != body.password_again:
        raise accounts.AccountError("The two passwords do not match.")
    accounts.reset_password(session, body.token, body.password)
    return {"message": "Your password has been changed. Please sign in again."}
