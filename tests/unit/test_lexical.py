"""Unit tests for lexical similarity baselines (SYNTHETIC text)."""
import numpy as np

from silence_ai.semantic_detection.lexical import (
    TfidfModel,
    bm25_best,
    gram_set,
    jaccard_best,
    keyword_presence,
    keywords,
    tokenize,
)

A = "Changes in interest rates could reduce our net interest income."
B = "Cybersecurity incidents could disrupt our operations and harm our reputation."
C = "The scheduled cessation of LIBOR presents risks to financial instruments."


def test_tokenize_removes_stopwords():
    assert "the" not in tokenize("The bank and the regulator")


def test_jaccard_identical_and_disjoint():
    best, arg = jaccard_best([A], [B, A])
    assert np.isclose(best[0], 1.0) and arg[0] == 1
    best, _ = jaccard_best([C], [B])
    assert best[0] < 0.2


def test_bm25_identical_scores_near_one():
    best, arg = bm25_best([A], [B, A, C])
    assert arg[0] == 1 and 0.8 <= best[0] <= 1.3


def test_tfidf_and_keywords():
    m = TfidfModel.fit([A, B, C] * 5, min_df=1)
    best, arg = m.best([C], [A, B, C])
    assert arg[0] == 2 and best[0] > 0.99
    idf = dict(zip(m.v.get_feature_names_out(), m.v.idf_))
    kws = keywords(C, idf, k=3)
    assert len(kws) == 3
    assert keyword_presence(kws, gram_set(C)) == 1.0
    assert keyword_presence(kws, gram_set(A)) < 1.0


def test_empty_inputs():
    b, a = jaccard_best([], [A])
    assert len(b) == 0
    b, a = bm25_best([A], [])
    assert b[0] == 0 and a[0] == -1
    assert np.isnan(keyword_presence([], {"x"}))
