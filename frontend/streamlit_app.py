"""Streamlit frontend for the Multimodal RAG system (Group 133, Healthcare).

Run (backend first):
    uvicorn app.main:app --port 8000
    streamlit run frontend/streamlit_app.py

Layout follows the assignment specification exactly:
- controls: multimodal bulk upload + modality filter
- two-column results: synthesised answer | retrieved evidence
  (text excerpts, tables, image thumbnails, similarity scores)
- exportable Q&A session with per-answer modality attribution
"""
from __future__ import annotations

import csv
import io
import json
import os

import requests
import streamlit as st

BACKEND = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

# EMBEDDED_MODE=1 runs the backend logic inside this Streamlit process (no
# FastAPI server) - used for Streamlit Community Cloud. LITE_EMBEDDINGS=1 is
# then recommended to avoid loading torch/CLIP on small hosts.
EMBEDDED = os.getenv("EMBEDDED_MODE") == "1"
if EMBEDDED:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from app import config as _config  # noqa: E402
    from app import service as _service  # noqa: E402

st.set_page_config(page_title="Multimodal RAG — Healthcare",
                   page_icon="🏥", layout="wide")

EXAMPLE_QUERIES = [
    "What are the five moments for medication safety?",
    "Which labelled structures carry oxygenated blood away from the heart?",
    "What are the warning signs of a heart attack or stroke?",
    "Which countries report the highest diabetes prevalence?",
    "How do the lungs sit relative to the diaphragm and pleural sac?",
    "What does the global tuberculosis report say about TB incidence?",
]

MODALITY_LABELS = {
    "All Modalities": "all",
    "Text Only": "text_only",
    "Images / Charts Only": "images_only",
}


def _embedded_call(path: str, kwargs: dict):
    if path == "/health":
        return _service.health()
    if path.startswith("/ingest-default"):
        return _service.ingest_default(reset="reset=false" not in path)
    if path == "/ingest":
        return _service.ingest_uploads(
            [(name, data) for _, (name, data, _t) in kwargs["files"]])
    if path == "/query":
        body = kwargs["json"]
        return _service.run_query(body["question"], body["modality"],
                                  body["top_k"])
    raise ValueError(f"unknown path {path}")


