"""Data ingestion & preprocessing (architecture block 3).

Pipeline: parse file -> validate -> clean -> preprocess -> metadata.
Every parser returns a DataFrame with at least: text. Optional: date, source, id, label_*.
"""
from __future__ import annotations
import io, re
from datetime import date
import pandas as pd

MAX_BYTES = 10 * 1024 * 1024
ALLOWED = {".csv", ".txt", ".xlsx", ".pdf"}
TEXT_COLS = ["text", "content", "feedback", "review", "review_text", "comment", "message", "description", "body"]
DATE_COLS = ["date", "at", "review_date", "created_at", "created", "time", "timestamp", "posted"]


class IngestionError(ValueError):
    pass


def parse_file(filename: str, content: bytes) -> pd.DataFrame:
    ext = "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED:
        raise IngestionError(f"Unsupported file type '{ext}'. Use CSV, XLSX, TXT or PDF.")
    if len(content) > MAX_BYTES:
        raise IngestionError("File is larger than 10 MB.")
    if ext == ".csv":
        df = pd.read_csv(io.BytesIO(content))
    elif ext == ".xlsx":
        df = pd.read_excel(io.BytesIO(content))
    elif ext == ".txt":
        lines = [l for l in content.decode("utf-8", "ignore").splitlines() if l.strip()]
        df = pd.DataFrame({"text": lines})
    else:  # pdf
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(content))
        raw = "\n".join(p.extract_text() or "" for p in reader.pages)
        df = pd.DataFrame({"text": [s for s in re.split(r"(?<=[.!?])\s+|\n+", raw) if len(s.strip()) > 15]})
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "text" not in df.columns:  # find a likely text column
        for c in TEXT_COLS:
            if c in df.columns:
                df = df.rename(columns={c: "text"})
                break
    if "date" not in df.columns:
        for c in DATE_COLS:
            if c in df.columns:
                df = df.rename(columns={c: "date"})
                break
    return df


def validate(df: pd.DataFrame) -> pd.DataFrame:
    if "text" not in df.columns:
        raise IngestionError("No text column found. Add a column named 'text' (or feedback/review/comment).")
    if df.empty:
        raise IngestionError("File has no rows.")
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df["text"].astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df["text"].str.len() >= 8]                       # drop noise / empty
    # drop exact repeated rows (same text, source and date); the same wording on different days is real signal
    keys = [c for c in ("text", "source", "date") if c in df.columns]
    df = df.drop_duplicates(subset=keys).reset_index(drop=True)
    return df


def enrich(df: pd.DataFrame, default_source: str) -> pd.DataFrame:
    """Metadata enrichment: id, source, date (falls back to today)."""
    df = df.copy()
    if "id" not in df.columns:
        df["id"] = range(1, len(df) + 1)
    if "source" not in df.columns:
        df["source"] = default_source
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df["date"] = df["date"].fillna(pd.Timestamp(date.today()))
    else:
        df["date"] = pd.Timestamp(date.today())
    return df


def ingest(filename: str, content: bytes) -> pd.DataFrame:
    df = enrich(clean(validate(parse_file(filename, content))), default_source=filename)
    if df.empty:
        raise IngestionError("No usable feedback rows after cleaning.")
    return df
