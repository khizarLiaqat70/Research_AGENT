import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from src.db.database import get_session
from src.db.models import ResearchReport, ResearchSession, ResearchSource
from src.pipeline.graph import run_research
from src.reporting.pdf_export import markdown_to_pdf
from src.utils.logger import get_logger

router = APIRouter(prefix="/research", tags=["research"])
log = get_logger("api.research")

PDF_OUTPUT_DIR = Path("data/processed")
PDF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/run")
def run(payload: dict):
    """
    Body: {"query": "EV charging network market in Southeast Asia"}
    Runs the full multi-agent pipeline synchronously and returns the report.
    For long-running production use, swap this to a background task/queue.
    """
    query = (payload or {}).get("query", "").strip()
    if not query:
        raise HTTPException(400, "Field 'query' is required")

    session_id = str(uuid.uuid4())
    with get_session() as db:
        db.add(ResearchSession(id=session_id, query=query, status="running"))

    try:
        state = run_research(query)
    except Exception as e:
        log.error(f"Research run failed: {e}")
        with get_session() as db:
            sess = db.get(ResearchSession, session_id)
            sess.status = "failed"
            sess.error = str(e)
        raise HTTPException(500, f"Research run failed: {e}")

    report = {
        "query": query,
        "report_markdown": state.get("report_markdown", ""),
        "confidence_score": state.get("confidence_score", 0),
        "sources": state.get("sources", []),
        "claims": [c.model_dump() for c in state.get("claims", [])],
        "critique_notes": state.get("critique_notes", []),
        "missing_viewpoints": state.get("missing_viewpoints", []),
    }

    with get_session() as db:
        sess = db.get(ResearchSession, session_id)
        sess.status = "complete"
        sess.confidence_score = report["confidence_score"]
        sess.loop_count = state.get("loop_count", 0)
        sess.completed_at = datetime.utcnow()
        db.add(ResearchReport(session_id=session_id, report_json=report))
        for url in report["sources"]:
            db.add(ResearchSource(session_id=session_id, url=url, title=""))

    return {"session_id": session_id, **report}


@router.get("/sessions/{session_id}")
def get_session_report(session_id: str):
    with get_session() as db:
        sess = db.get(ResearchSession, session_id)
        if not sess:
            raise HTTPException(404, "Session not found")
        report = db.query(ResearchReport).filter_by(session_id=session_id).first()
        return {
            "session_id": session_id,
            "status": sess.status,
            "confidence_score": sess.confidence_score,
            "report": report.report_json if report else None,
        }


@router.get("/sessions/{session_id}/pdf")
def download_report_pdf(session_id: str):
    """Generate (or reuse) a PDF version of a completed session's report."""
    with get_session() as db:
        sess = db.get(ResearchSession, session_id)
        if not sess:
            raise HTTPException(404, "Session not found")
        report = db.query(ResearchReport).filter_by(session_id=session_id).first()
        if not report:
            raise HTTPException(404, "Report not ready yet")
        markdown = report.report_json.get("report_markdown", "")
        query = report.report_json.get("query", sess.query)

    pdf_path = PDF_OUTPUT_DIR / f"{session_id}.pdf"
    if not pdf_path.exists():
        markdown_to_pdf(markdown, str(pdf_path), generated_for=f"Query: {query}")

    filename = f"BI-Report-{session_id[:8]}.pdf"
    return FileResponse(pdf_path, media_type="application/pdf", filename=filename)


@router.get("/sessions")
def list_sessions():
    with get_session() as db:
        sessions = db.query(ResearchSession).order_by(ResearchSession.created_at.desc()).limit(50).all()
        return [
            {"session_id": s.id, "query": s.query, "status": s.status,
             "confidence_score": s.confidence_score, "created_at": s.created_at.isoformat()}
            for s in sessions
        ]
