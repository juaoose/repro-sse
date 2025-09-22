from fastapi import FastAPI
from fastapi.responses import StreamingResponse

import json
import time
import asyncio

app = FastAPI()

def fake_json_streamer():
    t0 = time.time()
    for i in range(10):
        print(f"Chunk being yielded (time {int((time.time()-t0)*1000)}ms)", flush=True)
        yield json.dumps( {"message": "Hello World"}) + '\n'
        time.sleep(0.5)
    print(f"Over (time {int((time.time()-t0)*1000)}ms)", flush=True)

@app.get("/test")
async def test():
    return StreamingResponse(fake_json_streamer(), media_type='text/event-stream')