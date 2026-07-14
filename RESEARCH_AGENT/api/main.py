"""
FastAPI entrypoint.

Run with: uvicorn api.main:app --reload --port 8000
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from api.routers import research
from src.db.database import init_db
from src.utils.logger import get_logger

log = get_logger("api.main")

app = FastAPI(
    title="Business Intelligence Research Agent",
    description="Multi-agent research pipeline: Planner -> Researcher -> FactChecker -> Critic -> Writer",
    version="1.0.0",
)

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


@app.on_event("startup")
def on_startup():
    init_db()
    log.info("Database initialized, API ready")


@app.get("/health")
def health():
    return {"status": "ok"}


app.include_router(research.router)

# Serve the single-page UI. Mounted after the API routes so /research/*
# and /health always take priority over static file matching.
app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def serve_ui():
    return FileResponse(str(WEB_DIR / "index.html"))
