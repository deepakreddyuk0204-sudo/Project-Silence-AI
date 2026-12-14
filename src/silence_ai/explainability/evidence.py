"""Explainable Silence Intelligence (ESI): evidence cards for units and firm-years.

Every alert carries: identifiers, reporting period, the earlier disclosure, the closest evidence
in the later filing (with location and official SEC URL), the comparison method, the reason for
the classification, a confidence value, alternative explanations, model/version information and
limitations. Explanations are *statistical descriptions* of how the score was produced, not causal
claims, and never accusations.
"""

from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from silence_ai.evaluation.registry import git_commit
from silence_ai.utilities.config import ROOT, load_config, path

ALTERNATIVES = {
    "potential_omission": [
        "The underlying event or programme may have ended (e.g. a completed acquisition, an expired rule).",
        "The risk may have been consolidated into a broader risk factor using very different wording.",
        "The information may now appear only in a table, exhibit or document not parsed as narrative text.",
        "A change in SEC rules or accounting standards may have removed the reporting requirement.",
        "Section boundaries may have been extracted imperfectly for either filing.",
    ],
    "contextually_explained": [
        "Most peer banks with similar text dropped it in the same year, which points to an industry-wide or regulatory change.",
    ],
    "reduced_detail": [
        "Specific figures or examples may have been updated or moved elsewhere rather than withheld.",
        "Editorial shortening of long risk factors is common and usually benign.",
    ],
    "relocated": ["The information was moved to another section (e.g. MD&A); it is still disclosed."],
    "rephrased": ["Wording changed; the information is still disclosed."],
    "unchanged": ["No material change."],
    "insufficient_evidence": ["The similarity evidence is ambiguous; human review is needed before any conclusion."],
    "extraction_failure": ["The filing could not be parsed reliably; no omission conclusion is possible."],
}
LIMITATIONS = ("Omission labels are produced by a rule-based detector with frozen thresholds and a frozen, "
               "pretrained sentence-embedding model; they have not yet been validated against human annotations. "
               "An omission is an investigative signal, not evidence of misconduct.")


class ArtifactMissing(RuntimeError):
    """A pipeline output needed to answer the request does not exist (HTTP 503, not 404)."""


def model_version() -> dict:
    """Version of the run that PRODUCED the detection outputs (from its run manifest), not the checkout."""
    man = path("processed") / "run_manifest_detection.json"
    if man.exists():
        m = json.loads(man.read_text())
        return {"source": "run_manifest_detection.json", **{k: m.get(k) for k in (
            "git_commit", "run_utc", "detection_config_sha256_12", "embedding_model", "embedding_revision", "input_sha256")},
                "embedding_training": "pretrained, frozen (inference only)"}
    cfg = load_config()
    h = hashlib.sha256(json.dumps(cfg["detection"], sort_keys=True, default=str).encode()).hexdigest()[:12]
    return {"source": "current checkout (no run manifest found)", "git_commit": git_commit(), "detection_config_sha256_12": h,
            "embedding_model": cfg["detection"]["embedding_model"], "embedding_revision": cfg["detection"].get("embedding_revision"),
            "embedding_training": "pretrained, frozen (inference only)"}


_CACHE: dict = {}


def _sig(paths: list) -> tuple:
    return tuple((str(p), p.stat().st_mtime) if p.exists() else (str(p), None) for p in paths)


def _tables() -> dict:
    """Load evidence tables; re-load when any file changes; missing files are never cached as empty."""
    cdir = path("interim") / "corpus_pilot"
    files = [path("processed") / "unit_comparisons_pilot.parquet", path("processed") / "sentence_matches_pilot.parquet",
             cdir / "units.parquet", cdir / "filings.parquet", path("processed") / "pilot_csi.parquet",
             path("processed") / "panel_drops.parquet", cdir / "sentences.parquet", path("metadata") / "documents_manifest.csv"]
    sig = _sig(files)
    if _CACHE.get("sig") == sig:
        return _CACHE["tables"]
    t = _load_tables()
    if all(x[1] is not None for x in sig):
        _CACHE.update({"sig": sig, "tables": t})
    return t


