from decimal import Decimal
from datetime import date, datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import OperationalError
from src.agents.router import AgentRouter

app = FastAPI(title="AFIP - Agentic Financial Intelligence Platform", version="0.1.0")
router = AgentRouter()


def _json_serializable(obj):
    """Convert Decimal/date/datetime/numpy scalars to JSON-serializable types."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    if hasattr(obj, "item") and callable(getattr(obj, "item")):  # numpy scalars
        return obj.item()
    if isinstance(obj, dict):
        return {k: _json_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_serializable(v) for v in obj]
    return obj


class AskRequest(BaseModel):
    question: str = Field(..., examples=["Why did Q4 cost increase compare to Q3?"])
    start_date: str = Field(default="2024-01-01")
    end_date: str = Field(default="2025-12-31")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest):
    try:
        result = router.answer(req.question, req.start_date, req.end_date)
        return _json_serializable(result)
    except OperationalError as e:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable. Start Postgres with: docker-compose -f docker/docker-compose.yml up -d"
        ) from e