"""Sentence embeddings with a frozen, pretrained Sentence-Transformer (inference only).

Model: ``sentence-transformers/all-MiniLM-L6-v2`` (Reimers & Gurevych's Sentence-BERT framework;
MiniLM backbone). It is used as a frozen feature extractor: no fine-tuning happens here.
Embeddings are L2-normalised so cosine similarity = dot product, and cached per filing as
float16 ``.npy`` files with an aligned list of sentence ids (resumable, reusable feature store).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from silence_ai.utilities.config import load_config, path
from silence_ai.utilities.device import select_device

_MODEL_CACHE: dict = {}


def _text_hash(texts: list[str]) -> str:
    import hashlib

    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


def model_slug(name: str) -> str:
    return name.replace("/", "__")


def load_model(name: str | None = None, device: str | None = None):
    from sentence_transformers import SentenceTransformer

    cfg = load_config()
    name = name or cfg["detection"]["embedding_model"]
    dev = device or select_device(cfg["device"])
    rev = cfg["detection"].get("embedding_revision")
    key = (name, dev, rev)
    if key not in _MODEL_CACHE:
        _MODEL_CACHE[key] = SentenceTransformer(name, device=dev, revision=rev)
    return _MODEL_CACHE[key]


def embed_texts(texts: list[str], model=None, batch_size: int | None = None) -> np.ndarray:
    model = model or load_model()
    bs = batch_size or load_config()["detection"]["batch_size"]
    if not texts:
        return np.zeros((0, model.get_sentence_embedding_dimension()), dtype=np.float32)
    emb = model.encode(texts, batch_size=bs, convert_to_numpy=True, normalize_embeddings=True,
                       show_progress_bar=False)
    return emb.astype(np.float32)


class EmbeddingStore:
    """Per-filing cache of sentence embeddings."""

    def __init__(self, model_name: str | None = None, root: Path | None = None):
        self.model_name = model_name or load_config()["detection"]["embedding_model"]
        self.root = (root or path("interim") / "embeddings") / model_slug(self.model_name)
        self.root.mkdir(parents=True, exist_ok=True)

    def _paths(self, filing_id: str) -> tuple[Path, Path]:
        safe = filing_id.replace("/", "_")
        return self.root / f"{safe}.npy", self.root / f"{safe}.ids.json"

    def has(self, filing_id: str) -> bool:
        a, b = self._paths(filing_id)
        return a.exists() and b.exists()

    def get(self, filing_id: str) -> tuple[list[str], np.ndarray]:
        a, b = self._paths(filing_id)
        meta = json.loads(b.read_text())
        rev = load_config()["detection"].get("embedding_revision")
        if not isinstance(meta, dict) or meta.get("revision") != rev or meta.get("model") != self.model_name:
            raise RuntimeError(f"Embedding cache for {filing_id} was not built with {self.model_name}@{rev}; "
                               "run scripts/build_embeddings.py")
        return meta["ids"], np.load(a).astype(np.float32)

    def verify(self, filing_id: str, texts: list[str]) -> bool:
        """True if the cache was built from exactly these sentence texts with the pinned model revision."""
        meta = json.loads(self._paths(filing_id)[1].read_text())
        if not isinstance(meta, dict):
            return False
        return meta.get("text_sha256") == _text_hash(texts) and meta.get("revision") == load_config()["detection"].get("embedding_revision")

    def build(self, sentences: pd.DataFrame, model=None, force: bool = False) -> int:
        """Embed all sentences, grouped by filing; skips filings already cached."""
        n = 0
        for fid, g in sentences.groupby("filing_id", sort=True):
            if self.has(fid) and not force and self.verify(fid, g["text"].tolist()):
                continue
            model = model or load_model(self.model_name)
            emb = embed_texts(g["text"].tolist(), model)
            a, b = self._paths(fid)
            np.save(a, emb.astype(np.float16))
            b.write_text(json.dumps({"ids": g["sentence_id"].tolist(), "text_sha256": _text_hash(g["text"].tolist()),
                                     "model": self.model_name, "revision": load_config()["detection"].get("embedding_revision")}))
            n += 1
            print(f"embedded {fid}: {len(g)} sentences")
        return n
