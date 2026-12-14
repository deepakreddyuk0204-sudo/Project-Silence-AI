"""Evaluate detectors against HUMAN annotations (H2, H3, H6 detection metrics) — v3.

Usage: python scripts/evaluate_annotations.py [--split heldout|dev]

Inputs: data/annotations/human_annotations.jsonl (web UI) and/or data/annotations/human_annotations_*.csv.
Every record is validated against one schema (item id, label vocabulary, confidence 1-3, annotator id);
invalid records are rejected and counted. AI-like annotator ids are rejected. Split membership comes
only from the frozen sample. Revisions: for each (item, annotator) the record with the highest revision
(then latest timestamp) is used.

Adjudication across annotators: majority label; ties are "unresolved" and excluded (counted).

Binary task: omission = human label `potential_omission`; `extraction_failure` / `insufficient_evidence`
excluded (counted). Metrics:
  * enriched-sample (unweighted) precision/recall/F1/FPR on the stratified sample;
  * design-weighted estimates with weights 1 / inclusion_prob_split (corpus-level approximation);
  * McNemar tests of paired correctness: H2 (SOD vs keyword, SOD vs TF-IDF) and H3/H6 (SOD with peer
    context vs SOD without, `label_sod_raw`).
H7 (text + numeric vs either alone) cannot be tested with unit-level text annotations (no numeric labels
per unit); reported as not testable.
If no valid human labels exist for the split the script reports "not evaluated".
"""
from __future__ import annotations

import argparse
import glob
import json
import re

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import cohen_kappa_score

from silence_ai.utilities.config import path
from silence_ai.utilities.io import read_jsonl

LABELS = {"unchanged", "rephrased", "renamed", "relocated", "reduced_detail", "legitimately_discontinued",
          "regulatory_or_standard_change", "potential_omission", "extraction_failure", "insufficient_evidence"}
FIELDS = ["item_id", "human_label", "human_confidence", "annotator_id", "annotation_status", "timestamp_utc", "revision"]
ap = argparse.ArgumentParser()
ap.add_argument("--split", default="heldout", choices=["heldout", "dev"])
a = ap.parse_args()
A = path("annotations")
out_p = path("results") / "annotation_evaluation.json"


def not_evaluated(reason: str, **extra) -> None:
    msg = {"status": "not evaluated", "reason": reason, **extra}
    out_p.write_text(json.dumps(msg, indent=1))
    print(json.dumps(msg))
    raise SystemExit(0)


frames = []
jl = read_jsonl(A / "human_annotations.jsonl")
if jl:
    frames.append(pd.DataFrame(jl).reindex(columns=FIELDS))
for f in sorted(glob.glob(str(A / "human_annotations_*.csv"))):
    frames.append(pd.read_csv(f, dtype=str).reindex(columns=FIELDS))
if not frames:
    not_evaluated("no human annotations found", n_human_labels=0)
H = pd.concat(frames, ignore_index=True)
H = H[H["human_label"].notna() & (H["human_label"].astype(str).str.strip() != "")]
sample = pd.read_csv(A / "annotation_sample_v1.csv")[["item_id", "split"]]
valid = (H["item_id"].isin(sample["item_id"]) & H["human_label"].isin(LABELS)
         & H["annotator_id"].astype(str).str.fullmatch(r"[A-Za-z0-9_\-]{1,20}")
         & ~H["annotator_id"].astype(str).str.contains(r"claude|gpt|llm|\bai\b", case=False, regex=True)
         & H["annotation_status"].fillna("annotated").isin(["annotated", "skipped"]))
conf = pd.to_numeric(H["human_confidence"], errors="coerce")
valid &= conf.isna() | conf.isin([1, 2, 3])
n_rejected = int((~valid).sum())
H = H[valid & (H["annotation_status"].fillna("annotated") == "annotated")].copy()
if H.empty:
    not_evaluated("no valid human annotations", n_rejected_records=n_rejected)
H["revision"] = pd.to_numeric(H["revision"], errors="coerce").fillna(1)
H["timestamp_utc"] = H["timestamp_utc"].astype("string").fillna("")
H = H.sort_values(["revision", "timestamp_utc"]).drop_duplicates(["item_id", "annotator_id"], keep="last")
pred = pd.read_csv(A / "annotation_sample_v1_predictions.csv")
H = H.merge(sample, on="item_id").merge(pred.drop(columns=["split"], errors="ignore"), on="item_id")
res = {"status": "evaluated", "split": a.split, "n_valid_labels": int(len(H)), "n_rejected_records": n_rejected,
       "annotators": sorted(H["annotator_id"].astype(str).unique()), "detector_version": str(pred["detector_version"].iloc[0])}
