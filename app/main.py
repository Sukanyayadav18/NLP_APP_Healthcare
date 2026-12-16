"""FastAPI backend: ingestion, indexing, retrieval, QA, media serving.

Run:  uvicorn app.main:app --host 127.0.0.1 --port 8000
Docs: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config
from . import service

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("api")

app = FastAPI(title="Multimodal RAG - Healthcare (Group 133)",
              description="Text + table + image RAG over healthcare documents.",
              version="1.0.0")


class QueryRequest(BaseModel):
    question: str
    modality: Literal["all", "text_only", "images_only"] = "all"
    top_k: int = 6


@app.get("/health")
def health() -> dict:
    return service.health()


@app.get("/stats")
def stats() -> dict:
    return service.store.stats()


@app.post("/ingest-default")
def ingest_default(reset: bool = Query(default=True)) -> dict:
    """Index the curated healthcare dataset in dataset/ (idempotent)."""
    return service.ingest_default(reset)


@app.post("/ingest")
def ingest_uploads(files: list[UploadFile] = File(...)) -> dict:
    """Bulk-upload .pdf/.txt/.png/.jpg files and index them immediately."""
    try:
        return service.ingest_uploads([(f.filename or "", f.file.read()) for f in files])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/query")
def query(req: QueryRequest) -> dict:
    try:
        return service.run_query(req.question, req.modality, req.top_k)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/media/{media_path:path}")
def media(media_path: str) -> FileResponse:
    """Serve extracted images/thumbnails/uploads stored under the project."""
    target = (config.BASE_DIR / media_path).resolve()
    allowed_roots = (config.DATA_DIR.resolve(), config.DATASET_DIR.resolve())
    if not any(root in target.parents for root in allowed_roots) \
            or not target.is_file():
        raise HTTPException(status_code=404, detail="media not found")
    return FileResponse(target)
