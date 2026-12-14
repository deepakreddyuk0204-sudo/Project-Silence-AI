"""Lexical similarity baselines: token-set Jaccard, TF-IDF cosine, BM25, keyword presence.

All functions work on sparse matrices so that comparing ~1,000 source sentences against
~5,000 target sentences is a few sparse matrix products rather than millions of Python loops.

Fitted state (IDF for TF-IDF, keyword IDF) is fitted on the training period only and saved,
in line with the protocol's leakage rules. BM25 uses the statistics of the collection being
searched (the later filing), which is available at that filing's date.
"""

from __future__ import annotations

import pickle
import re
from pathlib import Path

import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer

_TOKEN = re.compile(r"[a-z][a-z0-9\-]+")
STOP = frozenset(ENGLISH_STOP_WORDS)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]


def _binary_vectorizer(vocab_texts: list[str]) -> CountVectorizer:
    v = CountVectorizer(tokenizer=tokenize, lowercase=False, binary=True, token_pattern=None)
    v.fit(vocab_texts)
    return v


def jaccard_best(src: list[str], tgt: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """For each source text, the maximum token-set Jaccard similarity over targets, and its argmax."""
    if not src or not tgt:
        return np.zeros(len(src)), np.full(len(src), -1)
    v = _binary_vectorizer(src + tgt)
    A = v.transform(src).astype(np.float32)
    B = v.transform(tgt).astype(np.float32)
    inter = (A @ B.T).toarray()
    a = np.asarray(A.sum(1)).ravel()[:, None]
    b = np.asarray(B.sum(1)).ravel()[None, :]
    union = a + b - inter
    with np.errstate(divide="ignore", invalid="ignore"):
        J = np.where(union > 0, inter / union, 0.0)
    return J.max(1), J.argmax(1)


class TfidfModel:
    """TF-IDF with vocabulary/IDF fitted on training-period text only."""

    def __init__(self, vectorizer: TfidfVectorizer | None = None):
        self.v = vectorizer

    @classmethod
    def fit(cls, texts: list[str], min_df: int = 3, max_features: int = 200_000) -> TfidfModel:
        v = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None, min_df=min_df,
                            max_features=max_features, ngram_range=(1, 2), sublinear_tf=True)
        v.fit(texts)
        return cls(v)

    def best(self, src: list[str], tgt: list[str]) -> tuple[np.ndarray, np.ndarray]:
        if not src or not tgt:
            return np.zeros(len(src)), np.full(len(src), -1)
        A = self.v.transform(src)
        B = self.v.transform(tgt)
        S = (A @ B.T).toarray()
        return S.max(1), S.argmax(1)

    def save(self, p: Path) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "wb") as fh:
            pickle.dump(self.v, fh)

    @classmethod
    def load(cls, p: Path) -> TfidfModel:
        with open(p, "rb") as fh:
            return cls(pickle.load(fh))


def bm25_best(src: list[str], tgt: list[str], k1: float = 1.5, b: float = 0.75) -> tuple[np.ndarray, np.ndarray]:
    """BM25 retrieval of each source text against the target collection.

    Returns the best BM25 score normalised by the query's self-score at average document length
    (sum of IDF of its distinct terms), so an identical sentence scores about 1.
    """
    if not src or not tgt:
        return np.zeros(len(src)), np.full(len(src), -1)
    v = CountVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None)
    tf = v.fit_transform(tgt).tocsc().astype(np.float32)
    n_docs = tf.shape[0]
    df = np.asarray((tf > 0).sum(0)).ravel()
    idf = np.log1p((n_docs - df + 0.5) / (df + 0.5)).astype(np.float32)
    dl = np.asarray(tf.sum(1)).ravel()
    avgdl = dl.mean() if n_docs else 1.0
    tf = tf.tocoo()
    denom = tf.data + k1 * (1 - b + b * dl[tf.row] / avgdl)
    w = sp.csr_matrix((idf[tf.col] * tf.data * (k1 + 1) / denom, (tf.row, tf.col)), shape=tf.shape)
    Q = v.transform(src)
    Q.data[:] = 1.0
    S = (Q @ w.T).toarray()
    # Self-score of the query at average document length with tf = 1 is sum(idf): an identical
    # sentence in the target scores ~1.0 after normalisation.
    upper = np.asarray(Q.multiply(idf[None, :]).sum(1)).ravel()
    with np.errstate(divide="ignore", invalid="ignore"):
        norm = np.where(upper > 0, S.max(1) / upper, 0.0)
    return norm, S.argmax(1)


def keywords(text: str, idf: dict[str, float], k: int = 5) -> list[str]:
    """Top-k distinctive terms (unigrams+bigrams) of a text by tf × training IDF."""
    toks = tokenize(text)
    grams = toks + [f"{a} {b}" for a, b in zip(toks, toks[1:])]
    if not grams:
        return []
    counts: dict[str, int] = {}
    for g in grams:
        counts[g] = counts.get(g, 0) + 1
    scored = sorted(((c * idf.get(g, 0.0), g) for g, c in counts.items() if g in idf), reverse=True)
    return [g for _, g in scored[:k]]


def gram_set(text: str) -> set[str]:
    """Unigrams and bigrams of the filtered token sequence (same scheme as ``keywords``)."""
    toks = tokenize(text)
    return set(toks) | {f"{a} {b}" for a, b in zip(toks, toks[1:])}


def keyword_presence(kws: list[str], target_grams: set[str]) -> float:
    """Share of keywords present in the target's gram set (NaN if the unit has no keywords)."""
    if not kws:
        return float("nan")
    return sum(kw in target_grams for kw in kws) / len(kws)
