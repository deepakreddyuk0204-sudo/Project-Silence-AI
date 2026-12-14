"""Generate LaTeX tables for paper/ directly from result files (no hand-typed numbers).

Usage: python scripts/make_paper_tables.py
Writes paper/tables/{hypotheses,models,coverage,semisynthetic,pilot_csi}.tex and copies figures.
"""
import json
import shutil

import pandas as pd

from silence_ai.utilities.config import ROOT, path

T = ROOT / "paper" / "tables"
F = ROOT / "paper" / "figures"
T.mkdir(parents=True, exist_ok=True)
F.mkdir(parents=True, exist_ok=True)
R = path("results")
y1 = json.loads((R / "panel" / "panel_results_y1_adverse_final.json").read_text())
y2 = json.loads((R / "panel" / "panel_results_y2_div_cut_final.json").read_text())


def f(x, d=3):
    return "--" if x is None or x != x else f"{x:.{d}f}"


h1, h4, h5 = y1["H1_primary"], y1["H4_primary"], y1["H5_primary"]
rows = [
    ("H1", "Clustered logit, year FE", f"OR per SD {f(h1['odds_ratio_per_train_sd'],2)} [{f(h1['or_ci95'][0],2)}, {f(h1['or_ci95'][1],2)}]",
     f(h1["p_value"]), f(y1["holm_adjusted_p"]["H1"]), "not supported"),
    ("H4", "Test ROC-AUC difference (bootstrap)", f"$\\Delta$AUC {f(h4['auc_diff'],4)} [{f(h4['ci_low'],4)}, {f(h4['ci_high'],4)}]",
     f(h4["p_value"]), f(y1["holm_adjusted_p"]["H4"]), "not supported"),
    ("H5", "Wald test persistent $-$ new", f"$\\beta$ {f(h5['coef_persistent'],3)} vs {f(h5['coef_new_idiosyncratic'],3)}",
     f(h5["p_value_diff"]), f(y1["holm_adjusted_p"]["H5"]), "not supported"),
]
tex = ["\\begin{tabular}{llllll}", "\\toprule", "Hyp. & Test & Estimate [95\\% CI] & $p$ & Holm $p$ & Verdict \\\\", "\\midrule"]
tex += [" & ".join(r) + " \\\\" for r in rows]
tex += ["\\midrule", f"Y2 & H1 / H4 (secondary) & OR {f(y2['H1_primary']['odds_ratio_per_train_sd'],2)} / $\\Delta$AUC {f(y2['H4_primary']['auc_diff'],4)} & "
        f"{f(y2['H1_primary']['p_value'])} / {f(y2['H4_primary']['p_value'])} & -- & not supported \\\\", "\\bottomrule", "\\end{tabular}"]
(T / "hypotheses.tex").write_text("\n".join(tex) + "\n")

m = pd.read_csv(R / "panel" / "model_comparison_y1_adverse_final.csv")
keep = ["A_controls", "B_controls_csi_equal", "B_controls_csi_pca", "B_controls_csi_nnlogit", "C_controls_components",
        "D_csi_only", "F_controls_add_rate_placebo", "GBM_controls", "GBM_controls_components", "MLP_controls", "MLP_controls_components"]
m = m[m["model"].isin(keep)].set_index("model").loc[keep].reset_index()
tex = ["\\begin{tabular}{lrrrr}", "\\toprule", "Model & ROC-AUC & PR-AUC & Brier & Recall@FPR10\\% \\\\", "\\midrule"]
for r in m.itertuples():
    tex.append(f"{r.model.replace('_', '\\_')} & {f(r.test_roc_auc)} & {f(r.test_pr_auc)} & {f(r.test_brier,4)} & {f(r.test_recall_at_fpr10)} \\\\")
tex += ["\\bottomrule", "\\end{tabular}"]
(T / "models.tex").write_text("\n".join(tex) + "\n")

s = y1["summary"]
dq = json.loads((R / "data_quality" / "data_quality_summary.json").read_text())
cov = [("Pilot registrants", "9"), ("Pilot original 10-K filings (FY2014--2025)", str(dq["pilot_original_10k"])),
       ("Risk Factors sections found", dq["risk_found"]), ("Risk Factors units", f"{dq['units_total']:,}"),
       ("Narrative sentences (whole filings)", f"{dq['sentences_total']:,}"),
       ("Panel entities screened / included", f"{dq['panel_entities_screened']:,} / {dq['panel_entities_included']:,}"),
       ("Panel 10-K firm-years", f"{dq['panel_firm_years_all']:,}"), ("Eligible firm-years FY2015--2024", f"{dq['panel_eligible_2015_2024']:,}"),
       ("XBRL concept drops (renamed / peer-common / idiosyncratic)", f"{dq['xbrl_drops']['total']:,} ({dq['xbrl_drops']['renamed']:,} / {dq['xbrl_drops']['peer_common']:,} / {dq['xbrl_drops']['idiosyncratic']:,})"),
       ("Train / validation / test firm-years (Y1)", f"{s['n']['train']:,} / {s['n']['val']:,} / {s['n']['test']:,}"),
       ("Events train / validation / test (Y1)", f"{s['positives']['train']} / {s['positives']['val']} / {s['positives']['test']}"),
       ("Association sample (H1, H5)", f"{s['association_sample_n']:,}")]
tex = ["\\begin{tabular}{lr}", "\\toprule", "Item & Value \\\\", "\\midrule"] + [f"{a} & {b} \\\\" for a, b in cov] + ["\\bottomrule", "\\end{tabular}"]
(T / "coverage.tex").write_text("\n".join(tex) + "\n")

b = pd.read_csv(R / "semisynthetic" / "benchmark_results.csv")
tex = ["\\begin{tabular}{lrrr}", "\\toprule", "Method & Strict recall (deleted) & Omission or reduced & False omission (kept) \\\\", "\\midrule"]
tex += [f"{r.method} & {f(r.recall_deleted)} & {f(r.omission_or_reduced_on_deleted)} & {f(r.false_omission_kept)} \\\\" for r in b.itertuples()]
tex += ["\\bottomrule", "\\end{tabular}"]
(T / "semisynthetic.tex").write_text("\n".join(tex) + "\n")

pc = pd.read_csv(R / "pilot" / "pilot_csi_by_bank_year.csv").set_index("fiscal_year")
pc = pc.loc[[y for y in pc.index if 2019 <= y <= 2023]]
tex = ["\\begin{tabular}{l" + "r" * len(pc.columns) + "}", "\\toprule", "FY & " + " & ".join(pc.columns) + " \\\\", "\\midrule"]
tex += [f"{y} & " + " & ".join("--" if v != v else f"{v:.0f}" for v in pc.loc[y]) + " \\\\" for y in pc.index]
tex += ["\\bottomrule", "\\end{tabular}"]
(T / "pilot_csi.tex").write_text("\n".join(tex) + "\n")

for fig in ["pilot_csi_trajectories.png", "panel_roc_calibration_y1_adverse.png", "panel_csi_by_year.png"]:
    shutil.copy(R / "figures" / fig, F / fig)
print("tables:", sorted(p.name for p in T.glob("*.tex")))
