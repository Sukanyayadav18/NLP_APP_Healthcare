"""Embedding providers.

Primary mode (`transformers`):
- Text chunks  -> sentence-transformers/all-MiniLM-L6-v2 (384-dim). Small,
  fast on CPU, strong semantic quality for clinical prose.
- Image chunks -> CLIP ViT-B/32 image encoder (512-dim). Queries against
  images use the matching CLIP *text* encoder, giving true cross-modal
  (text query -> image) retrieval without any OCR dependency.

Fallback mode (`tfidf`), used automatically if the ONNX/PyTorch models
cannot be loaded (e.g. no network on first run): word n-gram TF-IDF over
chunk text / image captions. The app therefore always runs; only ranking
quality degrades, and the UI/exports state which mode is active.
"""
from __future__ import annotations

import logging
import os
import threading

from .config import IMAGE_MODEL, TEXT_MODEL

log = logging.getLogger("embeddings")


class Embedder:
    def __init__(self) -> None:
        self.mode = "unloaded"
        self._text_model = None
        self._clip_model = None
        self._tfidf = None
        self._prompt_cache: dict = {}
        self._lock = threading.Lock()

    # -- loading ------------------------------------------------------------
    def load(self) -> str:
        with self._lock:
            if self.mode != "unloaded":
                return self.mode
            try:
                if os.getenv("LITE_EMBEDDINGS") == "1":
                    # Memory-constrained hosts (Streamlit Community Cloud):
                    # skip torch/CLIP entirely and use the lexical fallback.
                    raise RuntimeError("LITE_EMBEDDINGS=1")
                from sentence_transformers import SentenceTransformer

                log.info("Loading text model %s ...", TEXT_MODEL)
                self._text_model = SentenceTransformer(TEXT_MODEL)
                log.info("Loading CLIP model %s ...", IMAGE_MODEL)
                self._clip_model = SentenceTransformer(IMAGE_MODEL)
                self.mode = "transformers"
            except Exception as exc:
                log.warning("Transformer models unavailable (%s); "
                            "falling back to TF-IDF embeddings.", exc)
                from sklearn.feature_extraction.text import HashingVectorizer

                # Stateless (no fit step), so vectors stay consistent across
                # uploads and server restarts; a fitted TF-IDF vocabulary was
                # lost on restart and made every query raise NotFittedError.
                self._tfidf = HashingVectorizer(
                    ngram_range=(1, 2), n_features=4096,
                    alternate_sign=False, norm="l2")
                self.mode = "tfidf"
            log.info("Embedding mode: %s", self.mode)
            return self.mode

    def ensure_loaded(self) -> str:
        return self.mode if self.mode != "unloaded" else self.load()

    # -- TF-IDF fallback ------------------------------------------------------
    def fit_tfidf(self, texts: list[str]) -> None:
        """No-op: the hashing fallback needs no fitting (kept for API compat)."""

    # -- encoding -------------------------------------------------------------
    def encode_texts(self, texts: list[str]) -> list[list[float]]:
        self.ensure_loaded()
        if not texts:
            return []
        if self.mode == "transformers":
            vecs = self._text_model.encode(
                texts, batch_size=64, show_progress_bar=False,
                normalize_embeddings=True)
            return vecs.tolist()
        return self._tfidf.transform(texts).toarray().tolist()

    def encode_images(self, image_paths: list[str],
                      captions: list[str]) -> list[list[float]]:
        """CLIP image embeddings; TF-IDF over captions in fallback mode."""
        self.ensure_loaded()
        if not image_paths:
            return []
        if self.mode == "transformers":
            from PIL import Image

            images = []
            for path in image_paths:
                with Image.open(path) as im:
                    images.append(im.convert("RGB").copy())
            vecs = self._clip_model.encode(
                images, batch_size=32, show_progress_bar=False,
                normalize_embeddings=True)
            return vecs.tolist()
        return self._tfidf.transform(captions).toarray().tolist()

    def encode_query_for_images(self, query: str) -> list[list[float]]:
        """Embed a text query with the CLIP text encoder (cross-modal)."""
        self.ensure_loaded()
        if self.mode == "transformers":
            vecs = self._clip_model.encode(
                [query], show_progress_bar=False, normalize_embeddings=True)
            return vecs.tolist()
        return self._tfidf.transform([query]).toarray().tolist()

    # -- CLIP zero-shot captions ----------------------------------------------
    def zero_shot_caption(self, image_path, prompts: list[str]) -> str:
        if self.mode != "transformers" or self._clip_model is None:
            return ""
        from PIL import Image

        with Image.open(image_path) as im:
            image = im.convert("RGB").copy()
        image_vec = self._clip_model.encode(
            [image], show_progress_bar=False, normalize_embeddings=True)[0]
        cache_key = tuple(prompts)
        if cache_key not in self._prompt_cache:
            self._prompt_cache[cache_key] = self._clip_model.encode(
                prompts, show_progress_bar=False, normalize_embeddings=True)
        prompt_vecs = self._prompt_cache[cache_key]
        scores = sorted(
            ((float(pv @ image_vec), prompt) for pv, prompt in zip(prompt_vecs, prompts)),
            reverse=True)
        top = "; ".join(f"{label} ({score:.2f})" for score, label in scores[:2])
        return f"Visual content (CLIP zero-shot match): {top}."
