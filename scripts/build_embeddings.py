"""Embed every corpus sentence with the frozen Sentence-Transformer (cached, resumable).

Usage: python scripts/build_embeddings.py [--tag pilot]
"""
import argparse
import time

import pandas as pd

from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.utilities.config import path

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="pilot")
a = ap.parse_args()
s = pd.read_parquet(path("interim") / f"corpus_{a.tag}" / "sentences.parquet", columns=["sentence_id", "filing_id", "text"])
t = time.time()
n = EmbeddingStore().build(s)
print(f"embedded {n} filings, {len(s)} sentences total in corpus, {time.time()-t:.0f}s")
