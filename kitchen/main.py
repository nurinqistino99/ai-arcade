from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import jobs
import logs
import tracing
import rules
from arcade import from_gateway

app = FastAPI(title="Fridge Wars")
tracing.enable('kitchen')  # full prompts to Phoenix, only if PHOENIX_COLLECTOR_ENDPOINT is set
logs.watch(app, "kitchen", from_gateway=True)  # one JSON line per request, with the request ID the gateway sent
CODES = {400: "bad_request", 403: "forbidden", 404: "not_found", 409: "conflict", 422: "bad_request"}


def error(status, message):
    return JSONResponse({"code": CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(jobs.JobError)
async def job_error(request: Request, exc: jobs.JobError):
    logs.note(request, reason=exc.message)
    return error(exc.status, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    logs.note(request, reason=str(exc.detail))
    return error(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def bad_body(request: Request, exc: RequestValidationError):
    logs.note(request, reason="invalid order")
    return error(422, "Please check the order: ingredients, allergies and servings.")


class Order(BaseModel):
    ingredients: list[str] = Field(max_length=jobs.MAX_ITEMS)
    allergies: list[str] = Field(default_factory=list, max_length=len(rules.ALLERGENS))
    servings: int = 2


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/allergens")
def allergens(player: str = Depends(from_gateway)):
    return {"allergens": sorted(rules.ALLERGENS)}


@app.post("/orders", status_code=202)
def new_order(order: Order, player: str = Depends(from_gateway)):
    return jobs.start(player, order.model_dump())


@app.get("/orders/{order_id}")
def order_status(order_id: str, player: str = Depends(from_gateway)):
    return jobs.view(order_id, player)
