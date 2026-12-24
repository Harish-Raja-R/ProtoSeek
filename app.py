import os

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from search import Engine

app = FastAPI(title="ProtoSeek", version="1.0")
app.mount("/static", StaticFiles(directory="static"), name="static")
engine = Engine(os.getenv("INDEX", "data/catalog"))


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/api/info")
def info():
    return dict(
        methods=engine.methods(),
        documents=len(engine.by_id),
        statuses=sorted(set(engine.status)),
        mode=engine.meta["mode"],
        rows=len(engine.docs),
        fallback=len(engine.meta["metadata_fallback"]),
        sha256=engine.meta["sha256"],
    )


@app.get("/api/search")
def search(
    q: str = Query(min_length=1, max_length=512),
    method: str = "bm25",
    k: int = Query(10, ge=1, le=50),
    depth: int = Query(50, ge=10, le=200),
    current: bool = False,
    since: int = 0,
    status: str = "",
):
    if not q.strip():
        raise HTTPException(422, "Enter a query")
    try:
        return engine.search(q, method, k, depth, current, since, status)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
