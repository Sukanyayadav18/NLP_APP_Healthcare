"""Central configuration for the Multimodal RAG system (Group 133, Healthcare).

Chunking / indexing parameters live here as the single source of truth.
They are justified in the Task-A report; in brief:
- Text: 512 chars, 64-char overlap, sentence-aware packing. Clinical
  sentences carry a complete fact each, so we never split mid-sentence and
  the small overlap preserves context across chunk boundaries without
  duplicating the corpus.
- Tables: one chunk per table (or per 8-row group with the header repeated
  when a table is very large) rendered as Markdown. Splitting a table away
  from its header would destroy column meaning.
- Images: exactly one chunk per image. The searchable text is a caption
  (VLM-generated when an API is configured, otherwise CLIP zero-shot
  labels + OCR + filename) while the vector itself is the CLIP image
  embedding, linked back to the raw image through metadata.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

try:  # ChromaDB needs sqlite >= 3.35; some hosts ship an older system sqlite
    import pysqlite3  # type: ignore

    sys.modules["sqlite3"] = sys.modules.pop("pysqlite3")
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent

try:  # load LLM_* settings from .env (documented in README / .env.example)
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:  # python-dotenv optional; real env vars still work
    pass
DATASET_DIR = BASE_DIR / "dataset"
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
EXTRACTED_DIR = DATA_DIR / "extracted_images"
THUMB_DIR = DATA_DIR / "thumbnails"
CHROMA_DIR = DATA_DIR / "chroma"

for _p in (UPLOAD_DIR, EXTRACTED_DIR, THUMB_DIR, CHROMA_DIR):
    _p.mkdir(parents=True, exist_ok=True)

# --- Chunking -------------------------------------------------------------
TEXT_CHUNK_CHARS = 512
TEXT_CHUNK_OVERLAP = 64
TABLE_MAX_CHARS = 2000
TABLE_ROWS_PER_CHUNK = 8

# Embedded PDF images smaller than this are icons/tiles and are skipped.
MIN_IMAGE_WIDTH = 120
MIN_IMAGE_HEIGHT = 120
MAX_EMBEDDED_IMAGES_PER_DOC = 80
THUMB_WIDTH = 480

# --- Embeddings -----------------------------------------------------------
TEXT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"   # 384-dim, fast CPU
IMAGE_MODEL = "clip-ViT-B-32"                            # 512-dim joint space
TEXT_COLLECTION = "healthcare_text_chunks"               # text + table chunks
IMAGE_COLLECTION = "healthcare_image_chunks"             # image chunks (CLIP)

# --- LLM / VLM (optional, OpenAI-compatible) ------------------------------
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
VLM_MODEL = os.getenv("VLM_MODEL", "") or LLM_MODEL

# --- Server ---------------------------------------------------------------
BACKEND_HOST = "127.0.0.1"
BACKEND_PORT = 8000
