"""P2 panel experiments v2 (corrected after the AI council review): H1, H4, H5 + exploratory analyses.

Usage:
    python scripts/run_panel_experiments.py                    # development: train/validation only
    python scripts/run_panel_experiments.py --final            # adds test evaluation, H1, H5, sensitivities
    python scripts/run_panel_experiments.py --final --outcome y2_div_cut

v2 corrections (DECISIONS.md PROTOCOL-CHANGE-1..):
  * CSI ECDFs fitted on ALL eligible training firm-years (feature population, independent of whether
    an outcome is observed); CSI exported for every eligible firm-year incl. FY2025 and censored rows.
  * Label maturity: validation rows whose label was observed on/after the first test-period filing
    date are purged from hyper-parameter selection.
  * H1/H5 preprocessing fitted on training rows only, applied unchanged to the association sample.
  * H5 compares persistent idiosyncratic drops (v2 definition) with new idiosyncratic drops; the v1
    raw-persistence definition is reported as a sensitivity.
  * True 2-component CSI ablations; sensitivities: fixed C (no validation), strict-left ECDF,
    alternative net-income concepts, Deposits >= USD 1bn subsample (pre-registered robustness).
"""
from __future__ import annotations

import argparse
import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_curve

from silence_ai.evaluation.registry import register_experiment
from silence_ai.models.mlp import MLPConfig, predict_mlp, train_mlp
from silence_ai.silence_index.csi import CorporateSilenceIndex, pca_weights
from silence_ai.temporal_risk.panel_models import (
    CONTROLS,
    OMISSION,
    Preprocessor,
    _l2_logit,
    clustered_bootstrap_auc_diff,
    fit_l2_logit,
    metrics,
    nonneg_logit_weights,
    reliability_table,
)
from silence_ai.utilities.config import load_config, path

ap = argparse.ArgumentParser()
ap.add_argument("--final", action="store_true")
ap.add_argument("--outcome", default="y1_adverse", choices=["y1_adverse", "y2_div_cut", "y1_alt_concepts"])
a = ap.parse_args()
t0 = time.time()
cfg = load_config()
seed = cfg["project"]["random_seed"]
tr_y, va_y, te_y = (2015, 2019), (2020, 2021), (2022, 2024)
OUT = path("results") / "panel"
FIG = path("results") / "figures"
tag = "final" if a.final else "dev"
Y = a.outcome

fy = pd.read_parquet(path("processed") / "panel_firm_years.parquet")
OBS = "y2_label_observed_date" if Y == "y2_div_cut" else "label_observed_date"
D_VAL, D_TEST = pd.Timestamp("2021-01-01"), pd.Timestamp("2023-01-01")
pop = fy[fy["eligible"] & fy["fiscal_year"].between(tr_y[0], 2025)].copy().reset_index(drop=True)
# v3 (review round 2): split boundaries by FILING DATE with label maturity, so that every training label
# was observable before any validation filing and every validation label before any test filing.
obs = pd.to_datetime(pop[OBS])
pop["split"] = np.select(
    [(pop["filed"] < D_VAL) & (obs < D_VAL),
     (pop["filed"] >= D_VAL) & (pop["filed"] < D_TEST) & (obs < D_TEST),
     (pop["filed"] >= D_TEST) & (pop["fiscal_year"] <= te_y[1])],
    ["train", "val", "test"], "excluded")

# ---------- CSI (label-independent feature population) ----------
trpop = pop[(pop["filed"] < D_VAL)]  # CSI reference: all eligible filings public before validation
csi_eq = CorporateSilenceIndex(OMISSION).fit(trpop)
csi_left = CorporateSilenceIndex(OMISSION, ties="left", weight_method="equal_left_ecdf").fit(trpop)
Xn = csi_eq.normalised(trpop)
w_pca = pca_weights(Xn)
csi_pca = CorporateSilenceIndex(OMISSION, weights=w_pca, weight_method="pca").fit(trpop)
for name, mdl in [("csi_eq", csi_eq), ("csi_left", csi_left), ("csi_pca", csi_pca)]:
    t = mdl.transform(pop)
    pop[name] = t["csi"]
    if name == "csi_eq":
        pop["csi_coverage"] = t["csi_coverage"]
        for c in OMISSION:
            pop[f"x_{c}"] = t[f"x_{c}"]
for drop_c in OMISSION:  # true 2-component CSI ablations
    keep = [c for c in OMISSION if c != drop_c]
    pop[f"csi_minus_{drop_c}"] = CorporateSilenceIndex(keep).fit(trpop).transform(pop)["csi"]
