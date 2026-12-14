"""SEMI-SYNTHETIC mechanical perturbation benchmark (exploratory; NOT a primary result).

Built only by deleting or moving REAL sentences of REAL filings; no text is generated.
For each sampled training-period filing F (fiscal years 2015–2019), its Risk Factors units are the
source and a perturbed copy of F's own sentence pool is the target:
  * DELETE   (10 units): every sentence of the unit is removed from the target, plus any
             near-verbatim duplicate elsewhere in the filing (token Jaccard >= 0.9).
             Ground truth: omitted.  (Paraphrases elsewhere are NOT removed: semantic detectors may
             correctly find them, so measured recall is a lower bound on "semantic presence".)
  * RELOCATE (10 units): the unit's sentences stay but are flagged as outside Risk Factors.
             Ground truth: retained (relocated).
  * KEEP     (rest): unchanged. Ground truth: retained.
Reported per detector: recall on DELETE, false-omission rate on RELOCATE and KEEP, SOD relocation
accuracy. Limitations: identical-text KEEP units are trivially easy; real rephrasing is not simulated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from silence_ai.evaluation.registry import register_experiment
from silence_ai.semantic_detection.classifier import apply_classifiers
from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import TfidfModel, jaccard_best
from silence_ai.semantic_detection.matcher import aggregate_units, match_to_target
from silence_ai.utilities.config import load_config, path

cfg = load_config()
thr = cfg["detection"]["thresholds"]
rng = np.random.default_rng(cfg["project"]["random_seed"])
cdir = path("interim") / "corpus_pilot"
filings = pd.read_parquet(cdir / "filings.parquet")
units = pd.read_parquet(cdir / "units.parquet")
sents = pd.read_parquet(cdir / "sentences.parquet")
tfidf = TfidfModel.load(path("models") / "tfidf_pilot.pkl")
kw_idf = dict(zip(tfidf.v.get_feature_names_out(), tfidf.v.idf_))
store = EmbeddingStore()
pool = filings[filings["fiscal_year"].between(*cfg["splits"]["train"])]
sample = pool.sample(frac=1.0, random_state=7).groupby("cik").head(2)
results = []
for _, F in sample.iterrows():
    fid = F["filing_id"]
    su = units[(units["filing_id"] == fid) & (units["unit_type"] == "paragraph")]
    fs = sents[sents["filing_id"] == fid].reset_index(drop=True)
    ids, E = store.get(fid)
    pos = {s: i for i, s in enumerate(ids)}
    key = fs["doc_index"].astype(str) + ":" + fs["block_idx"].astype(str)
    ukey = dict(zip(su["doc_index"].astype(str) + ":" + su["block_idx"].astype(str), su["unit_id"]))
    fs["unit_id"] = key.map(ukey)
    src = fs[fs["unit_id"].notna()].copy()
    multi = src.groupby("unit_id").size()
    eligible = multi[multi >= 2].index.to_numpy()
    if len(eligible) < 30:
        continue
    chosen = rng.choice(eligible, size=20, replace=False)
    delete, relocate = set(chosen[:10]), set(chosen[10:])
    # target = copy of filing sentences with perturbations
    tgt = fs.copy()
    del_sent = tgt["unit_id"].isin(delete)
    del_txt = tgt.loc[del_sent, "text"].tolist()
    keep_mask = ~del_sent
    if del_txt:  # also remove near-verbatim duplicates elsewhere (lexical criterion)
        others = tgt[keep_mask]
        best, _ = jaccard_best(others["text"].tolist(), del_txt)
        dup_idx = others.index[best >= 0.9]
        keep_mask.loc[dup_idx] = False
    tgt = tgt[keep_mask].copy()
    tgt.loc[tgt["unit_id"].isin(relocate), "in_risk_section"] = False
    A = E[[pos[s] for s in src["sentence_id"]]]
    B = E[[pos[s] for s in tgt["sentence_id"]]]
    sm, kw = match_to_target(f"synthetic:{fid}", src[["sentence_id", "unit_id", "text"]], A,
                             tgt[["sentence_id", "text", "in_risk_section"]], B, su, tfidf, kw_idf)
    agg = aggregate_units(sm, kw, su, thr)
    pair = pd.DataFrame([{"pair_id": f"synthetic:{fid}", "prev_extraction_ok": True, "cur_extraction_ok": True,
                          "cur_fy": int(F["fiscal_year"]), "prev_fy": int(F["fiscal_year"])}])
    lab = apply_classifiers(agg, pair, thr)
    lab["truth"] = np.where(lab["unit_id"].isin(delete), "deleted",
                            np.where(lab["unit_id"].isin(relocate), "relocated", "kept"))
    lab["filing_id"] = fid
    results.append(lab)
R = pd.concat(results, ignore_index=True)
methods = {"SOD (semantic)": "label_sod", "Keyword": "label_keyword", "Jaccard": "label_jac", "TF-IDF": "label_tfidf",
           "BM25": "label_bm25"}
rows = []
for name, col in methods.items():
    pred_om = R[col].eq("potential_omission")
    row = {"method": name,
           "recall_deleted": float(pred_om[R["truth"] == "deleted"].mean()),
           "false_omission_relocated": float(pred_om[R["truth"] == "relocated"].mean()),
           "false_omission_kept": float(pred_om[R["truth"] == "kept"].mean()),
           "omission_or_reduced_on_deleted": float(R.loc[R["truth"] == "deleted", col].isin(["potential_omission", "reduced_detail"]).mean())}
    if col == "label_sod":
        row["relocation_detected"] = float(R.loc[R["truth"] == "relocated", col].eq("relocated").mean())
        row["abstained_on_deleted"] = float(R.loc[R["truth"] == "deleted", col].eq("insufficient_evidence").mean())
    rows.append(row)
tab = pd.DataFrame(rows)
OUT = path("results") / "semisynthetic"
OUT.mkdir(parents=True, exist_ok=True)
tab.to_csv(OUT / "benchmark_results.csv", index=False)
R[["filing_id", "unit_id", "truth", "label_sod", "label_keyword", "label_jac", "label_tfidf", "label_bm25",
   "frac_ret_cos", "mean_cos"]].to_csv(OUT / "benchmark_unit_labels.csv", index=False)
counts = R["truth"].value_counts().to_dict()
print(f"filings: {R['filing_id'].nunique()}, units by truth: {counts}")
print(tab.round(3).to_string())
register_experiment(
    exp_id="SEMISYN-v1", hypothesis="H2/H6 (exploratory, semi-synthetic, NOT confirmatory)",
    objective="Controlled deletion/relocation of real paragraphs to sanity-check detectors",
    dataset=f"{R['filing_id'].nunique()} pilot filings FY2015-2019 (2 per bank, seed)", model="SOD + baselines",
    config={"n_delete": 10, "n_relocate": 10, "dup_jaccard": 0.9}, split="training years only", status="completed",
    results={"units": counts, "table": tab.round(4).to_dict(orient="records")},
    artefacts=["results/semisynthetic/benchmark_results.csv"],
    limitations="Semi-synthetic; kept units are identical text (trivial); no real rephrasing; paraphrases of deleted text may remain.")
