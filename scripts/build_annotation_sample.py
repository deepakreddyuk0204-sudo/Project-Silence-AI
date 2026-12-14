"""Freeze the stratified annotation sample v1 (protocol §8) — run once, before any human labelling.

Strata (by detector output, to over-sample rare and contested cases):
  potential_omission, contextually_explained, insufficient_evidence, relocated, reduced_detail,
  rephrased, unchanged, and lexical_disagreement (TF-IDF says omitted but SOD says retained).
Each item carries the earlier unit, the three closest sentences in the later filing (semantic) and
the three closest by lexical overlap, with their location and SEC source URLs, so an annotator can
decide without opening the filing — and the full filing URLs so they can open it.

Detector predictions are written to a SEPARATE file and are not shown in the annotation interface
(blind annotation). 25 % of items (stratified) form the development split; 75 % are held out.

Outputs: data/annotations/annotation_sample_v1.csv, data/annotations/annotation_sample_v1_predictions.csv
Refuses to overwrite an existing sample (frozen).
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import _binary_vectorizer
from silence_ai.utilities.config import load_config, path


def jaccard_matrix(src: list[str], tgt: list[str]) -> np.ndarray:
    v = _binary_vectorizer(src + tgt)
    A = v.transform(src).astype(np.float32)
    B = v.transform(tgt).astype(np.float32)
    inter = (A @ B.T).toarray()
    a = np.asarray(A.sum(1)).ravel()[:, None]
    b = np.asarray(B.sum(1)).ravel()[None, :]
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(a + b - inter > 0, inter / (a + b - inter), 0.0)

OUT = path("annotations")
sample_p = OUT / "annotation_sample_v1.csv"
if sample_p.exists() and "--force" not in sys.argv:
    sys.exit(f"{sample_p} exists (frozen). Refusing to overwrite.")
seed = load_config()["project"]["random_seed"]
rng = np.random.default_rng(seed)
NAMES = {19617: "JPMorgan Chase", 70858: "Bank of America", 831001: "Citigroup", 72971: "Wells Fargo",
         886982: "Goldman Sachs", 895421: "Morgan Stanley", 36104: "U.S. Bancorp", 713676: "PNC", 719739: "SVB Financial"}
uc = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet")
sm = pd.read_parquet(path("processed") / "sentence_matches_pilot.parquet")
cdir = path("interim") / "corpus_pilot"
units = pd.read_parquet(cdir / "units.parquet").set_index("unit_id")
sents = pd.read_parquet(cdir / "sentences.parquet").set_index("sentence_id")
filings = pd.read_parquet(cdir / "filings.parquet").set_index("filing_id")
docs = pd.read_csv(path("metadata") / "documents_manifest.csv")
store = EmbeddingStore()

uc["stratum"] = uc["label_sod"]
dis = uc["label_tfidf"].eq("potential_omission") & uc["label_sod"].isin(["unchanged", "rephrased", "relocated"])
uc.loc[dis, "stratum"] = "lexical_disagreement"
quota = {"potential_omission": 80, "contextually_explained": 10, "insufficient_evidence": 40, "relocated": 40,
         "reduced_detail": 60, "rephrased": 60, "unchanged": 40, "lexical_disagreement": 70}
picked = []
for s, q in quota.items():
    g = uc[uc["stratum"] == s]
    picked.append(g.sample(min(q, len(g)), random_state=seed))
S = pd.concat(picked).reset_index(drop=True)
S = S.sample(frac=1.0, random_state=seed).reset_index(drop=True)  # shuffle order shown to annotators
S["item_id"] = [f"A1-{i:04d}" for i in range(len(S))]
S["split"] = "heldout"
for s, g in S.groupby("stratum"):
    n_dev = int(round(0.25 * len(g)))
    S.loc[g.index[:n_dev], "split"] = "dev"


def doc_url(filing_id: str, doc_index: int) -> str:
    acc = filing_id.split("_", 1)[1]
    d = docs[(docs["accession"] == acc) & (docs["doc_type"] != "XBRL-COMPANYFACTS")].copy()
    d["_ex"] = d["doc_type"].str.startswith("EX")
    d = d.sort_values(["_ex", "filename"]).reset_index(drop=True)
    return d.loc[int(doc_index), "url"] if int(doc_index) < len(d) else ""


rows, preds = [], []
for r in S.itertuples():
    u = units.loc[r.unit_id]
    prev_fid, cur_fid = r.pair_id.split("->")
    # true top-3 distinct later-filing sentences: semantic = max cosine over the unit's sentences,
    # lexical = max token-set Jaccard over the unit's sentences (display aids for the annotator)
    usents = sents[(sents["filing_id"] == prev_fid) & (sents["doc_index"] == u["doc_index"]) & (sents["block_idx"] == u["block_idx"])]
    tgt = sents[sents["filing_id"] == cur_fid]
    pid, PE = store.get(prev_fid)
    cid, CE = store.get(cur_fid)
    ppos, cpos = {x: k for k, x in enumerate(pid)}, {x: k for k, x in enumerate(cid)}
    A = PE[[ppos[x] for x in usents.index]]
    Bm = CE[[cpos[x] for x in tgt.index]]
    semsc = (A @ Bm.T).max(0)
    top_s = np.argsort(-semsc)[:3]
    J = jaccard_matrix(usents["text"].tolist(), tgt["text"].tolist()).max(0)
    top_l = np.argsort(-J)[:3]
    flags = tgt["in_risk_section"].to_numpy()
    texts = tgt["text"].to_numpy()

    def ev(idx, scores):
        return [f"[{'Risk Factors' if flags[k] else 'elsewhere in filing'} | {scores[k]:.2f}] {texts[k]}" for k in idx] + [""] * (3 - len(idx))

    se = ev(top_s, semsc)
    le = ev(top_l, J)
    rows.append({
        "item_id": r.item_id, "split": r.split, "unit_id": r.unit_id, "company": NAMES.get(int(r.cik), r.cik),
        "earlier_fiscal_year": int(r.prev_fy), "later_fiscal_year": int(r.cur_fy), "unit_type": u["unit_type"],
        "risk_category": u["category"], "risk_headline": u["headline"], "earlier_text": u["text"],
        "earlier_filing_url": doc_url(prev_fid, u["doc_index"]),
        "later_filing_primary_url": doc_url(cur_fid, 0),
        "later_filing_ex13_url": doc_url(cur_fid, 1) if "EX-13" in str(filings.loc[cur_fid, "doc_types"]) else "",
        "closest_semantic_1": se[0], "closest_semantic_2": se[1], "closest_semantic_3": se[2],
        "closest_lexical_1": le[0], "closest_lexical_2": le[1], "closest_lexical_3": le[2],
        # annotation fields (empty; filled by human annotators via the UI or CSV)
        "human_label": "", "human_confidence": "", "evidence_location": "", "alternative_explanation": "",
        "annotator_id": "", "annotation_status": "unannotated", "notes": "",
    })
    preds.append({"item_id": r.item_id, "stratum": r.stratum, "label_sod": r.label_sod, "confidence_sod": r.confidence_sod,
                  "label_keyword": r.label_keyword, "label_jac": r.label_jac, "label_tfidf": r.label_tfidf,
                  "label_bm25": r.label_bm25, "frac_ret_cos": r.frac_ret_cos, "mean_cos": r.mean_cos})
A = pd.DataFrame(rows)
A.to_csv(sample_p, index=False)
PR = pd.DataFrame(preds).merge(A[["item_id", "split"]], on="item_id")
N_h = uc["stratum"].value_counts()
PR["N_h"] = PR["stratum"].map(N_h)
PR["n_h"] = PR.groupby("stratum")["item_id"].transform("size")
PR["n_h_split"] = PR.groupby(["stratum", "split"])["item_id"].transform("size")
PR["inclusion_prob"] = PR["n_h"] / PR["N_h"]
PR["inclusion_prob_split"] = PR["n_h_split"] / PR["N_h"]
PR["detector_version"] = "at-sampling"
PR.to_csv(OUT / "annotation_sample_v1_predictions.csv", index=False)
print(A["split"].value_counts().to_dict(), pd.DataFrame(preds)["stratum"].value_counts().to_dict())
