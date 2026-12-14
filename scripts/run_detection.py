"""Run omission detection on all consecutive filing pairs of a corpus.

Usage: python scripts/run_detection.py [--tag pilot]

Steps
1. Fit TF-IDF (and keyword IDF) on TRAINING-period filings only (fiscal years <= train end).
2. For each consecutive 10-K pair, match every Risk Factors sentence of t−1 against all sentences of t.
3. Aggregate to units, classify (SOD + baselines), apply peer context.
Outputs (data/processed/):
    sentence_matches_<tag>.parquet, unit_comparisons_<tag>.parquet, pairs_<tag>.parquet
    models/tfidf_<tag>.pkl (fitted vectoriser) and a run record in experiments/registry.jsonl
"""
import argparse
import time

import numpy as np
import pandas as pd

from silence_ai.evaluation.registry import register_experiment
from silence_ai.semantic_detection.classifier import apply_classifiers, peer_context
from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import TfidfModel
from silence_ai.semantic_detection.matcher import aggregate_units, consecutive_pairs, match_pair
from silence_ai.utilities.config import load_config, path

ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="pilot")
a = ap.parse_args()
cfg = load_config()
thr = cfg["detection"]["thresholds"]
t0 = time.time()
cdir = path("interim") / f"corpus_{a.tag}"
filings = pd.read_parquet(cdir / "filings.parquet")
units = pd.read_parquet(cdir / "units.parquet")
sents = pd.read_parquet(cdir / "sentences.parquet")
train_end = cfg["splits"]["train"][1]

# 1. TF-IDF fitted on training-period filings only (fiscal year <= train_end).
train_fids = set(filings.loc[filings["fiscal_year"] <= train_end, "filing_id"])
train_text = sents.loc[sents["filing_id"].isin(train_fids), "text"].tolist()
tfidf = TfidfModel.fit(train_text)
tfidf.save(path("models") / f"tfidf_{a.tag}.pkl")
kw_idf = dict(zip(tfidf.v.get_feature_names_out(), tfidf.v.idf_))
print(f"TF-IDF fitted on {len(train_text)} training sentences, vocab {len(kw_idf)}")

# 2-3. Match and aggregate.
pairs = consecutive_pairs(filings)
pairs["pair_id"] = pairs["prev_filing_id"] + "->" + pairs["cur_filing_id"]
store = EmbeddingStore()
SM, UA = [], []
for _, p in pairs.iterrows():
    sm, kw = match_pair(p.to_dict(), units, sents, store, tfidf, kw_idf)
    if sm.empty:
        print(f"  no units for pair {p['pair_id']}")
        continue
    su = units[units["filing_id"] == p["prev_filing_id"]]
    UA.append(aggregate_units(sm, kw, su, thr))
    SM.append(sm)
    print(f"{p['cik']} FY{p['prev_fy']}->{p['cur_fy']}: {len(su)} units, {len(sm)} sentences matched")
sm_all = pd.concat(SM, ignore_index=True)
ua = pd.concat(UA, ignore_index=True)

# Classify.
res = apply_classifiers(ua, pairs, thr)

# Unit embeddings (mean of sentence embeddings, re-normalised) for peer context.
unit_emb = {}
for fid in res["filing_id"].unique():
    ids, E = store.get(fid)
    pos = {s: i for i, s in enumerate(ids)}
    g = sm_all[sm_all["unit_id"].isin(set(res.loc[res["filing_id"] == fid, "unit_id"]))]
    for uid, gg in g.groupby("unit_id"):
        v = E[[pos[s] for s in gg["src_sentence_id"]]].mean(0)
        unit_emb[uid] = v / (np.linalg.norm(v) + 1e-9)
res = peer_context(res, unit_emb, thr)

out = path("processed")
sm_all.to_parquet(out / f"sentence_matches_{a.tag}.parquet", index=False)
res.to_parquet(out / f"unit_comparisons_{a.tag}.parquet", index=False)
pairs.to_parquet(out / f"pairs_{a.tag}.parquet", index=False)
np.save(path("interim") / f"unit_embeddings_{a.tag}.npy", np.stack([unit_emb[u] for u in res["unit_id"]]).astype(np.float16))
pd.Series(res["unit_id"]).to_frame().to_parquet(path("interim") / f"unit_embeddings_{a.tag}_ids.parquet", index=False)

import hashlib  # noqa: E402
import json  # noqa: E402

from silence_ai.evaluation.registry import git_commit  # noqa: E402
from silence_ai.utilities.io import sha256_file, utc_now  # noqa: E402

manifest = {"run_utc": utc_now(), "git_commit": git_commit(),
            "detection_config_sha256_12": hashlib.sha256(json.dumps(cfg["detection"], sort_keys=True, default=str).encode()).hexdigest()[:12],
            "embedding_model": cfg["detection"]["embedding_model"], "embedding_revision": cfg["detection"].get("embedding_revision"),
            "input_sha256": {n: sha256_file(cdir / f"{n}.parquet")[:16] for n in ("filings", "units", "sentences")},
            "outputs": [f"data/processed/unit_comparisons_{a.tag}.parquet", f"data/processed/sentence_matches_{a.tag}.parquet"]}
(out / "run_manifest_detection.json").write_text(json.dumps(manifest, indent=1))
summary = res["label_sod"].value_counts().to_dict()
print("SOD label counts:", summary)
for m in ("keyword", "jac", "tfidf", "bm25"):
    print(f"{m} label counts:", res[f"label_{m}"].value_counts().to_dict())
register_experiment(
    exp_id=f"DET-{a.tag}-v3", hypothesis="infrastructure (H2/H3/H6 inputs)",
    objective="Run SOD and baseline detectors on all consecutive pilot 10-K pairs",
    dataset=f"corpus_{a.tag}", model="all-MiniLM-L6-v2 (frozen) + Jaccard/TF-IDF/BM25/keyword",
    config={"thresholds": thr, "tfidf_fit_years": f"<= {train_end}"}, split="all pairs (descriptive)",
    status="completed", results={"n_pairs": len(pairs), "n_units": len(res), "sod_labels": summary},
    artefacts=[f"data/processed/unit_comparisons_{a.tag}.parquet"],
    limitations="Labels are model outputs, not ground truth; thresholds are initial frozen values.",
    runtime_s=round(time.time() - t0, 1))
print(f"done in {time.time()-t0:.0f}s")
