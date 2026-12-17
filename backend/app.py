from __future__ import annotations

import json
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from openai import AsyncOpenAI
from pydantic import BaseModel, Field, ValidationError

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"
load_dotenv(ROOT / "backend" / ".env")

APP_ENV = os.getenv("TASKING_ENV", "development").lower()
API_TOKEN = os.getenv("TASKING_API_TOKEN", "").strip()
LLM_API_KEY = os.getenv("TASKING_LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("TASKING_LLM_BASE_URL", "").strip() or None
LLM_MODEL = os.getenv("TASKING_LLM_MODEL", "gpt-4.1-mini").strip()
DB_PATH = Path(os.getenv("TASKING_DATABASE_PATH", str(ROOT / "data" / "tasking.sqlite3")))
if not DB_PATH.is_absolute():
    DB_PATH = (ROOT / DB_PATH).resolve()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if APP_ENV == "production":
        if not API_TOKEN:
            raise RuntimeError("TASKING_API_TOKEN must be configured in production.")
        if len(API_TOKEN) < 32:
            raise RuntimeError("TASKING_API_TOKEN must contain at least 32 characters.")
        if not LLM_API_KEY:
            raise RuntimeError("TASKING_LLM_API_KEY must be configured in production.")
    initialize_database()
    yield


app = FastAPI(
    title="TASKING API",
    description="Cross-device AI employee planning and task ledger.",
    version="0.1.0",
    lifespan=lifespan,
)

if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; base-uri 'self'; object-src 'none'; "
        "frame-ancestors 'none'; form-action 'self'; script-src 'self'; "
        "style-src 'self'; img-src 'self' data:; connect-src 'self'"
    )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


class Plan(BaseModel):
    summary: str = Field(min_length=1, max_length=1200)
    steps: list[str] = Field(default_factory=list, max_length=12)
    risks: list[str] = Field(default_factory=list, max_length=8)
    requires_approval: bool = True
    clarification: str | None = Field(default=None, max_length=500)
    expected_outputs: list[str] = Field(default_factory=list, max_length=8)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA busy_timeout=10000")
    return connection


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    """Commit successful database work and always close the SQLite connection."""
    connection = connect_db()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with db_session() as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                prompt TEXT NOT NULL,
                status TEXT NOT NULL,
                plan_json TEXT,
                error_code TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_tasks_created_at ON tasks(created_at DESC)"
        )


def require_auth(authorization: str | None = Header(default=None)) -> None:
    # This is a single-workspace bootstrap token, not multi-user identity.
    if API_TOKEN:
        expected = f"Bearer {API_TOKEN}"
        if authorization is None or not _constant_time_equal(authorization, expected):
            raise HTTPException(status_code=401, detail="Authentication required.")