pop[["cik", "fiscal_year", "split", "csi_eq", "csi_left", "csi_pca", "csi_coverage"] + [f"x_{c}" for c in OMISSION]].to_parquet(
    path("processed") / "panel_csi.parquet", index=False)

# ---------- supervised samples (observed outcome only) ----------
d = pop[pop[Y].notna() & pop["split"].isin(["train", "val", "test"])].copy().reset_index(drop=True)
tr, va, te = d[d.split == "train"], d[d.split == "val"], d[d.split == "test"]
# association sample for H1/H5: ALL eligible FY2015-2024 firm-years with an observed outcome (no purge)
assoc_sample = pop[pop[Y].notna() & pop["fiscal_year"].between(tr_y[0], te_y[1])].copy().reset_index(drop=True)
w_nnl = dict(zip(OMISSION, nonneg_logit_weights(np.nan_to_num(csi_eq.normalised(tr).to_numpy(), nan=0.5), tr[Y].to_numpy())))
csi_nnl = CorporateSilenceIndex(OMISSION, weights=w_nnl, weight_method="nonneg_logit").fit(trpop)
d["csi_nnl"] = csi_nnl.transform(d)["csi"]
tr, va, te = d[d.split == "train"], d[d.split == "val"], d[d.split == "test"]
summary = {"outcome": Y, "mode": tag, "version": "v3", "split_rule": "filing-date cutoffs 2021-01-01 / 2023-01-01 with label maturity",
           "n": {s_: int((d.split == s_).sum()) for s_ in ("train", "val", "test")}, "n_firms": int(d["cik"].nunique()),
           "observed_outcome_rows_excluded_by_split_rule": int((pop[Y].notna() & pop["fiscal_year"].between(tr_y[0], te_y[1]) & (pop["split"] == "excluded")).sum()),
           "association_sample_n": int(len(assoc_sample)),
           "positives": {"train": int(tr[Y].sum()), "val": int(va[Y].sum()),
                         "test": (int(te[Y].sum()) if a.final else "hidden (dev mode)")},
           "csi_population_rows": int(len(pop)), "csi_reference_rows": int(len(trpop)),
           "csi_abstained_share": float(pop["csi_eq"].isna().mean())}
print(json.dumps(summary, indent=1))

SPECS = {
    "A_controls": CONTROLS,
    "B_controls_csi_equal": CONTROLS + ["csi_eq"],
    "B_controls_csi_pca": CONTROLS + ["csi_pca"],
    "B_controls_csi_nnlogit": CONTROLS + ["csi_nnl"],
    "B_controls_csi_left_ecdf": CONTROLS + ["csi_left"],
    "C_controls_components": CONTROLS + OMISSION,
    "D_csi_only": ["csi_eq"],
    "E_controls_raw_drop_rate": CONTROLS + ["xbrl_drop_rate"],
    "F_controls_add_rate_placebo": CONTROLS + ["xbrl_add_rate"],
    **{f"abl_csi_minus_{c}": CONTROLS + [f"csi_minus_{c}"] for c in OMISSION},
    "S_controls_filing_lag": CONTROLS + ["filing_lag_days"],
    "S_controls_filing_lag_csi_equal": CONTROLS + ["filing_lag_days", "csi_eq"],
}
rows, preds, preds_fixed = [], {}, {}
for name, cols in SPECS.items():
    pp = Preprocessor(cols).fit(tr)
    Xtr, Xva, Xte = pp.transform(tr), pp.transform(va), pp.transform(te)
    C, _, m = fit_l2_logit(Xtr, tr[Y], Xva, va[Y], seed=seed)
    mf = _l2_logit(1.0, seed).fit(Xtr, tr[Y])  # sensitivity: fixed C, no validation labels used
    r = {"model": name, "family": "l2_logit", "features": cols, "C": C,
         **{f"train_{k}": v for k, v in metrics(tr[Y], m.predict_proba(Xtr)[:, 1]).items()},
         **{f"val_{k}": v for k, v in metrics(va[Y], m.predict_proba(Xva)[:, 1]).items()}}
    if a.final:
        preds[name] = m.predict_proba(Xte)[:, 1]
        preds_fixed[name] = mf.predict_proba(Xte)[:, 1]
        r.update({f"test_{k}": v for k, v in metrics(te[Y], preds[name]).items()})
        r["test_roc_auc_fixedC1"] = metrics(te[Y], preds_fixed[name])["roc_auc"]
    r["coefficients"] = dict(zip(Xtr.columns, np.round(m.coef_[0], 4)))
    rows.append(r)

