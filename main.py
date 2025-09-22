import asyncio
import gzip
import json
import time
from typing import Callable, List

from fastapi import FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import StreamingResponse
from fastapi.routing import APIRoute
from pydantic import TypeAdapter
from typing_extensions import NotRequired, TypedDict


class GzipRequest(Request):
    async def body(self) -> bytes:
        if not hasattr(self, "_body"):
            body = await super().body()
            if "gzip" in self.headers.getlist("Content-Encoding"):
                body = gzip.decompress(body)
                print(body)
            self._body = body
        return self._body


class GzipRoute(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            request = GzipRequest(request.scope, request.receive)
            return await original_route_handler(request)

        return custom_route_handler


app = FastAPI()
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=5)
app.router.route_class = GzipRoute


class CompletionRequest(TypedDict):
    """Request payload for code completion."""

    id: str
    repo: str
    filepath: str
    content: str
    cursor: int


ta_request = TypeAdapter(CompletionRequest)


def fake_json_streamer():
    t0 = time.time()
    for i in range(10):
        print(
            f"Chunk being yielded (time {int((time.time() - t0) * 1000)}ms)", flush=True
        )
        yield json.dumps({"message": "Hello World"}) + "\n"
        time.sleep(0.5)
    print(f"Over (time {int((time.time() - t0) * 1000)}ms)", flush=True)


@app.post("/test")
async def test(request: Request):
    headers = {"Accept-Encoding": "gzip"}
    request_start = time.perf_counter()

    print("[SSE] request received", flush=True)
    body = await request.body()

    print(
        f"[SSE] get request body +{time.perf_counter() - request_start:.3f}s",
        flush=True,
    )

    completion_request = ta_request.validate_json(body)

    print(
        f"[SSE] validate_json +{time.perf_counter() - request_start:.3f}s",
        flush=True,
    )

    return StreamingResponse(
        fake_json_streamer(), media_type="text/event-stream", headers=headers
    )
