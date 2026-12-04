"""A pretend game service for the gateway tests. It uses the real from_gateway check, and echoes back
what it received so a test can see exactly what the gateway forwarded."""
import asyncio
import json

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from arcade import from_gateway


def make_game(name):
    app = FastAPI()

    @app.exception_handler(StarletteHTTPException)
    async def shaped(request, exc):
        return JSONResponse({"code": "forbidden", "message": str(exc.detail)}, status_code=exc.status_code)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.api_route("/{path:path}", methods=["GET", "POST"])
    async def echo(path: str, request: Request, player: str = Depends(from_gateway)):
        if path == "games/slow/ask":
            await asyncio.sleep(3)
        if path == "games/broken/ask":
            return PlainTextResponse("Traceback: secret internal detail", status_code=500)
        if path == "games/sad/ask":
            return JSONResponse({"code": "bad_request", "message": "Ask a shorter question."}, status_code=400)
        if path.endswith("/ask/stream"):
            async def words():
                for word in ("I ", "was ", "in ", "the ", "library."):
                    yield word
            return StreamingResponse(words(), media_type="text/plain")
        raw = await request.body()
        said = json.loads(raw).get("game_says") if raw.startswith(b"{") else None
        if said is not None:
            # The test plays the game service here: this is what a real game puts in its finished view.
            return {"id": path.split("/")[1] if "/" in path else path, "status": "finished", "report": said}
        return {"game": name, "path": path, "method": request.method, "player": player,
                "body": (await request.body()).decode(),
                "headers": {k: v for k, v in request.headers.items() if k != "x-internal-secret"},
                "query": str(request.url.query)}

    return app