for name, cols in {"GBM_controls": CONTROLS, "GBM_controls_components": CONTROLS + OMISSION}.items():
    best = None
    for lr in (0.03, 0.1):
        for depth in (2, 3):
            g = HistGradientBoostingClassifier(learning_rate=lr, max_depth=depth, max_iter=300, l2_regularization=1.0,
                                               early_stopping=False, random_state=seed).fit(tr[cols], tr[Y])
            vm = metrics(va[Y], g.predict_proba(va[cols])[:, 1])
            if best is None or (vm["roc_auc"] or 0) > (best[1]["roc_auc"] or 0):
                best = (g, vm, {"learning_rate": lr, "max_depth": depth})
    g, vm, hp = best
    r = {"model": name, "family": "hist_gbm", "features": cols, "hyperparameters": hp,
         **{f"train_{k}": v for k, v in metrics(tr[Y], g.predict_proba(tr[cols])[:, 1]).items()},
         **{f"val_{k}": v for k, v in vm.items()}}
    if a.final:
        preds[name] = g.predict_proba(te[cols])[:, 1]
        r.update({f"test_{k}": v for k, v in metrics(te[Y], preds[name]).items()})
    rows.append(r)

for mlp_name, mlp_cols in {"MLP_controls": CONTROLS}.items():
    ppm = Preprocessor(mlp_cols).fit(tr)
    mres0 = train_mlp(ppm.transform(tr).to_numpy(), tr[Y].to_numpy(), ppm.transform(va).to_numpy(), va[Y].to_numpy(),
                      MLPConfig(seed=seed), device="cpu", out_dir=path("models") / f"mlp_panel_{Y}_controls")
    r0 = {"model": mlp_name, "family": "pytorch_mlp", "features": mlp_cols, "hyperparameters": mres0["config"],
          "epochs_run": mres0["epochs_run"], "n_params": mres0["n_params"],
          **{f"val_{k}": v for k, v in metrics(va[Y], predict_mlp(mres0["model"], ppm.transform(va).to_numpy())).items()}}
    if a.final:
        preds[mlp_name] = predict_mlp(mres0["model"], ppm.transform(te).to_numpy())
        r0.update({f"test_{k}": v for k, v in metrics(te[Y], preds[mlp_name]).items()})
    rows.append(r0)
mlp_cols = CONTROLS + OMISSION
pp = Preprocessor(mlp_cols).fit(tr)
mres = train_mlp(pp.transform(tr).to_numpy(), tr[Y].to_numpy(), pp.transform(va).to_numpy(), va[Y].to_numpy(),
                 MLPConfig(seed=seed), device="cpu", out_dir=path("models") / f"mlp_panel_{Y}")
r = {"model": "MLP_controls_components", "family": "pytorch_mlp", "features": mlp_cols, "hyperparameters": mres["config"],
     "epochs_run": mres["epochs_run"], "n_params": mres["n_params"], "train_seconds": mres["train_seconds"],
     **{f"train_{k}": v for k, v in metrics(tr[Y], predict_mlp(mres["model"], pp.transform(tr).to_numpy())).items()},
     **{f"val_{k}": v for k, v in metrics(va[Y], predict_mlp(mres["model"], pp.transform(va).to_numpy())).items()}}
if a.final:
    preds["MLP_controls_components"] = predict_mlp(mres["model"], pp.transform(te).to_numpy())
    r.update({f"test_{k}": v for k, v in metrics(te[Y], preds["MLP_controls_components"]).items()})
rows.append(r)
res = pd.DataFrame(rows)
res.to_csv(OUT / f"model_comparison_{Y}_{tag}.csv", index=False)
show = ["model", "val_n_pos", "val_roc_auc"] + (["test_n_pos", "test_roc_auc", "test_pr_auc", "test_brier", "test_roc_auc_fixedC1"] if a.final else [])
print(res[show].round(4).to_string())

out = {"summary": summary, "csi": {"equal": csi_eq.describe(), "pca": csi_pca.describe(), "nonneg_logit": csi_nnl.describe()}}
for k in ("pca", "nonneg_logit"):
    out["csi"][k]["weights"] = {c: round(float(v), 4) for c, v in out["csi"][k]["weights"].items()}