def _load_tables() -> dict:
    cdir = path("interim") / "corpus_pilot"
    t = {}
    for name, p in {"uc": path("processed") / "unit_comparisons_pilot.parquet",
                    "sm": path("processed") / "sentence_matches_pilot.parquet",
                    "units": cdir / "units.parquet", "filings": cdir / "filings.parquet",
                    "csi": path("processed") / "pilot_csi.parquet",
                    "drops": path("processed") / "panel_drops.parquet"}.items():
        t[name] = pd.read_parquet(p) if p.exists() else pd.DataFrame()
    if not t["sm"].empty:
        cdir_s = cdir / "sentences.parquet"
        t["sents"] = pd.read_parquet(cdir_s, columns=["sentence_id", "text", "in_risk_section", "filing_id", "doc_index"]) \
            if cdir_s.exists() else pd.DataFrame()
    docs_p = path("metadata") / "documents_manifest.csv"
    t["docs"] = pd.read_csv(docs_p) if docs_p.exists() else pd.DataFrame()
    return t


def _doc_url(filing_id: str, doc_index: int) -> str:
    docs = _tables()["docs"]
    if docs.empty:
        return ""
    acc = filing_id.split("_", 1)[1]
    d = docs[(docs["accession"] == acc) & (docs["doc_type"] != "XBRL-COMPANYFACTS")].copy()
    d["_ex"] = d["doc_type"].str.startswith("EX")
    d = d.sort_values(["_ex", "filename"]).reset_index(drop=True)
    return str(d.loc[int(doc_index), "url"]) if int(doc_index) < len(d) else ""


def _annotation_status(unit_id: str) -> str:
    sample_p = path("annotations") / "annotation_sample_v1.csv"
    ann_p = path("annotations") / "human_annotations.jsonl"
    if not sample_p.exists():
        return "not in annotation sample"
    s = pd.read_csv(sample_p, usecols=["item_id", "unit_id"])
    items = set(s.loc[s["unit_id"] == unit_id, "item_id"])
    if not items:
        return "not in annotation sample"
    if ann_p.exists():
        from silence_ai.utilities.io import read_jsonl

        labs = [r for r in read_jsonl(ann_p) if r.get("item_id") in items]
        if labs:
            return f"human-annotated ({len({r.get('annotator_id') for r in labs})} annotator(s)); see evaluation"
    return "in annotation sample; not yet annotated"


def unit_evidence(unit_id: str) -> dict | None:
    t = _tables()
    uc, units = t["uc"], t["units"]
    if uc.empty or units.empty or t["sm"].empty or t.get("sents", pd.DataFrame()).empty:
        raise ArtifactMissing("detection outputs (unit comparisons, units, sentence matches, sentences)")
    if unit_id not in set(uc["unit_id"]):
        return None
    r = uc[uc["unit_id"] == unit_id].iloc[0]
    u = units[units["unit_id"] == unit_id].iloc[0]
    sm = t["sm"][t["sm"]["unit_id"] == unit_id]
    sents = t["sents"].set_index("sentence_id")
    prev_fid, cur_fid = r["pair_id"].split("->")
    matches = []
    for _, s in sm.sort_values("cos", ascending=True).iterrows():
        tgt, jt = s["cos_target_id"], s["jac_target_id"]
        matches.append({
            "earlier_sentence": sents.loc[s["src_sentence_id"], "text"] if s["src_sentence_id"] in sents.index else "",
            # semantic method: its own best target and score
            "best_later_sentence": sents.loc[tgt, "text"] if tgt in sents.index else "",
            "semantic_similarity": round(float(s["cos"]), 3),
            "later_location": "Risk Factors" if bool(s["cos_target_in_risk"]) else "elsewhere in later filing",
            "semantic_best_inside_risk_factors": round(float(s.get("cos_in_risk", np.nan)), 3),
            "later_document_url": _doc_url(cur_fid, int(sents.loc[tgt, "doc_index"])) if tgt in sents.index else "",
            # lexical method: its OWN best target (may differ from the semantic one) and score
            "jaccard_best_later_sentence": sents.loc[jt, "text"] if jt in sents.index else "",
            "lexical_jaccard": round(float(s["jac"]), 3),
            "tfidf_best_score": round(float(s["tfidf"]), 3), "bm25_best_score": round(float(s["bm25"]), 3),
            "note": "Each score is the maximum for its own method; TF-IDF/BM25 targets are not stored.",
        })
    label = r["label_sod"]
    return {
        "unit_id": unit_id, "cik": int(r["cik"]), "earlier_fiscal_year": int(r["prev_fy"]), "later_fiscal_year": int(r["cur_fy"]),
        "earlier_filing_id": prev_fid, "later_filing_id": cur_fid, "unit_type": u["unit_type"],
        "risk_category": u["category"], "risk_headline": u["headline"], "earlier_text": u["text"],
        "earlier_document_url": u["source_url"],
        "classification": label, "reason": r["reason_sod"], "confidence": float(r["confidence_sod"]),
        "comparison_method": ("Each sentence of the earlier unit was compared with every narrative sentence of the whole "
                              "later filing (10-K and Exhibit 13) using frozen Sentence-Transformer cosine similarity; "
                              "lexical baselines shown for reference."),
        "aggregates": {k: (None if pd.isna(r[k]) else round(float(r[k]), 4)) for k in
                       ["frac_ret_cos", "frac_exact", "frac_ret_outside_risk", "mean_cos", "min_cos", "kw_presence_all"]},
        "baseline_labels": {m: r[f"label_{m}"] for m in ["keyword", "jac", "tfidf", "bm25"]},
        "peer_context": {"peer_banks_with_similar_text": int(r.get("peer_n_banks_similar", 0) or 0),
                         "share_of_those_peers_that_dropped_it": None if pd.isna(r.get("peer_share_dropped", np.nan))
                         else round(float(r["peer_share_dropped"]), 3)},
        "sentence_evidence": matches, "alternative_explanations": ALTERNATIVES.get(label, []),
        "financial_relevance": "Not estimated: materiality scoring is not implemented in v0.1.",
        "annotation_status": _annotation_status(unit_id), "model_version": model_version(),
        "limitations": LIMITATIONS,
    }


