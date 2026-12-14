"""Semantic Omission Detector (SOD), part 1: align each earlier disclosure with the later filing.

For a consecutive filing pair (t−1 → t) of the same registrant, every sentence of every Risk
Factors unit in t−1 is matched against EVERY narrative sentence of filing t (primary document
and Exhibit 13), with four similarity functions:

* ``cos``   — cosine of frozen Sentence-Transformer embeddings (semantic)
* ``jac``   — token-set Jaccard (lexical overlap)
* ``tfidf`` — TF-IDF cosine, IDF fitted on training years (lexical, weighted)
* ``bm25``  — normalised BM25 retrieval score (lexical retrieval)

The best match location (inside / outside the new Risk Factors section) is kept so that
relocated information can be distinguished from omitted information. Unit-level aggregates
are computed for the classifier (``classifier.py``).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import (
    TfidfModel,
    bm25_best,
    gram_set,
    jaccard_best,
    keyword_presence,
    keywords,
)


def consecutive_pairs(filings: pd.DataFrame) -> pd.DataFrame:
    """Pairs (prev, cur) of consecutive original 10-Ks per registrant, ordered by fiscal year."""
    rows = []
    for cik, g in filings.sort_values(["cik", "fiscal_year"]).groupby("cik"):
        g = g.reset_index(drop=True)
        for i in range(1, len(g)):
            p, c = g.iloc[i - 1], g.iloc[i]
            rows.append({"cik": cik, "prev_filing_id": p["filing_id"], "cur_filing_id": c["filing_id"],
                         "prev_fy": int(p["fiscal_year"]), "cur_fy": int(c["fiscal_year"]),
                         "gap_years": int(c["fiscal_year"] - p["fiscal_year"]),
                         "prev_extraction_ok": bool(p["extraction_ok"]), "cur_extraction_ok": bool(c["extraction_ok"]),
                         "cur_filing_date": c["filing_date"]})
    return pd.DataFrame(rows)


def match_pair(pair: dict, units: pd.DataFrame, sentences: pd.DataFrame, store: EmbeddingStore,
               tfidf: TfidfModel, kw_idf: dict[str, float]) -> tuple[pd.DataFrame, pd.DataFrame]:
    prev_id, cur_id = pair["prev_filing_id"], pair["cur_filing_id"]
    su = units[units["filing_id"] == prev_id]
    ps = sentences[sentences["filing_id"] == prev_id]
    cs = sentences[sentences["filing_id"] == cur_id].reset_index(drop=True)
    if su.empty or cs.empty:
        return pd.DataFrame(), pd.DataFrame()

    # source sentences belonging to units
    key = ps["doc_index"].astype(str) + ":" + ps["block_idx"].astype(str)
    ps = ps.assign(_key=key)
    ukey = su["doc_index"].astype(str) + ":" + su["block_idx"].astype(str)
    umap = dict(zip(ukey, su["unit_id"]))
    src = ps[ps["_key"].isin(umap)].copy()
    src["unit_id"] = src["_key"].map(umap)
    src = src.reset_index(drop=True)
    if src.empty:
        return pd.DataFrame(), pd.DataFrame()

    prev_ids, prev_emb = store.get(prev_id)
    cur_ids, cur_emb = store.get(cur_id)
    pidx = {sid: i for i, sid in enumerate(prev_ids)}
    cidx = {sid: i for i, sid in enumerate(cur_ids)}
    A = prev_emb[[pidx[s] for s in src["sentence_id"]]]
    B = cur_emb[[cidx[s] for s in cs["sentence_id"]]]
    return match_to_target(f"{prev_id}->{cur_id}", src, A, cs, B, su, tfidf, kw_idf)


def match_to_target(pair_id: str, src: pd.DataFrame, A: np.ndarray, cs: pd.DataFrame, B: np.ndarray,
                    su: pd.DataFrame, tfidf: TfidfModel, kw_idf: dict[str, float]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Core matching given explicit source sentences (with unit_id) / target sentences and embeddings.

    ``cs`` must have columns sentence_id, text, in_risk_section. Used by ``match_pair`` and by the
    semi-synthetic benchmark (which perturbs the target)."""
    cs = cs.reset_index(drop=True)
    src = src.reset_index(drop=True)
    S = A @ B.T
    cos_best, cos_arg = S.max(1), S.argmax(1)
    in_mask = cs["in_risk_section"].to_numpy().astype(bool)
    # best match INSIDE the later Risk Factors section and OUTSIDE it, computed separately, so that a
    # duplicate elsewhere in the filing cannot turn retained Item 1A text into a "relocation"
    cos_in = S[:, in_mask].max(1) if in_mask.any() else np.full(len(S), -1.0, dtype=np.float32)
    cos_out = S[:, ~in_mask].max(1) if (~in_mask).any() else np.full(len(S), -1.0, dtype=np.float32)
    src_txt, tgt_txt = src["text"].tolist(), cs["text"].tolist()
    jac, jac_arg = jaccard_best(src_txt, tgt_txt)
    tf, _ = tfidf.best(src_txt, tgt_txt)
    bm, _ = bm25_best(src_txt, tgt_txt)
    in_risk = cs["in_risk_section"].to_numpy()
    sm = pd.DataFrame({
        "pair_id": pair_id, "unit_id": src["unit_id"], "src_sentence_id": src["sentence_id"],
        "src_chars": src["text"].str.len(), "cos": cos_best.astype(np.float32),
        "cos_target_id": cs["sentence_id"].to_numpy()[cos_arg], "cos_target_in_risk": in_risk[cos_arg],
        "cos_in_risk": cos_in.astype(np.float32), "cos_outside_risk": cos_out.astype(np.float32),
        "jac": jac.astype(np.float32), "jac_target_id": cs["sentence_id"].to_numpy()[jac_arg],
        "jac_target_in_risk": in_risk[jac_arg], "tfidf": tf.astype(np.float32), "bm25": bm.astype(np.float32),
    })
    tgt_all = gram_set(" ".join(tgt_txt))
    tgt_risk = gram_set(" ".join(cs.loc[cs["in_risk_section"].astype(bool), "text"]))
    kw_rows = []
    for _, u in su.iterrows():
        kws = keywords(u["text"], kw_idf, k=5)
        kw_rows.append({"unit_id": u["unit_id"], "keywords": "; ".join(kws),
                        "kw_presence_all": keyword_presence(kws, tgt_all),
                        "kw_presence_risk": keyword_presence(kws, tgt_risk)})
    return sm, pd.DataFrame(kw_rows)


