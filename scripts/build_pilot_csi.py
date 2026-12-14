"""Build filing-level text omission features and the full CSI-text for the pilot (P1).

Usage: python scripts/build_pilot_csi.py
Inputs : data/processed/unit_comparisons_pilot.parquet (t-1 -> t), corpus, embeddings, panel drops
Outputs: data/processed/pilot_filing_features.parquet, data/processed/pilot_csi.parquet,
         results/pilot/*.csv, results/figures/pilot_csi_trajectories.png

Components (protocol §6.3, all computed from filings t and earlier):
  omission_share        char-weighted share of t-1 Risk Factors units classified potential_omission at t
  semantic_discontinuity 1 - char-weighted mean best cosine of t-1 units against filing t
  detail_reduction      max(0, 1 - risk_chars(t) / risk_chars(t-1))
  persistence           char-weighted share of t-2 units omitted at t-1 that are still omitted at t
  peer_deviation        omission_share minus same-year median across pilot banks, floored at 0
  xbrl_idiosyncratic    XBRL idiosyncratic drop rate of the same 10-K (from the P2 panel build)
ECDFs are fitted on pilot filings with fiscal year 2015–2019 only.
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from silence_ai.evaluation.registry import register_experiment
from silence_ai.semantic_detection.classifier import apply_classifiers
from silence_ai.semantic_detection.embeddings import EmbeddingStore
from silence_ai.semantic_detection.lexical import TfidfModel
from silence_ai.semantic_detection.matcher import aggregate_units, match_pair
from silence_ai.silence_index.csi import CorporateSilenceIndex
from silence_ai.utilities.config import load_config, path

cfg = load_config()
thr = cfg["detection"]["thresholds"]
NAMES = {19617: "JPM", 70858: "BAC", 831001: "C", 72971: "WFC", 886982: "GS", 895421: "MS", 36104: "USB",
         713676: "PNC", 719739: "SIVB"}
cdir = path("interim") / "corpus_pilot"
filings = pd.read_parquet(cdir / "filings.parquet")
units = pd.read_parquet(cdir / "units.parquet")
sents = pd.read_parquet(cdir / "sentences.parquet")
uc = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet")
tfidf = TfidfModel.load(path("models") / "tfidf_pilot.pkl")
kw_idf = dict(zip(tfidf.v.get_feature_names_out(), tfidf.v.idf_))
store = EmbeddingStore()

# ---- skip-one comparisons (t-2 -> t) for persistence ----
f = filings.sort_values(["cik", "fiscal_year"])
skip_rows = []
for cik, g in f.groupby("cik"):
    g = g.reset_index(drop=True)
    for i in range(2, len(g)):
        p2, c = g.iloc[i - 2], g.iloc[i]
        if c["fiscal_year"] - p2["fiscal_year"] != 2:
            continue
        pair = {"prev_filing_id": p2["filing_id"], "cur_filing_id": c["filing_id"], "pair_id": f"{p2['filing_id']}=>{c['filing_id']}",
                "prev_extraction_ok": bool(p2["extraction_ok"]), "cur_extraction_ok": bool(c["extraction_ok"]),
                "cur_fy": int(c["fiscal_year"]), "prev_fy": int(p2["fiscal_year"])}
        sm, kw = match_pair(pair, units, sents, store, tfidf, kw_idf)
        if sm.empty:
            continue
        sm["pair_id"] = pair["pair_id"]
        agg = aggregate_units(sm, kw, units[units["filing_id"] == p2["filing_id"]], thr)
        skip_rows.append(apply_classifiers(agg, pd.DataFrame([pair]), thr)[["unit_id", "label_sod", "cur_fy"]])
skip = pd.concat(skip_rows, ignore_index=True).rename(columns={"label_sod": "label_skip", "cur_fy": "skip_target_fy"})
print(f"skip-one comparisons: {skip['unit_id'].nunique()} units")

# ---- filing-level features (indexed by the CURRENT filing t of each comparison) ----
fil_by_id = filings.set_index("filing_id")
uc["prev_filing_id"] = uc["pair_id"].str.split("->").str[0]
uc["cur_filing_id"] = uc["pair_id"].str.split("->").str[1]
uc["w"] = uc["n_chars"].clip(lower=1)
rows = []
for pid, g in uc.groupby("pair_id"):
    cur = fil_by_id.loc[g["cur_filing_id"].iloc[0]]
    prev = fil_by_id.loc[g["prev_filing_id"].iloc[0]]
    w = g["w"].to_numpy()
    om = g["label_sod"].eq("potential_omission").to_numpy()
    rows.append({
        "cik": int(cur["cik"]), "fiscal_year": int(cur["fiscal_year"]), "filing_id": cur.name,
        "filing_date": cur["filing_date"], "prev_filing_id": prev.name, "n_units_prev": len(g),
        "omission_share": float((w * om).sum() / w.sum()),
        "semantic_discontinuity": float(1 - np.average(g["mean_cos"], weights=w)),
        "detail_reduction": float(max(0.0, 1 - cur["risk_chars"] / prev["risk_chars"])) if prev["risk_chars"] else np.nan,
        "n_potential_omission": int(om.sum()), "n_contextually_explained": int(g["label_sod"].eq("contextually_explained").sum()),
        "n_relocated": int(g["label_sod"].eq("relocated").sum()), "n_reduced_detail": int(g["label_sod"].eq("reduced_detail").sum()),
        "n_insufficient_evidence": int(g["label_sod"].eq("insufficient_evidence").sum()),
        "n_extraction_failure": int(g["label_sod"].eq("extraction_failure").sum()),
        "extraction_ok": bool(cur["extraction_ok"] and prev["extraction_ok"]),
    })
ff = pd.DataFrame(rows).sort_values(["cik", "fiscal_year"]).reset_index(drop=True)

# persistence at t: units of t-2 omitted in (t-2 -> t-1) and still omitted in (t-2 -> t)
om_prev = uc[uc["label_sod"].eq("potential_omission")][["unit_id", "fiscal_year", "cik", "n_chars", "cur_fy"]]
om_prev = om_prev.merge(skip, on="unit_id", how="left")
persist = []
for r in ff.itertuples():
    t = r.fiscal_year
    cand = om_prev[(om_prev["cik"] == r.cik) & (om_prev["cur_fy"] == t - 1)]
    base_units = units[(units["cik"] == r.cik) & (units["fiscal_year"] == t - 2)]
    f2 = filings[(filings["cik"] == r.cik) & (filings["fiscal_year"] == t - 2)]
    # v3: persistence needs valid evidence in all three filings (t-2, t-1, t); otherwise unavailable
    if f2.empty or not bool(f2["extraction_ok"].iloc[0]) or not r.extraction_ok:
        persist.append(np.nan)
        continue
    if base_units.empty or not ((skip["skip_target_fy"] == t) & skip["unit_id"].isin(base_units["unit_id"])).any():
        persist.append(np.nan)
        continue
    still = cand[cand["label_skip"].eq("potential_omission") & (cand["skip_target_fy"] == t)]
    persist.append(float(still["n_chars"].sum() / base_units["n_chars"].sum()))
ff["persistence"] = persist
# v2: extraction failures make text components unavailable (lower coverage) instead of scoring them
text_comp = ["omission_share", "semantic_discontinuity", "detail_reduction", "persistence"]
ff.loc[~ff["extraction_ok"], text_comp] = np.nan
# v3: peer deviation relative to the median omission share of the other pilot banks' most recent
# comparisons whose later filing was filed in the 365 days BEFORE the focal filing (>= 3 banks)
ff["filing_date"] = pd.to_datetime(ff["filing_date"])
devs = []
for r in ff.itertuples():
    w = ff[(ff["cik"] != r.cik) & (ff["filing_date"] < r.filing_date) & (ff["filing_date"] >= r.filing_date - pd.Timedelta(days=365))
           & ff["omission_share"].notna()]
    w = w.sort_values("filing_date").drop_duplicates("cik", keep="last")
    devs.append(max(0.0, r.omission_share - w["omission_share"].median()) if (len(w) >= 3 and pd.notna(r.omission_share)) else np.nan)
ff["peer_deviation"] = devs

# XBRL idiosyncratic drop rate from the panel (same registrant and fiscal year)
panel = pd.read_parquet(path("processed") / "panel_firm_years.parquet")[["cik", "fiscal_year", "xbrl_idiosyncratic_drop_rate",
                                                                        "xbrl_drop_rate", "xbrl_renamed_rate", "xbrl_peer_common_rate"]]
ff = ff.merge(panel, on=["cik", "fiscal_year"], how="left")
ff["bank"] = ff["cik"].map(NAMES)
ff.to_parquet(path("processed") / "pilot_filing_features.parquet", index=False)

# ---- CSI-text ----
COMP = ["omission_share", "semantic_discontinuity", "detail_reduction", "persistence", "peer_deviation",
        "xbrl_idiosyncratic_drop_rate"]
train = ff[ff["fiscal_year"].between(*cfg["splits"]["train"])]
csi = CorporateSilenceIndex(COMP).fit(train)
t = csi.transform(ff)
out = pd.concat([ff, t], axis=1)
out.to_parquet(path("processed") / "pilot_csi.parquet", index=False)
R = path("results") / "pilot"
R.mkdir(parents=True, exist_ok=True)
tab = out.pivot_table(index="fiscal_year", columns="bank", values="csi").round(1)
tab.to_csv(R / "pilot_csi_by_bank_year.csv")
print(tab.to_string())
(R / "pilot_csi_definition.json").write_text(json.dumps(csi.describe(), indent=1, default=float))

# Text-component ablation: CSI without each component (descriptive: rank correlation with full CSI)
abl = {}
for c in COMP:
    sub = [x for x in COMP if x != c]
    m = CorporateSilenceIndex(sub).fit(train)
    abl[c] = float(pd.Series(m.transform(ff)["csi"]).corr(out["csi"], method="spearman"))
pd.Series(abl, name="spearman_with_full_csi").to_csv(R / "pilot_csi_component_ablation.csv")
corr = out[COMP].corr(method="spearman").round(3)
corr.to_csv(R / "pilot_component_spearman.csv")

fig, ax = plt.subplots(figsize=(8.5, 4.2))
for b, g in out.groupby("bank"):
    ax.plot(g["fiscal_year"], g["csi"], marker="o", lw=2.4 if b == "SIVB" else 1.0,
            color="crimson" if b == "SIVB" else None, alpha=1 if b == "SIVB" else 0.55, label=b)
ax.axvline(2019.5, color="grey", ls=":", lw=0.8)
ax.text(2017, 2, "ECDF fitted on 2015-2019", fontsize=7, color="grey")
ax.set_xlabel("Fiscal year of 10-K (t)")
ax.set_ylabel("CSI-text (0-100)")
ax.set_title("Pilot Corporate Silence Index (equal weights); SVB highlighted (retrospective)")
ax.legend(ncol=5, fontsize=7)
fig.tight_layout()
F = path("results") / "figures"
fig.savefig(F / "pilot_csi_trajectories.png", dpi=150)
plt.close(fig)
register_experiment(
    exp_id="PILOT-CSI-TEXT-v3", hypothesis="H1/H4/H7 (exploratory, descriptive)",
    objective="Compute the full text+numeric CSI for the 9 pilot banks", dataset="corpus_pilot + panel",
    model="CSI equal weights over 6 components (ECDF fit FY2015-2019)", config={"components": COMP},
    split="ECDF train FY2015-2019; descriptive for all years", status="completed",
    results={"n_filing_years": len(out), "csi_abstained": int(out["csi"].isna().sum()),
             "component_ablation_spearman": abl},
    artefacts=["data/processed/pilot_csi.parquet", "results/pilot/pilot_csi_by_bank_year.csv",
               "results/figures/pilot_csi_trajectories.png"],
    limitations="9 banks selected with hindsight (SVB); descriptive only; no inference.")