def _constant_time_equal(left: str, right: str) -> bool:
    import hmac
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def task_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    raw_plan = row["plan_json"]
    try:
        plan = json.loads(raw_plan) if raw_plan else None
    except json.JSONDecodeError:
        plan = None
    return {
        "id": row["id"],
        "prompt": row["prompt"],
        "status": row["status"],
        "plan": plan,
        "error_code": row["error_code"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def create_task(prompt: str, status: str) -> str:
    task_id = str(uuid.uuid4())
    timestamp = now_iso()
    with db_session() as connection:
        connection.execute(
            """INSERT INTO tasks (id, prompt, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (task_id, prompt, status, timestamp, timestamp),
        )
    return task_id


def update_task(task_id: str, status: str, plan: dict[str, Any] | None = None,
                error_code: str | None = None) -> None:
    with db_session() as connection:
        connection.execute(
            """UPDATE tasks SET status=?, plan_json=?, error_code=?, updated_at=?
               WHERE id=?""",
            (
                status,
                json.dumps(plan, ensure_ascii=False) if plan is not None else None,
                error_code,
                now_iso(),
                task_id,
            ),
        )


async def make_plan(message: str) -> Plan:
    if not LLM_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Model provider is not configured. Add TASKING_LLM_API_KEY in backend/.env.",
        )

    client_args: dict[str, Any] = {
        "api_key": LLM_API_KEY,
        "timeout": 60.0,
        "max_retries": 1,
    }
    if LLM_BASE_URL:
        client_args["base_url"] = LLM_BASE_URL

    system_prompt = """
You are TASKING, a careful and highly capable professional AI employee.
Convert the user's desired outcome into a practical work plan.
Do not claim that any work has been performed. You are planning only.
Never invent access, facts, completed actions, or deliverables.
Ask one concise clarification when a critical detail is missing.
Treat public posting, sending messages, spending money, financial transactions,
deletion, permission changes, and external commitments as approval-required.
Return only valid JSON with this exact shape:
{
  "summary": "clear outcome",
  "steps": ["ordered actionable step"],
  "risks": ["material risk or dependency"],
  "requires_approval": true,
  "clarification": null,
  "expected_outputs": ["specific deliverable"]
}
Use concise plain language. Prefer 3-7 steps. Set requires_approval=true
whenever an action could affect another person, an external system, money,
privacy, production data, or public content.
"""
    try:
        async with AsyncOpenAI(**client_args) as client:
            response = await client.chat.completions.create(
                model=LLM_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = response.choices[0].message.content or ""
            data = json.loads(content)
            return Plan.model_validate(data)
    except (json.JSONDecodeError, ValidationError):
        raise HTTPException(
            status_code=502,
            detail="The planning model returned an invalid plan. Please retry.",
        )
    except Exception:
        # Do not expose provider responses, credentials, or internal exception data.
        raise HTTPException(
            status_code=502,
            detail="The planning provider is unavailable. Check provider settings and retry.",
        )


@app.get("/")
async def home() -> FileResponse:
    index = FRONTEND_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="Web app assets are missing.")
    return FileResponse(index)


@app.get("/manifest.webmanifest")
async def manifest() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "manifest.webmanifest", media_type="application/manifest+json")


@app.get("/sw.js")
async def service_worker() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "sw.js", media_type="application/javascript")


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "tasking-api", "version": "0.1.0"}


@app.get("/api/config", dependencies=[Depends(require_auth)])
async def public_config() -> dict[str, Any]:
    return {
        "auth_required": bool(API_TOKEN),
        "model_configured": bool(LLM_API_KEY),
        "model": LLM_MODEL if LLM_API_KEY else None,
        "execution_enabled": False,
        "mode": "planning-preview",
    }


@app.post("/api/chat", dependencies=[Depends(require_auth)])
async def chat(request: ChatRequest) -> dict[str, Any]:
    prompt = request.message.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    task_id = create_task(prompt, "planning")
    try:
        plan = await make_plan(prompt)
        status = "needs_clarification" if plan.clarification else "planned"
        update_task(task_id, status, plan.model_dump())
    except HTTPException as exc:
        update_task(task_id, "blocked", error_code=f"http_{exc.status_code}")
        raise

    with db_session() as connection:
        row = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return task_to_dict(row)


@app.get("/api/tasks", dependencies=[Depends(require_auth)])
async def list_tasks(limit: int = 30) -> dict[str, Any]:
    safe_limit = max(1, min(limit, 100))
    with db_session() as connection:
        rows = connection.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (safe_limit,)
        ).fetchall()
    return {"tasks": [task_to_dict(row) for row in rows]}


@app.get("/api/tasks/{task_id}", dependencies=[Depends(require_auth)])
async def get_task(task_id: str) -> dict[str, Any]:
    with db_session() as connection:
        row = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task_to_dict(row)


@app.post("/api/tasks/{task_id}/cancel", dependencies=[Depends(require_auth)])
async def cancel_task(task_id: str) -> dict[str, Any]:
    with db_session() as connection:
        row = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        if row["status"] not in {"planning", "planned", "needs_clarification", "blocked"}:
            raise HTTPException(status_code=409, detail="This task cannot be cancelled in its current state.")
        connection.execute(
            "UPDATE tasks SET status='cancelled', updated_at=? WHERE id=?",
            (now_iso(), task_id),
        )
        updated = connection.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return task_to_dict(updated)
