# Multimodal RAG for Healthcare — Group 133 (Assignment 1, GS-6)

A Multimodal Retrieval-Augmented Generation system over healthcare
documents: PDF text, tables extracted as Markdown, embedded chart/diagram
images, plain-text notes, and standalone anatomical images are indexed in
ChromaDB and retrieved together so answers cite **both** textual and visual
evidence.

**Live demo:** https://nlp-apphealthcare.streamlit.app/ (Streamlit Community
Cloud, single-process lite mode: `EMBEDDED_MODE=1`, `LITE_EMBEDDINGS=1`, no
CLIP/MiniLM, so ranking is weaker than the full local stack). Click
"Index default healthcare dataset" after it wakes.

> **Submission packaging note:** the Moodle upload limit is 10 MB, so the
> three long WHO PDFs are shipped in separate archives
> (`Group133_Dataset_LongPDFs_part1.zip`, `..._part2.zip`). Unzip them into
> the project root so the files land in `dataset/01_long_pdfs/` (the zips keep
> that path). The app indexes whatever is present in `dataset/`; with the long
> PDFs absent you get fewer chunks than the 2,440 quoted in the report.

## Architecture

```
frontend/streamlit_app.py        Streamlit UI (upload, modality filter,
                                 two-column answer/evidence, exports)
        │  HTTP (JSON / multipart)
app/main.py                      FastAPI backend
app/ingestion.py                 PyMuPDF (text+images) · pdfplumber (tables)
                                 TXT/image ingest · thumbnails on disk
app/chunking.py                  sentence-aware text chunks · whole-table
                                 Markdown chunks · one chunk per image
app/captioning.py                VLM caption → CLIP zero-shot → OCR heuristic
app/embeddings.py                MiniLM (text) · CLIP ViT-B/32 (images)
                                 TF-IDF fallback if models cannot load
app/vectorstore.py               ChromaDB: text collection + image collection,
                                 per-modality retrieval quotas
app/generation.py                LLM/VLM answer with citations, else offline
                                 extractive synthesis; modality attribution
dataset/                         curated healthcare dataset (see
                                 dataset/DATASET_MANIFEST.md)
data/                            uploads, extracted images, thumbnails,
                                 ChromaDB index (created at runtime)
```

## Setup

Requires Python 3.10+ (developed on 3.13, Windows; macOS/Linux: use `python3 -m venv .venv && source .venv/bin/activate`, and `python scripts/ingest_dataset.py`).

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

First ingestion/query downloads the embedding models
(`all-MiniLM-L6-v2`, `clip-ViT-B-32`, ~0.5 GB total) — this needs internet
once. If the models cannot be loaded the app automatically falls back to
TF-IDF embeddings and still runs (the UI shows the active embedding mode).

### Optional LLM/VLM answers

Copy `.env.example` to `.env` (or set the variables) with any
OpenAI-compatible API key/base URL/model. Without a key the app uses its
offline extractive synthesiser and says so in every answer.

## Run

Terminal 1 — backend:

```powershell
.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

API docs: <http://127.0.0.1:8000/docs>

Terminal 2 — frontend:

```powershell
.venv\Scripts\Activate.ps1
streamlit run frontend/streamlit_app.py
```

Open <http://localhost:8501>, click **Index default healthcare dataset**
in the sidebar (≈14 files; a few minutes on first run including model
downloads), then ask a question.

### CLI alternative (index without servers)

```powershell
.venv\Scripts\python scripts/ingest_dataset.py
```

## Using the app

- **Ask questions** — example healthcare queries are pre-filled. Use the
  modality filter: *All Modalities*, *Text Only*, or *Images/Charts Only*.
  Results show the synthesised answer (left) with per-answer modality
  attribution, and the retrieved evidence (right): text/table excerpts and
  image thumbnails with similarity scores and source/page citations.
- **Upload & index** — bulk-upload `.pdf/.txt/.png/.jpg` files; they are
  parsed and indexed immediately.
- **Export** — download the Q&A session as JSON or CSV, including the
  percentage of each answer attributable to text vs visual sources.

## API summary

| Endpoint | Purpose |
|---|---|
| `GET /health` | Status, embedding mode, LLM config, index counts |
| `GET /stats` | Chunk counts by modality |
| `POST /ingest-default?reset=true` | Index `dataset/` |
| `POST /ingest` (multipart `files`) | Upload + index user files |
| `POST /query` `{question, modality, top_k}` | Retrieve + answer |
| `GET /media/<path>` | Thumbnails / extracted / uploaded images |

## Design choices (details in the Task-A report)

- Text: 512 chars / 64-char overlap, sentence-aware (clinical facts stay
  whole). Tables: Markdown with header repeated per 8-row group. Images:
  one chunk per image, CLIP embedding + caption text, raw file linked in
  metadata.
- Why CLIP for images: text queries can then match diagrams/charts
  directly, with no OCR dependency; captions remain as human-readable
  evidence for the answer.