def assoc(sample: pd.DataFrame, exposures: list[str], pp: Preprocessor):
    Z = pp.transform(sample)
    yfe = pd.get_dummies(sample["fiscal_year"], prefix="fy", drop_first=True, dtype=float)
    miss = [c for c in Z.columns if c.startswith("miss_") and not any(e in c for e in exposures)]
    miss = [c for c in miss if "drop_rate" not in c]
    X = sm.add_constant(pd.concat([Z[CONTROLS + miss], Z[exposures], yfe], axis=1))
    X = X.loc[:, ~X.T.duplicated()]
    X = X.loc[:, (X.std() > 0) | (X.columns == "const")]
    return sm.Logit(sample[Y].to_numpy(), X).fit(disp=0, cov_type="cluster", cov_kwds={"groups": sample["cik"].to_numpy()})


if a.final:
    te_y_ = te[Y].to_numpy()
    out["H4_primary"] = clustered_bootstrap_auc_diff(te_y_, preds["A_controls"], preds["B_controls_csi_equal"], te["cik"].to_numpy(), 2000, seed)
    out["H4_sensitivity"] = {
        k: clustered_bootstrap_auc_diff(te_y_, preds["A_controls"], preds[k], te["cik"].to_numpy(), 2000, seed)
        for k in ["B_controls_csi_pca", "B_controls_csi_nnlogit", "B_controls_csi_left_ecdf", "C_controls_components"]}
    out["H4_sensitivity"]["fixedC1_B_vs_A"] = clustered_bootstrap_auc_diff(te_y_, preds_fixed["A_controls"], preds_fixed["B_controls_csi_equal"],
                                                                          te["cik"].to_numpy(), 2000, seed)
    big = (te["deposits"] >= 1e9).to_numpy()
    out["H4_robustness_deposits_ge_1bn"] = clustered_bootstrap_auc_diff(te_y_[big], preds["A_controls"][big], preds["B_controls_csi_equal"][big],
                                                                        te["cik"].to_numpy()[big], 2000, seed) | {"n": int(big.sum()), "n_pos": int(te_y_[big].sum())}
    full = assoc_sample.copy()
    pp1 = Preprocessor(CONTROLS + ["xbrl_idiosyncratic_drop_rate", "xbrl_persistent_drop_rate", "xbrl_persistent_drop_rate_raw"]).fit(tr)
    m1 = assoc(full, ["xbrl_idiosyncratic_drop_rate"], pp1)
    b, se = m1.params["xbrl_idiosyncratic_drop_rate"], m1.bse["xbrl_idiosyncratic_drop_rate"]
    out["H1_primary"] = {"coef_per_train_sd": float(b), "se_clustered": float(se), "p_value": float(m1.pvalues["xbrl_idiosyncratic_drop_rate"]),
                         "odds_ratio_per_train_sd": float(np.exp(b)), "or_ci95": [float(np.exp(b - 1.96 * se)), float(np.exp(b + 1.96 * se))],
                         "n": int(m1.nobs), "n_firms": int(full["cik"].nunique()), "pseudo_r2": float(m1.prsquared)}
    out["H4_sensitivity"]["MLP_components_vs_MLP_controls"] = clustered_bootstrap_auc_diff(
        te_y_, preds["MLP_controls"], preds["MLP_controls_components"], te["cik"].to_numpy(), 2000, seed)
    out["H4_sensitivity"]["filing_lag_controls_B_vs_A"] = clustered_bootstrap_auc_diff(
        te_y_, preds["S_controls_filing_lag"], preds["S_controls_filing_lag_csi_equal"], te["cik"].to_numpy(), 2000, seed)
    m1b = assoc(full[full["deposits"] >= 1e9], ["xbrl_idiosyncratic_drop_rate"], pp1)
    out["H1_robustness_deposits_ge_1bn"] = {"odds_ratio_per_train_sd": float(np.exp(m1b.params["xbrl_idiosyncratic_drop_rate"])),
                                           "p_value": float(m1b.pvalues["xbrl_idiosyncratic_drop_rate"]), "n": int(m1b.nobs)}
    for label, pers in [("H5_primary", "xbrl_persistent_drop_rate"), ("H5_sensitivity_v1_raw_persistence", "xbrl_persistent_drop_rate_raw")]:
        sub = full[full[pers].notna()]
        m5 = assoc(sub, ["xbrl_idiosyncratic_drop_rate", pers], pp1)
        w = m5.t_test(f"{pers} - xbrl_idiosyncratic_drop_rate = 0")
        out[label] = {"persistence_definition": pers, "coef_persistent": float(m5.params[pers]), "p_persistent": float(m5.pvalues[pers]),
                      "coef_new_idiosyncratic": float(m5.params["xbrl_idiosyncratic_drop_rate"]),
                      "p_new_idiosyncratic": float(m5.pvalues["xbrl_idiosyncratic_drop_rate"]),
                      "diff_persistent_minus_new": float(np.asarray(w.effect).ravel()[0]), "p_value_diff": float(np.asarray(w.pvalue).ravel()[0]),
                      "scale_note": "coefficients are log-odds per TRAINING SD of each exposure (SD on observed values)",
                      "coef_persistent_per_pp": float(m5.params[pers] / (pp1.sd[pers] * 100)),
                      "coef_new_per_pp": float(m5.params["xbrl_idiosyncratic_drop_rate"] / (pp1.sd["xbrl_idiosyncratic_drop_rate"] * 100)),
                      "train_sd_persistent": float(pp1.sd[pers]), "train_sd_new": float(pp1.sd["xbrl_idiosyncratic_drop_rate"]),
                      "n": int(m5.nobs)}
    fam = {"H1": out["H1_primary"]["p_value"], "H4": out["H4_primary"]["p_value"], "H5": out["H5_primary"]["p_value_diff"]}
    order, holm, running = sorted(fam, key=fam.get), {}, 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * fam[k]))
        holm[k] = running
    out["holm_adjusted_p"] = holm
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
    for nm, lab in [("A_controls", "Controls only"), ("B_controls_csi_equal", "Controls + CSI-numeric"),
                    ("GBM_controls_components", "GBM + components"), ("MLP_controls_components", "MLP + components")]:
        fpr, tpr, _ = roc_curve(te[Y], preds[nm])
        ax[0].plot(fpr, tpr, label=f"{lab} (AUC {metrics(te[Y], preds[nm])['roc_auc']:.3f})")
    ax[0].plot([0, 1], [0, 1], "k:", lw=0.8)
    ax[0].set(xlabel="False positive rate", ylabel="True positive rate", title=f"Test ROC ({Y}, v3)")
    ax[0].legend(fontsize=7)
    for nm, lab in [("A_controls", "Controls only"), ("B_controls_csi_equal", "Controls + CSI")]:
        rt = reliability_table(te[Y], preds[nm], n_bins=8)
        ax[1].plot(rt["mean_pred"], rt["obs_rate"], "o-", label=lab)
    lim = max(0.05, float(te[Y].mean()) * 3)
    ax[1].plot([0, lim], [0, lim], "k:", lw=0.8)
    ax[1].set(xlabel="Mean predicted probability", ylabel="Observed rate", title="Calibration (test)")
    ax[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / f"panel_roc_calibration_{Y}.png", dpi=150)
    plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.5))
