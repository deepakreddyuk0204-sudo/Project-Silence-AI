"""Semantic Omission Detector (SOD), part 2: rule-based, abstaining unit classification.

Classes (protocol §6.1)
    unchanged             most sentences retained near-verbatim inside the new Risk Factors section
    rephrased             most sentences retained semantically, wording changed
    relocated             most retained sentences now sit outside the new Risk Factors section
    reduced_detail        part of the unit retained, part not
    potential_omission    little or nothing of the unit can be found anywhere in the later filing
    contextually_explained a potential omission that peers made at the same time (peer-common drop)
    insufficient_evidence similarity falls inside the abstention band around the omission boundary
    extraction_failure    the earlier or later filing could not be parsed reliably

The rules are deliberately simple and transparent so that each label can be explained by two or
three numbers; their thresholds live in configs/default.yaml.

Baseline detectors (keyword, Jaccard, TF-IDF, BM25) are reduced to the same three-way decision
(retained / reduced_detail / potential_omission) using their own similarity, so that all methods can
be compared on the same human-annotated units (H2).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

LABELS = ["unchanged", "rephrased", "relocated", "reduced_detail", "potential_omission",
          "contextually_explained", "insufficient_evidence", "extraction_failure"]
OMISSION_LIKE = {"potential_omission"}


def classify_semantic(row: pd.Series, thr: dict) -> tuple[str, str]:
    """Return (label, reason) for one unit using the semantic aggregates."""
    if not (row.get("prev_extraction_ok", True) and row.get("cur_extraction_ok", True)):
        return "extraction_failure", "earlier or later filing failed extraction quality checks"
    fr, fx, out = row["frac_ret_cos"], row["frac_exact"], row["frac_ret_outside_risk"]
    mc = row["mean_cos"]
    if fr >= thr["unit_retained_frac"]:
        if not np.isnan(out) and out >= thr["relocated_frac"]:
            return "relocated", f"{fr:.0%} of text retained; {out:.0%} of retained text now outside Risk Factors"
        if fx >= thr["unit_retained_frac"]:
            return "unchanged", f"{fx:.0%} of text matched near-verbatim (Jaccard>={thr['unchanged_lexical']})"
        return "rephrased", f"{fr:.0%} retained semantically (cos>={thr['retained_semantic']}) but only {fx:.0%} verbatim"
    if fr >= thr["unit_partial_frac"]:
        return "reduced_detail", f"only {fr:.0%} of the unit's text retained"
    lo = thr["omission_semantic"] - thr["abstain_band"]
    hi = thr["omission_semantic"] + thr["abstain_band"]
    if mc < lo:
        return "potential_omission", f"{fr:.0%} retained; mean best similarity {mc:.2f} < {lo:.2f} anywhere in later filing"
    if mc <= hi:
        return "insufficient_evidence", f"mean best similarity {mc:.2f} inside abstention band [{lo:.2f}, {hi:.2f}]"
    return "reduced_detail", f"{fr:.0%} of sentences retained but loosely similar text exists (mean cos {mc:.2f})"


def classify_baseline(frac: float, thr_ret: float, thr_part: float) -> str:
    if np.isnan(frac):
        return "insufficient_evidence"
    if frac >= thr_ret:
        return "retained"
    if frac >= thr_part:
        return "reduced_detail"
    return "potential_omission"


def apply_classifiers(units: pd.DataFrame, pairs: pd.DataFrame, thr: dict) -> pd.DataFrame:
    cols = [c for c in ["pair_id", "prev_extraction_ok", "cur_extraction_ok", "cur_fy", "prev_fy", "cur_filing_date"] if c in pairs]
    df = units.merge(pairs[cols], on="pair_id", how="left")
    lab = df.apply(lambda r: classify_semantic(r, thr), axis=1, result_type="expand")
    df["label_sod"], df["reason_sod"] = lab[0], lab[1]
    rp, pp = thr["unit_retained_frac"], thr["unit_partial_frac"]
    for m in ("jac", "tfidf", "bm25"):
        df[f"label_{m}"] = df[f"frac_ret_{m}"].apply(lambda f: classify_baseline(f, rp, pp))
    df["label_keyword"] = df["kw_presence_all"].apply(
        lambda f: classify_baseline(f, thr["retained_keyword"], thr["retained_keyword"] / 2))
    bad = ~(df["prev_extraction_ok"].fillna(True).astype(bool) & df["cur_extraction_ok"].fillna(True).astype(bool))
    for m in ("jac", "tfidf", "bm25", "keyword"):  # every detector is gated on extraction quality
        df.loc[bad, f"label_{m}"] = "extraction_failure"
    # Confidence of the semantic decision: distance from the nearest decision boundary, scaled.
    b = np.array([thr["unit_partial_frac"], thr["unit_retained_frac"]])
    dist_frac = np.min(np.abs(df["frac_ret_cos"].to_numpy()[:, None] - b[None, :]), axis=1)
    dist_cos = np.abs(df["mean_cos"].to_numpy() - thr["omission_semantic"])
    df["confidence_sod"] = np.clip(np.minimum(dist_frac / 0.2, dist_cos / 0.15), 0, 1).round(3)
    df.loc[df["label_sod"] == "extraction_failure", "confidence_sod"] = 0.0
    return df


def peer_context(df: pd.DataFrame, unit_emb: dict[str, np.ndarray], thr: dict, window_days: int = 365) -> pd.DataFrame:
    """Re-label potential omissions that peers also made (peer-common drops) — v3.

    For a potential omission u of bank i whose later filing was filed on date d: candidate peer units are
    the earlier-filing units of OTHER banks taken from each peer bank's most recent comparison whose later
    filing was filed in [d − ``window_days``, d) (information public before d; a rolling window rather
    than "same fiscal year, filed earlier", which disadvantaged early filers). Peer units labelled
    extraction_failure or insufficient_evidence are excluded. A peer bank "had the same disclosure" if
    one of its units has unit-embedding cosine >= ``peer_similar_cos`` with u; it "dropped it" if its most
    similar such unit was a potential omission (pre-context label). If >= ``peer_min_similar`` peer banks
    qualify and >= ``peer_common_share`` of them dropped it, u becomes ``contextually_explained``.
    ``cur_filing_date`` is required.
    """
    if "cur_filing_date" not in df:
        raise ValueError("peer_context requires cur_filing_date (filing-time availability)")
    df = df.copy()
    df["label_sod_raw"] = df["label_sod"]
    df["peer_n_banks_similar"] = 0
    df["peer_share_dropped"] = np.nan
    dates = pd.to_datetime(df["cur_filing_date"]).to_numpy()
    banks = df["cik"].to_numpy()
    valid = ~df["label_sod_raw"].isin(["extraction_failure", "insufficient_evidence"]).to_numpy()
    dropped = df["label_sod_raw"].isin(OMISSION_LIKE).to_numpy()
    E = np.stack([unit_emb[u] for u in df["unit_id"]])
    win = np.timedelta64(window_days, "D")
    for i in np.where(dropped)[0]:
        cand = valid & (banks != banks[i]) & (dates < dates[i]) & (dates >= dates[i] - win)
        if not cand.any():
            continue
        # keep only each peer bank's most recent comparison inside the window
        cdates = pd.Series(dates[cand], index=np.where(cand)[0])
        cbanks = pd.Series(banks[cand], index=cdates.index)
        latest = cdates.groupby(cbanks).transform("max")
        idx = cdates.index[cdates == latest].to_numpy()
        sims = E[idx] @ E[i]
        peers = {}
        for j, sim in zip(idx, sims):
            if sim < thr["peer_similar_cos"]:
                continue
            b = banks[j]
            if b not in peers or sim > peers[b][0]:
                peers[b] = (sim, dropped[j])
        n = len(peers)
        share = float(np.mean([v[1] for v in peers.values()])) if n else np.nan
        ix = df.index[i]
        df.at[ix, "peer_n_banks_similar"] = n
        df.at[ix, "peer_share_dropped"] = share
        if n >= thr["peer_min_similar"] and share >= thr["peer_common_share"]:
            df.at[ix, "label_sod"] = "contextually_explained"
            df.at[ix, "reason_sod"] = (df.at[ix, "reason_sod"] +
                                       f"; peer-common drop: {share:.0%} of {n} peer banks with similar text (filed in the prior {window_days} days) also dropped it")
    return df
