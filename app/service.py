"""Backend logic shared by the FastAPI app and the single-process
(Streamlit Community Cloud) deployment.

`app/main.py` exposes these functions over HTTP; `frontend/streamlit_app.py`
calls them directly when EMBEDDED_MODE=1, so no separate API server is needed.
"""
from __future__ import annotations

import logging
from pathlib import Path

from . import config
from .embeddings import Embedder
from .generation import generate_answer
from .ingestion import IMAGE_EXTS
from .vectorstore import VectorStore

log = logging.getLogger("service")
ALLOWED_EXTS = {".pdf", ".txt"} | IMAGE_EXTS

embedder = Embedder()
store = VectorStore(embedder)


def health() -> dict:
    return {
        "status": "ok",
        "embedding_mode": embedder.mode,
        "llm_configured": bool(config.LLM_API_KEY),
        "llm_model": config.LLM_MODEL if config.LLM_API_KEY else None,
        "index": store.stats(),
    }


def dataset_files() -> list[Path]:
    return [p for p in sorted(config.DATASET_DIR.rglob("*"))
            if p.is_file() and p.suffix.lower() in ALLOWED_EXTS]


def ingest_default(reset: bool = True) -> dict:
    if reset:
        store.reset()
    files = dataset_files()
    log.info("Indexing default dataset: %d files (reset=%s)", len(files), reset)
    result = store.ingest_files(files)
    result["files_indexed"] = len(files)
    result["stats"] = store.stats()
    return result


def ingest_uploads(uploads: list[tuple[str, bytes]]) -> dict:
    """uploads = [(filename, raw bytes)]. Raises ValueError on bad types."""
    saved: list[Path] = []
    for filename, data in uploads:
        if Path(filename or "").suffix.lower() not in ALLOWED_EXTS:
            raise ValueError(f"Unsupported file type: {filename}")
        dest = config.UPLOAD_DIR / Path(filename).name
        dest.write_bytes(data)
        saved.append(dest)
    result = store.ingest_files(saved)
    result["files_indexed"] = len(saved)
    result["stats"] = store.stats()
    return result


def run_query(question: str, modality: str = "all", top_k: int = 6) -> dict:
    question = question.strip()
    if not question:
        raise ValueError("question must not be empty")
    top_k = max(1, min(top_k, 15))
    chunks = store.retrieve(question, modality, top_k)
    answer, mode, attribution = generate_answer(question, chunks)
    return {
        "question": question,
        "modality_filter": modality,
        "answer": answer,
        "generation_mode": mode,
        "embedding_mode": embedder.mode,
        "attribution": attribution,
        "results": [
            {"rank": i + 1, "chunk_id": c.chunk_id, "modality": c.modality,
             "source_file": c.source_file, "page": c.page, "score": c.score,
             "text": c.text, "caption": c.caption,
             "image_path": c.image_path, "thumb_path": c.thumb_path}
            for i, c in enumerate(chunks)
        ],
    }
