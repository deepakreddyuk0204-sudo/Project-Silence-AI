"""Retrospective case study: SVB Financial Group (CIK 719739) versus pilot peers.

RETROSPECTIVE: SVB was selected after its 2023 failure was known. Nothing here is an out-of-sample
prediction. Outputs (results/case_studies/svb/):
  timeline.csv              official events from EDGAR filings and the FDIC API
  svb_unit_changes.csv      SVB t-1 units by class with best-match evidence (FY2019->2022)
  svb_additions_fy2022.csv  FY2022 Risk Factors units with no counterpart in FY2021 (reverse direction)
  svb_xbrl_drops_fy2022.csv XBRL concepts dropped in the FY2022 10-K with their classification
  peer_comparison.csv       omission share / CSI for all pilot banks FY2020-2022
"""
from __future__ import annotations

import pandas as pd

from silence_ai.semantic_detection.classifier import apply_classifiers
from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import TfidfModel
from silence_ai.semantic_detection.matcher import aggregate_units, match_pair
from silence_ai.utilities.config import load_config, path

SVB = 719739
thr = load_config()["detection"]["thresholds"]
OUT = path("results") / "case_studies" / "svb"
OUT.mkdir(parents=True, exist_ok=True)
cdir = path("interim") / "corpus_pilot"
filings = pd.read_parquet(cdir / "filings.parquet")
units = pd.read_parquet(cdir / "units.parquet")
sents = pd.read_parquet(cdir / "sentences.parquet")
uc = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet")
sm = pd.read_parquet(path("processed") / "sentence_matches_pilot.parquet")
csi = pd.read_parquet(path("processed") / "pilot_csi.parquet")

timeline = pd.DataFrame([
    ("2023-02-24", "SEC EDGAR", "10-K for FY2022 filed (accession 0000719739-23-000021)", "0000719739-23-000021"),
    ("2023-03-08", "SEC EDGAR", "8-K, Item 7.01 Regulation FD Disclosure (strategic update materials)", "0001193125-23-064680"),
    ("2023-03-10", "SEC EDGAR 8-K Item 1.03; FDIC BankFind failures API (FAILDATE 3/10/2023)",
     "Silicon Valley Bank closed by the California DFPI; FDIC appointed receiver; registrant no longer parent of the bank",
     "0001193125-23-067777"),
    ("2023-03-17", "SEC EDGAR 8-K (filed 2023-03-22), Item 2.04",
     "SVB Financial Group filed a voluntary Chapter 11 petition (S.D.N.Y.)", "0001193125-23-076760"),
    ("2023-05-02", "SEC EDGAR", "Form 25-NSE (delisting) filed", "0001354457-23-000327"),
    ("2023-05-09", "SEC EDGAR", "NT 10-Q (notification of late filing) for Q1 2023", "0001193125-23-139553"),
    ("2025-01-24", "SEC EDGAR", "Form 15-12G (termination of registration)", "0001193125-25-012292"),
], columns=["date", "source", "event", "accession"])
timeline.to_csv(OUT / "timeline.csv", index=False)

# --- SVB unit changes with evidence ---
text = units.set_index("unit_id")["text"]
stext = sents.set_index("sentence_id")["text"]
s_uc = uc[(uc["cik"] == SVB)].copy()
s_uc["text"] = s_uc["unit_id"].map(text)
best = (sm[sm["unit_id"].isin(s_uc["unit_id"])].sort_values("cos").groupby("unit_id").first()[["cos", "cos_target_id"]])
s_uc = s_uc.merge(best, left_on="unit_id", right_index=True, how="left")
s_uc["weakest_sentence_best_match"] = s_uc["cos_target_id"].map(stext)
cols = ["prev_fy", "cur_fy", "unit_type", "category", "label_sod", "confidence_sod", "frac_ret_cos", "mean_cos",
        "kw_presence_all", "label_keyword", "label_tfidf", "reason_sod", "text", "cos", "weakest_sentence_best_match"]
s_uc[s_uc["cur_fy"] >= 2020][cols].sort_values(["cur_fy", "label_sod"]).to_csv(OUT / "svb_unit_changes.csv", index=False)

# --- additions: FY2022 units not found in FY2021 (reverse comparison) ---
f22 = filings[(filings["cik"] == SVB) & (filings["fiscal_year"] == 2022)].iloc[0]
f21 = filings[(filings["cik"] == SVB) & (filings["fiscal_year"] == 2021)].iloc[0]
tfidf = TfidfModel.load(path("models") / "tfidf_pilot.pkl")
kw_idf = dict(zip(tfidf.v.get_feature_names_out(), tfidf.v.idf_))
pair = {"prev_filing_id": f22["filing_id"], "cur_filing_id": f21["filing_id"], "pair_id": "reverse_22_to_21",
        "prev_extraction_ok": True, "cur_extraction_ok": True, "cur_fy": 2021, "prev_fy": 2022}
rsm, rkw = match_pair(pair, units, sents, EmbeddingStore(), tfidf, kw_idf)
rsm["pair_id"] = "reverse_22_to_21"
ragg = aggregate_units(rsm, rkw, units[units["filing_id"] == f22["filing_id"]], thr)
rlab = apply_classifiers(ragg, pd.DataFrame([pair]), thr)
rlab["text"] = rlab["unit_id"].map(text)
adds = rlab[rlab["label_sod"].isin(["potential_omission", "reduced_detail", "insufficient_evidence"])]
adds = adds.rename(columns={"label_sod": "label_reverse"})
adds[["unit_type", "category", "label_reverse", "frac_ret_cos", "mean_cos", "text"]].to_csv(OUT / "svb_additions_fy2022.csv", index=False)

# --- XBRL drops in FY2022 ---
drops = pd.read_parquet(path("processed") / "panel_drops.parquet")
d22 = drops[(drops["cik"] == SVB) & (drops["fiscal_year"] == 2022)].copy()
d22["class"] = d22.apply(lambda r: "renamed" if r["is_renamed"] else ("peer_common" if r["is_peer_common"] else "idiosyncratic"), axis=1)
d22.sort_values(["class", "concept"]).to_csv(OUT / "svb_xbrl_drops_fy2022.csv", index=False)

# --- peer comparison ---
pc = csi[csi["fiscal_year"].between(2020, 2022)][["bank", "fiscal_year", "csi", "omission_share", "semantic_discontinuity",
                                                    "detail_reduction", "persistence", "xbrl_idiosyncratic_drop_rate",
                                                    "n_potential_omission", "n_contextually_explained"]]
pc.sort_values(["fiscal_year", "csi"], ascending=[True, False]).to_csv(OUT / "peer_comparison.csv", index=False)
rank = pc.groupby("fiscal_year").apply(lambda g: int((g["csi"] > g.loc[g["bank"] == "SIVB", "csi"].iloc[0]).sum()) + 1,
                                       include_groups=False)
print("SVB CSI rank among 9 pilot banks (1 = highest) by year:", rank.to_dict())
print("SVB label counts FY2022:", s_uc[s_uc["cur_fy"] == 2022]["label_sod"].value_counts().to_dict())
print("FY2022 additions (units of FY2022 not found in FY2021):", len(adds))
print("SVB XBRL FY2022 drops:", d22["class"].value_counts().to_dict())
