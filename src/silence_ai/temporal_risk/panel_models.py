"""Temporal Risk Intelligence (TRI): models linking omission measures to later adverse outcomes.

Everything here follows protocol §9: chronological splits, all fitted transforms on the training
years only, model selection on validation years, a single evaluation on test years, firm-clustered
inference.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score, roc_curve

CONTROLS = ["ln_assets", "equity_to_assets", "roa", "loans_to_deposits", "loss_t", "asset_growth", "history_ge_2"]
OMISSION = ["xbrl_idiosyncratic_drop_rate", "xbrl_persistent_drop_rate", "xbrl_peer_deviation"]


@dataclass
class Preprocessor:
    """Winsorise (train 1st/99th pct), median-impute with missing indicators, standardise."""

    cols: list[str]
    lo: pd.Series | None = None
    hi: pd.Series | None = None
    med: pd.Series | None = None
    mu: pd.Series | None = None
    sd: pd.Series | None = None
    miss_cols: list[str] | None = None

    def fit(self, df: pd.DataFrame) -> Preprocessor:
        X = df[self.cols].astype(float)
        self.lo, self.hi = X.quantile(0.01), X.quantile(0.99)
        Xw = X.clip(self.lo, self.hi, axis=1)
        self.med = Xw.median()
        self.miss_cols = [c for c in self.cols if X[c].isna().any()]
        # v3: scale on observed values only (imputation would shrink the SD of sparse features)
        self.mu, self.sd = Xw.mean(skipna=True), Xw.std(ddof=0, skipna=True).replace(0, 1.0).fillna(1.0)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        X = df[self.cols].astype(float)
        Xw = X.clip(self.lo, self.hi, axis=1)
        Z = (Xw.fillna(self.med) - self.mu) / self.sd
        for c in self.miss_cols:
            Z[f"miss_{c}"] = X[c].isna().astype(float)
        return Z


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    y, p = np.asarray(y, float), np.asarray(p, float)
    out = {"n": len(y), "n_pos": int(y.sum()), "base_rate": float(y.mean()) if len(y) else np.nan}
    if len(np.unique(y)) < 2:
        out.update({"roc_auc": np.nan, "pr_auc": np.nan, "brier": float(brier_score_loss(y, p)) if len(y) else np.nan,
                    "recall_at_fpr10": np.nan})
        return out
    fpr, tpr, _ = roc_curve(y, p)
    out.update({"roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
                "brier": float(brier_score_loss(y, p)),
                "recall_at_fpr10": float(np.interp(0.10, fpr, tpr))})
    return out


def _l2_logit(C: float, seed: int) -> LogisticRegression:
    """L2 logistic regression with inverse regularisation strength C (sklearn >= 1.10 uses alpha = 1/C)."""
    import inspect

    if "alpha" in inspect.signature(LogisticRegression).parameters:
        return LogisticRegression(alpha=1.0 / C, max_iter=5000, random_state=seed)
    return LogisticRegression(C=C, max_iter=5000, random_state=seed)


def fit_l2_logit(Xtr, ytr, Xva, yva, grid=(0.001, 0.01, 0.1, 1.0, 10.0), seed: int = 0):
    """Choose C on validation ROC-AUC (ties -> stronger regularisation); return model fitted on train."""
    best = None
    for C in grid:
        m = _l2_logit(C, seed)
        m.fit(Xtr, ytr)
        auc = roc_auc_score(yva, m.predict_proba(Xva)[:, 1]) if len(np.unique(yva)) > 1 else np.nan
        if best is None or (not np.isnan(auc) and auc > best[1] + 1e-9):
            best = (C, auc, m)
    return best  # (C, val_auc, model)


def clustered_bootstrap_auc_diff(y, pa, pb, groups, n_boot: int = 2000, seed: int = 0) -> dict:
    """Firm-clustered paired bootstrap of ROC-AUC(B) − ROC-AUC(A)."""
    rng = np.random.default_rng(seed)
    y, pa, pb, groups = map(np.asarray, (y, pa, pb, groups))
    uniq = np.unique(groups)
    idx_by = {g: np.where(groups == g)[0] for g in uniq}
    diffs = []
    for _ in range(n_boot):
        samp = rng.choice(uniq, size=len(uniq), replace=True)
        ix = np.concatenate([idx_by[g] for g in samp])
        if len(np.unique(y[ix])) < 2:
            continue
        diffs.append(roc_auc_score(y[ix], pb[ix]) - roc_auc_score(y[ix], pa[ix]))
    d = np.array(diffs)
    obs = roc_auc_score(y, pb) - roc_auc_score(y, pa)
    p = 2 * min((d <= 0).mean(), (d >= 0).mean()) if len(d) else np.nan
    return {"auc_diff": float(obs), "ci_low": float(np.quantile(d, 0.025)), "ci_high": float(np.quantile(d, 0.975)),
            "p_value": float(min(p, 1.0)), "n_boot_effective": len(d)}


def nonneg_logit_weights(X: np.ndarray, y: np.ndarray, l2: float = 1e-3) -> np.ndarray:
    """Logistic regression with non-negative slope coefficients (L-BFGS-B), returned normalised to sum 1.

    Used only to *learn CSI weights* on training data (protocol §6.3, secondary weighting)."""
    n, k = X.shape

    def loss(w):
        b, beta = w[0], w[1:]
        z = b + X @ beta
        ll = np.logaddexp(0, z) - y * z
        return ll.mean() + l2 * (beta ** 2).sum()

    w0 = np.zeros(k + 1)
    bounds = [(None, None)] + [(0, None)] * k
    res = minimize(loss, w0, method="L-BFGS-B", bounds=bounds)
    beta = res.x[1:]
    return beta / beta.sum() if beta.sum() > 0 else np.full(k, 1.0 / k)


def reliability_table(y, p, n_bins: int = 10) -> pd.DataFrame:
    y, p = np.asarray(y, float), np.asarray(p, float)
    q = np.unique(np.quantile(p, np.linspace(0, 1, n_bins + 1)))
    b = np.clip(np.searchsorted(q, p, side="right") - 1, 0, len(q) - 2)
    return pd.DataFrame({"bin": b, "p": p, "y": y}).groupby("bin").agg(mean_pred=("p", "mean"), obs_rate=("y", "mean"),
                                                                       n=("y", "size")).reset_index()
