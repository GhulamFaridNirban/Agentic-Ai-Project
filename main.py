"""Simple rule-based Agentic AI Cloud Agent API.

Tools: calculator, save note, retrieve notes.
This version uses simple rules, not an LLM.
"""
import json
import math
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "agentic_ai"),
    "user": os.getenv("DB_USER", "agentic_app"),
    "password": os.getenv("DB_PASSWORD", ""),
    "connect_timeout": 5,
}


def get_connection():
    if not DB_CONFIG["password"]:
        raise RuntimeError("DB_PASSWORD is missing from .env")
    return psycopg.connect(**DB_CONFIG)


def record_history(action: str, request_data: dict, result_data: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO agent_history
               (action, request_data, result_data, status)
               VALUES (%s, %s::jsonb, %s::jsonb, %s)""",
            (action, json.dumps(request_data), json.dumps(result_data), "success"),
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    with get_connection() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS notes (
            id BIGSERIAL PRIMARY KEY,
            content TEXT NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS agent_history (
            id BIGSERIAL PRIMARY KEY,
            action VARCHAR(100) NOT NULL,
            request_data JSONB,
            result_data JSONB,
            status VARCHAR(30) NOT NULL DEFAULT 'success',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )""")
        conn.execute("""CREATE INDEX IF NOT EXISTS idx_agent_history_created_at
                         ON agent_history (created_at DESC)""")
    yield


app = FastAPI(
    title="Agentic AI Cloud Agent",
    description="Simple rule-based assistant with calculator and note tools.",
    version="1.0.0",
    lifespan=lifespan,
)


class NoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class CalculatorInput(BaseModel):
    operation: Literal["add", "subtract", "multiply", "divide"]
    a: float
    b: float


@app.get("/")
def home():
    page = BASE_DIR / "index.html"
    if not page.is_file():
        raise HTTPException(status_code=404, detail="Chat interface not found")
    return FileResponse(page, media_type="text/html")


@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
        return {"application": "healthy", "database": "connected"}
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Database connection failed")


@app.post("/tools/calculate")
def calculate(request: CalculatorInput):
    if not math.isfinite(request.a) or not math.isfinite(request.b):
        raise HTTPException(status_code=400, detail="Numbers must be finite")
    if request.operation == "add":
        result = request.a + request.b
    elif request.operation == "subtract":
        result = request.a - request.b
    elif request.operation == "multiply":
        result = request.a * request.b
    else:
        if request.b == 0:
            raise HTTPException(status_code=400, detail="Cannot divide by zero")
        result = request.a / request.b
    response = {"tool": "calculator", "operation": request.operation, "result": result}
    try:
        record_history("calculator", request.model_dump(), response)
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Could not record tool history")
    return response


@app.post("/notes")
def save_note(note: NoteInput):
    try:
        with get_connection() as conn:
            row = conn.execute(
                """INSERT INTO notes (content) VALUES (%s)
                   RETURNING id, content, created_at""",
                (note.content,),
            ).fetchone()
        response = {"id": row[0], "content": row[1], "created_at": row[2].isoformat()}
        record_history("save_note", note.model_dump(), response)
        return response
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Could not save note")


@app.get("/notes")
def list_notes(limit: int = Query(default=50, ge=1, le=100)):
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT id, content, created_at FROM notes
                   ORDER BY created_at DESC LIMIT %s""",
                (limit,),
            ).fetchall()
        notes = [
            {"id": row[0], "content": row[1], "created_at": row[2].isoformat()}
            for row in rows
        ]
        record_history("list_notes", {"limit": limit}, {"notes": notes})
        return notes
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Could not retrieve notes")


@app.get("/history")
def get_history(limit: int = Query(default=50, ge=1, le=100)):
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT id, action, request_data, result_data, status, created_at
                   FROM agent_history ORDER BY created_at DESC LIMIT %s""",
                (limit,),
            ).fetchall()
        return [
            {
                "id": row[0], "action": row[1], "request": row[2],
                "result": row[3], "status": row[4], "created_at": row[5].isoformat()
            }
            for row in rows
        ]
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Could not retrieve history")
