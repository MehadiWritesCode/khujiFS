import secrets
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from khujifs.chat.commands import Response, confirm, handle_command, preview_for
from khujifs.chat.searcher import SearchEngine
from khujifs.indexing.refresh import refresh
from khujifs.memory.db import connect
from khujifs.retrieval.dense import index_db_tag

PENDING_TTL_SECONDS = 300
MAX_PENDING = 50
INDEX_HTML = Path(__file__).with_name("index.html")


class CommandIn(BaseModel):
    text: str = Field(max_length=500)


class ChooseIn(BaseModel):
    choice_id: str
    file_id: int


class ConfirmIn(BaseModel):
    preview_id: str
    typed: str = Field(default="", max_length=500)


class PendingStore:
    """Keeps previews and pick-lists in server memory. The browser only gets a random
    id; approval tokens never leave the server. Every id works once and expires."""

    def __init__(self, ttl: float = PENDING_TTL_SECONDS, limit: int = MAX_PENDING):
        self._items: dict[str, tuple[float, Response]] = {}
        self._lock = threading.Lock()
        self._ttl = ttl
        self._limit = limit

    def put(self, response: Response) -> str:
        now = time.time()
        with self._lock:
            self._items = {k: v for k, v in self._items.items() if now - v[0] <= self._ttl}
            while len(self._items) >= self._limit:
                self._items.pop(next(iter(self._items)))
            key = secrets.token_urlsafe(16)
            self._items[key] = (now, response)
        return key

    def take(self, key: str) -> Response | None:
        with self._lock:
            item = self._items.pop(key, None)
        if item is None or time.time() - item[0] > self._ttl:
            return None
        return item[1]


def _file_view(r: dict) -> dict:
    return {
        "file_id": r["file_id"],
        "name": r["name"],
        "path": r["path"],
        "snippet": r.get("snippet", "") or "",
    }


def _view(response: Response, pending: PendingStore) -> dict:
    out = {"kind": response.kind, "message": response.message, "intent": response.intent}
    if response.kind in ("results", "choose"):
        out["results"] = [_file_view(r) for r in response.results]
    if response.kind == "choose":
        out["choice_id"] = pending.put(response)
    if response.kind == "preview" and response.plan is not None:
        plan = response.plan
        is_delete = plan.op == "DELETE"
        out["preview_id"] = pending.put(response)
        out["plan"] = {
            "op": plan.op,
            "source": plan.source,
            "target": "Recycle Bin" if is_delete else plan.target,
            "size": plan.size,
            "type_name": Path(plan.source).name if is_delete else "",
            "items": list(plan.items),
        }
    return out


def create_app(db_path="sandbox.db", trash=None, allowed_hosts=None,
               search_mode="keyword", file_language=None, index_dir="indexes",
               auto_build=False) -> FastAPI:
    db_path = Path(db_path).resolve()
    allowed = {h.lower() for h in (allowed_hosts or {"127.0.0.1", "localhost"})}
    pending = PendingStore()
    lock = threading.Lock()

    @contextmanager
    def open_db():
        # one connection per request: sqlite connections must not cross threads
        conn = connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    with open_db() as conn:
        refresh(conn, db_path)  # rescan known folders, then read new or changed files
        # the model and FAISS index are loaded once here, not per request
        engine = SearchEngine(conn, search_mode, file_language,
                              index_db_tag(db_path), index_dir, auto_build)

    def check_host(request: Request) -> None:
        host = request.headers.get("host", "").split(":")[0].lower()
        if host not in allowed:
            raise HTTPException(403, "host not allowed")

    def check_post(request: Request) -> None:
        check_host(request)
        if request.headers.get("x-khujifs") != "1":
            raise HTTPException(403, "missing X-KhujiFS header")

    app = FastAPI(title="KhujiFS", docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/", response_class=HTMLResponse, dependencies=[Depends(check_host)])
    def index():
        return INDEX_HTML.read_text(encoding="utf-8")

    @app.get("/api/info", dependencies=[Depends(check_host)])
    def info():
        return {"database": db_path.name, "search": engine.note}

    @app.post("/api/command", dependencies=[Depends(check_post)])
    def command(body: CommandIn):
        with lock, open_db() as conn:
            search = engine.for_connection(conn)
            return _view(handle_command(conn, body.text, search=search), pending)

    @app.post("/api/choose", dependencies=[Depends(check_post)])
    def choose(body: ChooseIn):
        response = pending.take(body.choice_id)
        if response is None or response.kind != "choose":
            raise HTTPException(404, "unknown or expired choice")
        if body.file_id not in {r["file_id"] for r in response.results}:
            raise HTTPException(400, "file is not one of the offered choices")
        with lock, open_db() as conn:
            return _view(preview_for(conn, response.command, body.file_id), pending)

    @app.post("/api/confirm", dependencies=[Depends(check_post)])
    def confirm_endpoint(body: ConfirmIn):
        response = pending.take(body.preview_id)
        if response is None:
            return {"ok": False, "message": "Unknown or expired preview. Nothing was changed."}
        with lock, open_db() as conn:
            result = confirm(conn, response, body.typed, trash=trash)
        return {"ok": result.ok, "message": result.message}

    return app