ann = res["annotators"]
if len(ann) >= 2:
    piv = H.pivot_table(index="item_id", columns="annotator_id", values="human_label", aggfunc="first")[ann[:2]].dropna()
    if len(piv):
        res["cohen_kappa"] = {"annotators": ann[:2], "n_items": int(len(piv)), "kappa": float(cohen_kappa_score(piv[ann[0]], piv[ann[1]]))}


def adjudicate(labels: pd.Series) -> str:
    vc = labels.value_counts()
    return vc.index[0] if (len(vc) == 1 or vc.iloc[0] > vc.iloc[1]) else "unresolved"


items = H.groupby("item_id").agg(human_label=("human_label", adjudicate), n_annotators=("annotator_id", "nunique")).reset_index()
items = items.merge(sample, on="item_id").merge(pred.drop(columns=["split"], errors="ignore"), on="item_id")
S = items[items["split"] == a.split]
if S.empty:
    not_evaluated(f"no valid human labels in split '{a.split}'", n_valid_labels_other_splits=int(len(items)))
res["n_items_split"] = int(len(S))
res["n_unresolved"] = int(S["human_label"].eq("unresolved").sum())
excl = S["human_label"].isin(["extraction_failure", "insufficient_evidence", "unresolved"])
res["excluded_extraction_insufficient_or_unresolved"] = int(excl.sum())
B = S[~excl]
w_col = "inclusion_prob_split" if "inclusion_prob_split" in B else "inclusion_prob"
w = 1.0 / B[w_col].to_numpy()
y = B["human_label"].eq("potential_omission").astype(int).to_numpy()


def prf(y, p, w=None):
    w = np.ones(len(y)) if w is None else w
    tp, fp = (w * (p == 1) * (y == 1)).sum(), (w * (p == 1) * (y == 0)).sum()
    fn, tn = (w * (p == 0) * (y == 1)).sum(), (w * (p == 0) * (y == 0)).sum()
    pr = tp / (tp + fp) if (tp + fp) else float("nan")
    rc = tp / (tp + fn) if (tp + fn) else float("nan")
    f1 = 2 * pr * rc / (pr + rc) if (pr == pr and rc == rc and (pr + rc)) else float("nan")
    return {"precision": pr, "recall": rc, "f1": f1, "fpr": fp / (fp + tn) if (fp + tn) else float("nan"),
            "tp": float(tp), "fp": float(fp), "fn": float(fn), "tn": float(tn)}


def mcnemar(correct_a: np.ndarray, correct_b: np.ndarray) -> dict:
    b = int((correct_a & ~correct_b).sum())
    c = int((~correct_a & correct_b).sum())
    p = binomtest(b, b + c, 0.5).pvalue if (b + c) else float("nan")
    return {"a_right_b_wrong": b, "a_wrong_b_right": c, "exact_p": float(p)}


methods = {"sod": "label_sod", "sod_without_peer_context": "label_sod_raw", "keyword": "label_keyword",
           "jaccard": "label_jac", "tfidf": "label_tfidf", "bm25": "label_bm25"}
methods = {k: v for k, v in methods.items() if v in B}
P = {m: B[c].eq("potential_omission").astype(int).to_numpy() for m, c in methods.items()}
res["binary_enriched_sample"] = {m: prf(y, P[m]) for m in P}
res["binary_design_weighted"] = {m: prf(y, P[m], w) for m in P}
correct = {m: (P[m] == y) for m in P}
res["H2_mcnemar"] = {f"sod_vs_{m}": mcnemar(correct["sod"], correct[m]) for m in ("keyword", "tfidf") if m in correct}
if "sod_without_peer_context" in correct:
    res["H3_H6_mcnemar_context_vs_no_context"] = mcnemar(correct["sod"], correct["sod_without_peer_context"])
    neg = y == 0
    res["H3_H6_false_positives"] = {"with_context": int((P["sod"][neg] == 1).sum()),
                                    "without_context": int((P["sod_without_peer_context"][neg] == 1).sum())}
res["H7"] = "not testable with unit-level text annotations (requires firm-year labels covering numeric omissions)"
res["sod_abstention_rate_enriched"] = float(S["label_sod"].eq("insufficient_evidence").mean())
ws = 1.0 / S[w_col].to_numpy()
res["sod_abstention_rate_design_weighted"] = float((ws * S["label_sod"].eq("insufficient_evidence")).sum() / ws.sum())
res["completion_by_stratum"] = S.groupby("stratum")["item_id"].size().to_dict()
res["note"] = ("Enriched-sample metrics over-represent rare strata; design-weighted metrics approximate corpus-level "
               "performance only if annotation within each stratum is complete or random.")
out_p.write_text(json.dumps(res, indent=1, default=float))
print(json.dumps(res, indent=1, default=float))