def firm_year_explanation(cik: int, fiscal_year: int) -> dict | None:
    t = _tables()
    csi = t["csi"]
    defn_p = path("results") / "pilot" / "pilot_csi_definition.json"
    if csi.empty or not defn_p.exists():
        raise ArtifactMissing("pilot CSI outputs")
    row = csi[(csi["cik"] == cik) & (csi["fiscal_year"] == fiscal_year)]
    if row.empty:
        return None
    r = row.iloc[0]
    comps = [c[len("contrib_"):] for c in csi.columns if c.startswith("contrib_")]
    defn = json.loads(defn_p.read_text())
    peers = csi[csi["fiscal_year"] == fiscal_year]
    uc = t["uc"]
    top = uc[(uc["cik"] == cik) & (uc["cur_fy"] == fiscal_year) & uc["label_sod"].isin(["potential_omission", "contextually_explained", "insufficient_evidence"])]
    drops = t["drops"]
    dsub = drops[(drops["cik"] == cik) & (drops["fiscal_year"] == fiscal_year)] if not drops.empty else drops
    return {
        "cik": cik, "fiscal_year": fiscal_year, "csi": None if pd.isna(r["csi"]) else round(float(r["csi"]), 2),
        "csi_coverage": round(float(r["csi_coverage"]), 3),
        "components": [{"component": c, "raw_value": None if pd.isna(r[c]) else round(float(r[c]), 5),
                        "training_percentile": None if pd.isna(r[f"x_{c}"]) else round(float(r[f"x_{c}"]), 3),
                        "weight": round(float(defn["weights"][c]), 4),
                        "contribution_points": None if pd.isna(r[f"contrib_{c}"]) else round(float(r[f"contrib_{c}"]), 2)}
                       for c in comps],
        "peer_median_csi_same_year": round(float(peers["csi"].median()), 2),
        "rank_among_pilot_banks": int((peers["csi"] > r["csi"]).sum() + 1) if not pd.isna(r["csi"]) else None,
        "n_pilot_banks_same_year": int(peers["csi"].notna().sum()),
        "flagged_units": top[["unit_id", "label_sod", "confidence_sod"]].to_dict(orient="records"),
        "xbrl_drops": {"renamed": int(dsub["is_renamed"].sum()) if len(dsub) else 0,
                       "peer_common": int(dsub["is_peer_common"].sum()) if len(dsub) else 0,
                       "idiosyncratic": int(dsub["is_idiosyncratic"].sum()) if len(dsub) else 0,
                       "idiosyncratic_concepts": dsub.loc[dsub["is_idiosyncratic"], "concept"].tolist()[:50] if len(dsub) else []},
        "interpretation": ("CSI = 100 × weighted mean of training-period percentiles of the components (equal weights). "
                           "Contributions are exact additive shares of the index. This describes how unusual the "
                           "disclosure changes were relative to FY2015–2019 pilot filings; it is not a probability of "
                           "distress and not a causal statement."),
        "model_version": model_version(), "limitations": LIMITATIONS,
    }


def reset_cache() -> None:
    _CACHE.clear()


__all__ = ["ROOT", "firm_year_explanation", "model_version", "unit_evidence"]