def aggregate_units(sm: pd.DataFrame, kw: pd.DataFrame, su: pd.DataFrame, thr: dict) -> pd.DataFrame:
    """Unit-level aggregates of sentence matches for each similarity function."""
    if sm.empty:
        return pd.DataFrame()
    t = thr
    d = sm.assign(
        w=sm["src_chars"].clip(lower=1),
        ret_cos=sm["cos"] >= t["retained_semantic"],
        exact=sm["jac"] >= t["unchanged_lexical"],
        ret_jac=sm["jac"] >= t["retained_jaccard"],
        ret_tfidf=sm["tfidf"] >= t["retained_tfidf"],
        ret_bm25=sm["bm25"] >= t["retained_bm25"],
    )
    # relocation evidence: retained somewhere, but NOT retained inside the later Risk Factors section
    d["ret_out"] = d["ret_cos"] & (d["cos_in_risk"] < t["retained_semantic"])

    def wmean(x, w):
        return float(np.average(x, weights=w)) if len(x) else float("nan")

    rows = []
    for uid, g in d.groupby("unit_id", sort=False):
        w = g["w"].to_numpy()
        nret = g["ret_cos"].sum()
        rows.append({
            "unit_id": uid, "pair_id": g["pair_id"].iloc[0], "n_sent": len(g),
            "frac_ret_cos": wmean(g["ret_cos"], w), "frac_exact": wmean(g["exact"], w),
            "frac_ret_jac": wmean(g["ret_jac"], w), "frac_ret_tfidf": wmean(g["ret_tfidf"], w),
            "frac_ret_bm25": wmean(g["ret_bm25"], w),
            # v3: character-weighted share of RETAINED text that has no retained match inside Risk Factors
            "frac_ret_outside_risk": wmean(g.loc[g["ret_cos"], "ret_out"], g.loc[g["ret_cos"], "w"]) if nret else float("nan"),
            "mean_cos": wmean(g["cos"], w), "min_cos": float(g["cos"].min()), "mean_jac": wmean(g["jac"], w),
            "mean_tfidf": wmean(g["tfidf"], w), "mean_bm25": wmean(g["bm25"], w),
        })
    agg = pd.DataFrame(rows)
    agg = agg.merge(kw, on="unit_id", how="left")
    meta = su[["unit_id", "filing_id", "cik", "fiscal_year", "unit_type", "category", "headline", "n_chars"]]
    return meta.merge(agg, on="unit_id", how="inner")
