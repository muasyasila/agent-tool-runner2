from datetime import datetime
from typing import Any, Dict, List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from agent import run_agent
from database import get_db, get_recent_runs, get_run_by_id, init_db, save_run

app = FastAPI(title="Agent Tool Runner", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    prompt: str


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "healthy", "message": "Agent Tool Runner API is running"}


@app.get("/")
def root():
    return {"message": "Agent Tool Runner API is running", "docs": "/docs"}


@app.get("/api/tools")
def get_tools():
    return {
        "tools": [
            {"name": "calculator", "description": "Safely evaluate math expressions", "example": "What is 15 percent of 200?"},
            {"name": "get_time", "description": "Get the current date and time", "example": "What time is it?"},
            {"name": "echo", "description": "Repeat a message", "example": "Say hello"},
        ]
    }


@app.post("/api/run")
async def run(request: RunRequest, db: Session = Depends(get_db)):
    result = await run_agent(request.prompt)
    saved = save_run(db, request.prompt, result["final_response"], result["tool_used"], result["success"], result["trace"])
    return {**result, "id": saved.id, "timestamp": datetime.now().isoformat()}


@app.get("/api/history")
def history(limit: int = 20, db: Session = Depends(get_db)):
    return [
        {
            "id": run.id,
            "prompt": run.prompt,
            "final_response": run.final_response,
            "tool_used": run.tool_used,
            "created_at": run.created_at.isoformat(),
        }
        for run in get_recent_runs(db, limit)
    ]


@app.get("/api/runs/{run_id}")
def run_detail(run_id: int, db: Session = Depends(get_db)):
    run = get_run_by_id(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "id": run.id,
        "prompt": run.prompt,
        "final_response": run.final_response,
        "tool_used": run.tool_used,
        "success": bool(run.success),
        "trace": run.trace,
        "created_at": run.created_at.isoformat(),
    }