pop.boxplot(column="csi_eq", by="fiscal_year", ax=ax, grid=False)
ax.set(title="CSI-numeric (equal weights, v3) by fiscal year", xlabel="Fiscal year", ylabel="CSI (0-100)")
plt.suptitle("")
fig.tight_layout()
fig.savefig(FIG / "panel_csi_by_year.png", dpi=150)
plt.close(fig)
(OUT / f"panel_results_{Y}_{tag}.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps({k: v for k, v in out.items() if k != "csi"}, indent=1, default=float))
register_experiment(
    exp_id=f"PANEL-{Y}-{tag}-v3", hypothesis="H1,H4,H5" if a.final else "development (no test data)",
    objective=f"Corrected (v3) association and incremental predictive value of XBRL omission measures for {Y}",
    dataset="P2 XBRL bank panel v3", model="L2 logit, HistGBM, PyTorch MLP, clustered logit",
    config={"splits": {"train": tr_y, "val": va_y, "test": te_y}, "controls": CONTROLS, "omission": OMISSION, "split_rule": "filing-date cutoffs with label maturity"},
    split="chronological", status="completed", results={"summary": summary, **{k: v for k, v in out.items() if k.startswith(("H", "holm"))}},
    artefacts=[f"results/panel/model_comparison_{Y}_{tag}.csv", f"results/panel/panel_results_{Y}_{tag}.json"],
    limitations="Post-review corrected run (v1, v2 superseded). Net loss is a coarse distress proxy; few failures.",
    seed=seed, runtime_s=round(time.time() - t0, 1))
print(f"done in {time.time()-t0:.0f}s")