def api_get(path: str, timeout: int = 10):
    if EMBEDDED:
        return _embedded_call(path, {})
    try:
        resp = requests.get(f"{BACKEND}{path}", timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        st.error(f"Backend unreachable at {BACKEND} ({exc}). "
                 "Start it with: uvicorn app.main:app --port 8000")
        return None


def api_post(path: str, timeout: int = 600, **kwargs):
    if EMBEDDED:
        try:
            return _embedded_call(path, kwargs)
        except Exception as exc:
            st.error(f"Request to {path} failed: {exc}")
            return None
    try:
        resp = requests.post(f"{BACKEND}{path}", timeout=timeout, **kwargs)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        st.error(f"Request to {path} failed: {exc}")
        return None


def media_url(rel_path: str | None) -> str | None:
    if not rel_path:
        return None
    if EMBEDDED:
        return str(_config.BASE_DIR / rel_path)
    return f"{BACKEND}/media/{rel_path}"


# --------------------------------------------------------------------------
if "history" not in st.session_state:
    st.session_state.history = []

st.title("🏥 Multimodal RAG for Healthcare Documents")
st.caption("Group 133 · Assignment 1 (GS-6) · Text, tables, charts and "
           "anatomical images in one searchable index")

# Sidebar ---------------------------------------------------------------
with st.sidebar:
    st.header("System status")
    health = api_get("/health")
    if health:
        mode = health["embedding_mode"]
        if mode == "unloaded":  # models load lazily on first index/query
            mode = "MiniLM + CLIP (loads on first use)"
        st.success(f"Backend online · embeddings: `{mode}`")
        st.caption("Answer generation: " +
                   (f"LLM/VLM `{health['llm_model']}`" if health["llm_configured"]
                    else "offline extractive synthesiser (set LLM_API_KEY in .env for LLM/VLM)"))
        idx = health["index"]
        st.metric("Indexed chunks", idx["total_chunks"])
        st.write(f"Text: {idx['by_modality']['text']} · "
                 f"Tables: {idx['by_modality']['table']} · "
                 f"Images: {idx['by_modality']['image']}")
    st.divider()
    st.header("Index the dataset")
    if st.button("Index default healthcare dataset", use_container_width=True):
        with st.spinner("Extracting text/tables/images and embedding… "
                        "first run also downloads the embedding models."):
            result = api_post("/ingest-default?reset=true", timeout=1800)
        if result:
            # st.rerun() wipes anything drawn this run, so keep the message
            # in session state and render it on the next run.
            st.session_state.index_msg = (
                f"Indexed {result['files_indexed']} files · "
                f"{result['total_chunks']['total']} chunks "
                f"({result['total_chunks']['text']} text, "
                f"{result['total_chunks']['table']} tables, "
                f"{result['total_chunks']['image']} images)")
            st.rerun()
    if st.session_state.get("index_msg"):
        st.success(st.session_state.index_msg)

tab_ask, tab_upload = st.tabs(["🔎 Ask questions", "⬆️ Upload & index documents"])

# Ask tab ---------------------------------------------------------------
with tab_ask:
    example = st.selectbox("Try an example query", EXAMPLE_QUERIES)
    question = st.text_input("Your question", value=example)
    col_filter, col_k = st.columns([2, 1])
    modality_label = col_filter.radio(
        "Modality filter",
        list(MODALITY_LABELS.keys()), horizontal=True)
    top_k = col_k.slider("Evidence chunks (top-k)", 3, 10, 6)

    if st.button("Ask", type="primary"):
        with st.spinner("Retrieving text and visual evidence…"):
            payload = api_post("/query", json={
                "question": question,
                "modality": MODALITY_LABELS[modality_label],
                "top_k": top_k,
            }, timeout=300)
        if payload:
            st.session_state.history.append(payload)
            st.session_state.last_result = payload

    result = st.session_state.get("last_result")
    if result:
        st.divider()
        left, right = st.columns([1.15, 1.0], gap="large")
        with left:
            st.subheader("Multimodal Synthesised Answer")
            st.caption(f"Generation: `{result['generation_mode']}` · "
                       f"Embeddings: `{result['embedding_mode']}` · "
                       f"Filter: `{result['modality_filter']}`")
            st.markdown(result["answer"])
            attr = result["attribution"]
            st.markdown("**Modality attribution for this answer**")
            st.progress(attr["text_pct"] / 100.0,
                        text=f"Text / tables: {attr['text_pct']}%")
            st.progress(attr["image_pct"] / 100.0,
                        text=f"Images / charts: {attr['image_pct']}%")

        with right:
            st.subheader("Retrieved Evidence")
            if not result["results"]:
                st.info("No evidence retrieved. Index the dataset first, "
                        "then ask again.")
            for item in result["results"]:
                icon = {"text": "📄", "table": "📊", "image": "🖼️"}[item["modality"]]
                st.markdown(
                    f"**{icon} #{item['rank']} · {item['modality']} · "
                    f"score {item['score']:.2f}** — "
                    f"`{item['source_file']}`" +
                    (f", p.{item['page']}" if item["page"] else ""))
                if item["modality"] == "image":
                    url = media_url(item["thumb_path"] or item["image_path"])
                    if url:
                        st.image(url, caption=item["caption"][:240])
                    else:
                        st.caption(item["caption"][:300])
                else:
                    st.text(item["text"][:900])
                st.divider()

# Upload tab ------------------------------------------------------------
with tab_upload:
    st.write("Upload PDF, TXT or image files (.pdf, .txt, .png, .jpg). "
             "Files are parsed, embedded and indexed immediately; images "
             "keep a link back to the original file.")
    uploads = st.file_uploader(
        "Multimodal upload", type=["pdf", "txt", "png", "jpg", "jpeg"],
        accept_multiple_files=True)
    if uploads and st.button("Upload & index", type="primary"):
        files_payload = [
            ("files", (f.name, f.getvalue(),
                       f.type or "application/octet-stream"))
            for f in uploads
        ]
        with st.spinner("Ingesting uploaded files…"):
            result = api_post("/ingest", files=files_payload, timeout=1800)
        if result:
            st.session_state.upload_result = result
            st.rerun()
    last_upload = st.session_state.get("upload_result")
    if last_upload:
        st.success(f"Indexed {last_upload['files_indexed']} file(s): "
                   f"{last_upload['total_chunks']['total']} chunks "
                   f"({last_upload['total_chunks']['text']} text, "
                   f"{last_upload['total_chunks']['table']} tables, "
                   f"{last_upload['total_chunks']['image']} images)")
        st.json(last_upload["files"])

# Export ----------------------------------------------------------------
st.divider()
st.subheader("Export Q&A session")
history = st.session_state.history
if history:
    session_json = json.dumps(history, indent=2, ensure_ascii=False)
    st.download_button("Download session (.json with attribution)",
                       data=session_json,
                       file_name="multimodal_rag_session.json",
                       mime="application/json")

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["question", "generation_mode", "text_pct", "image_pct",
                     "n_text_chunks", "n_table_chunks", "n_image_chunks",
                     "sources"])
    for entry in history:
        writer.writerow([
            entry["question"], entry["generation_mode"],
            entry["attribution"]["text_pct"], entry["attribution"]["image_pct"],
            sum(r["modality"] == "text" for r in entry["results"]),
            sum(r["modality"] == "table" for r in entry["results"]),
            sum(r["modality"] == "image" for r in entry["results"]),
            "; ".join(sorted({r["source_file"] for r in entry["results"]})),
        ])
    st.download_button("Download summary (.csv with attribution)",
                       data=buf.getvalue(),
                       file_name="multimodal_rag_summary.csv",
                       mime="text/csv")
    st.caption(f"{len(history)} question(s) in this session.")
else:
    st.caption("Ask a question first — the session (with modality "
               "attribution) can then be exported as JSON or CSV.")
