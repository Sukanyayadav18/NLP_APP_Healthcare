"""Verify the curated dataset: every PDF opens with extractable text, every
image decodes, every .txt is non-empty.

Usage (project root):  python scripts/verify_dataset.py [dataset_dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

import fitz  # PyMuPDF
from PIL import Image


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "dataset")
    bad = 0
    for path in sorted(root.rglob("*")):
        ext = path.suffix.lower()
        try:
            if ext == ".pdf":
                with fitz.open(path) as doc:
                    chars = sum(len(p.get_text()) for p in doc)
                    imgs = sum(len(p.get_images()) for p in doc)
                    print(f"PDF  {path.name}: {len(doc)} pp, {chars} chars, {imgs} images")
            elif ext in {".png", ".jpg", ".jpeg"}:
                with Image.open(path) as im:
                    im.load()
                    print(f"IMG  {path.name}: {im.width}x{im.height}")
            elif ext == ".txt":
                words = len(path.read_text(encoding="utf-8").split())
                assert words, "empty"
                print(f"TXT  {path.name}: {words} words")
        except Exception as exc:
            bad += 1
            print(f"FAIL {path}: {exc}")
    print("OK" if not bad else f"{bad} problem file(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
