"""Corporate Silence Index (CSI): an interpretable 0–100 index of unusual disclosure omission.

Definition (protocol §6.3)

    CSI(i,t) = 100 × Σ_k w_k · x_k(i,t),   w_k ≥ 0,  Σ_k w_k = 1

where x_k ∈ [0, 1] is the *training-period empirical CDF* of raw component k:
x_k(i,t) = F̂_k(raw_k(i,t)), F̂_k fitted only on firm-years in the training years.
A value of 0.9 therefore means "higher than 90 % of training firm-years" on that component.

Missing components: weights are renormalised over the available components, and
``csi_coverage`` (= Σ of nominal weights of available components) is reported. If coverage is
below ``min_coverage`` the CSI is set to NaN (abstention) rather than to an arbitrary value.
Confidence/coverage is reported separately from the index itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class ECDF:
    """Empirical CDF fitted on training values.

    ties="mid" (primary, as frozen): mid-rank percentile (#below + #below-or-equal) / 2n.
    ties="left" (sensitivity): share of training values strictly below x, so a value equal to the
    training minimum (e.g. zero omission) maps to 0.
    """

    values: np.ndarray
    ties: str = "mid"

    @classmethod
    def fit(cls, x: pd.Series, ties: str = "mid") -> ECDF:
        v = np.sort(pd.Series(x).dropna().to_numpy(dtype=float))
        if len(v) == 0:
            raise ValueError("cannot fit ECDF on empty data")
        if ties not in ("mid", "left"):
            raise ValueError("ties must be 'mid' or 'left'")
        return cls(v, ties)

    def __call__(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=float)
        lo = np.searchsorted(self.values, x, side="left")
        if self.ties == "left":
            out = lo / float(len(self.values))
        else:
            hi = np.searchsorted(self.values, x, side="right")
            out = (lo + hi) / (2.0 * len(self.values))
        return np.where(np.isnan(x), np.nan, out)


@dataclass
class CorporateSilenceIndex:
    components: list[str]
    weights: dict[str, float] | None = None       # None => equal weights
    min_coverage: float = 0.5
    cdfs: dict[str, ECDF] = field(default_factory=dict)
    weight_method: str = "equal"
    ties: str = "mid"

    def fit(self, train: pd.DataFrame) -> CorporateSilenceIndex:
        self.cdfs = {c: ECDF.fit(train[c], ties=self.ties) for c in self.components}
        if self.weights is None:
            self.weights = {c: 1.0 / len(self.components) for c in self.components}
        s = sum(max(w, 0.0) for w in self.weights.values())
        if s <= 0:
            raise ValueError("weights must have a positive sum")
        self.weights = {c: max(self.weights.get(c, 0.0), 0.0) / s for c in self.components}
        return self

    def normalised(self, df: pd.DataFrame) -> pd.DataFrame:
        return pd.DataFrame({f"x_{c}": self.cdfs[c](df[c].to_numpy()) for c in self.components}, index=df.index)

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        X = self.normalised(df)
        W = np.array([self.weights[c] for c in self.components])
        V = X.to_numpy()
        avail = ~np.isnan(V)
        cov = (avail * W).sum(1)
        num = np.nansum(V * W, axis=1)
        with np.errstate(invalid="ignore", divide="ignore"):
            csi = 100.0 * num / cov
        csi = np.where(cov >= self.min_coverage, csi, np.nan)
        out = X.copy()
        out["csi"] = csi
        out["csi_coverage"] = cov
        # per-component contribution in CSI points (sums to CSI when coverage = 1)
        for j, c in enumerate(self.components):
            out[f"contrib_{c}"] = np.where(avail[:, j] & (cov >= self.min_coverage), 100.0 * V[:, j] * W[j] / cov, np.nan)
        return out

    def describe(self) -> dict:
        return {"components": self.components, "weights": self.weights, "weight_method": self.weight_method, "ties": self.ties,
                "min_coverage": self.min_coverage,
                "train_quantiles": {c: np.quantile(self.cdfs[c].values, [0.1, 0.5, 0.9]).round(5).tolist()
                                    for c in self.components}}


def pca_weights(X_train_norm: pd.DataFrame) -> dict[str, float]:
    """First principal component loadings of the normalised training components, negatives clipped to 0."""
    Z = X_train_norm.dropna()
    Z = (Z - Z.mean()) / Z.std(ddof=0).replace(0, 1)
    vals, vecs = np.linalg.eigh(np.cov(Z.to_numpy().T))
    v = vecs[:, np.argmax(vals)]
    if v.sum() < 0:
        v = -v
    v = np.clip(v, 0, None)
    names = [c.removeprefix("x_") for c in X_train_norm.columns]
    return dict(zip(names, (v / v.sum()) if v.sum() > 0 else np.full(len(v), 1 / len(v))))
