"""FastAPI backend (architecture block 2) - Milestone 2 endpoints."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from .ingestion import IngestionError, ingest
from .pipeline import analyze

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SAMPLE = DATA_DIR / "sample_feedback.csv"

app = FastAPI(title="AI Product Manager Copilot", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])

STATE: dict = {"insights": None, "source": None}  # in-memory for M2; PostgreSQL arrives in M3


def _run(filename: str, content: bytes) -> dict:
    try:
        df = ingest(filename, content)
    except IngestionError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:  # unreadable / corrupt file
        raise HTTPException(status_code=400, detail=f"Could not read file: {e}")
    try:
        STATE["insights"], STATE["source"] = analyze(df), filename
    except Exception as e:  # show the real reason in the dashboard instead of "Request failed (500)"
        raise HTTPException(status_code=500, detail=f"Analysis failed: {type(e).__name__}: {e}")
    return STATE["insights"]


@app.get("/api/health")
def health():
    return {"status": "ok", "has_data": STATE["insights"] is not None, "source": STATE["source"]}


@app.post("/api/demo")
def load_demo():
    """Load the bundled labelled sample dataset."""
    return _run(SAMPLE.name, SAMPLE.read_bytes())


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    return _run(file.filename or "upload.csv", await file.read())


def _need_data() -> dict:
    if STATE["insights"] is None:
        raise HTTPException(status_code=404, detail="No feedback analysed yet. Upload a file or load demo data.")
    return STATE["insights"]


@app.get("/api/insights")
def insights():
    return _need_data()


@app.get("/api/validation")
def validation():
    v = _need_data()["validation"]
    if v is None:
        raise HTTPException(status_code=404, detail="Uploaded data has no label_type column, so accuracy cannot be measured.")
    return v
