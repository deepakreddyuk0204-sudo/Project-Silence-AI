"""Unit tests for omission classification rules (SYNTHETIC aggregates)."""
import numpy as np
import pandas as pd

from silence_ai.semantic_detection.classifier import classify_baseline, classify_semantic, peer_context
from silence_ai.utilities.config import load_config

THR = load_config()["detection"]["thresholds"]


def row(**kw):
    base = {"frac_ret_cos": 0.0, "frac_exact": 0.0, "frac_ret_outside_risk": np.nan, "mean_cos": 0.3,
            "prev_extraction_ok": True, "cur_extraction_ok": True}
    base.update(kw)
    return pd.Series(base)


def test_unchanged_rephrased_relocated():
    assert classify_semantic(row(frac_ret_cos=1.0, frac_exact=1.0, frac_ret_outside_risk=0.0, mean_cos=0.99), THR)[0] == "unchanged"
    assert classify_semantic(row(frac_ret_cos=0.9, frac_exact=0.1, frac_ret_outside_risk=0.0, mean_cos=0.88), THR)[0] == "rephrased"
    assert classify_semantic(row(frac_ret_cos=0.9, frac_exact=0.9, frac_ret_outside_risk=1.0, mean_cos=0.95), THR)[0] == "relocated"


def test_reduced_omission_abstain():
    assert classify_semantic(row(frac_ret_cos=0.5, mean_cos=0.75), THR)[0] == "reduced_detail"
    assert classify_semantic(row(frac_ret_cos=0.0, mean_cos=0.40), THR)[0] == "potential_omission"
    assert classify_semantic(row(frac_ret_cos=0.0, mean_cos=THR["omission_semantic"]), THR)[0] == "insufficient_evidence"


def test_extraction_failure_never_omission():
    lab, _ = classify_semantic(row(frac_ret_cos=0.0, mean_cos=0.1, cur_extraction_ok=False), THR)
    assert lab == "extraction_failure"


def test_baseline_mapping():
    assert classify_baseline(0.9, 0.8, 0.3) == "retained"
    assert classify_baseline(0.5, 0.8, 0.3) == "reduced_detail"
    assert classify_baseline(0.1, 0.8, 0.3) == "potential_omission"
    assert classify_baseline(float("nan"), 0.8, 0.3) == "insufficient_evidence"


def test_peer_common_drop_relabels_with_rolling_window():
    e = np.array([1.0, 0.0])
    df = pd.DataFrame({"unit_id": ["a", "b", "c", "d"], "cik": [1, 2, 3, 4], "cur_fy": [2023] * 4,
                       "cur_filing_date": ["2023-03-01", "2023-02-01", "2023-02-02", "2022-01-15"],
                       "label_sod": ["potential_omission"] * 4, "reason_sod": ["x"] * 4})
    emb = {u: e for u in df["unit_id"]}
    out = peer_context(df, emb, THR).set_index("unit_id")
    assert out.loc["a", "label_sod"] == "contextually_explained"      # 3 earlier peers in window, all dropped
    assert out.loc["d", "label_sod"] == "potential_omission"          # no earlier peers -> unchanged
    assert (out["label_sod_raw"] == "potential_omission").all()


def test_peer_context_ignores_failed_peers_and_requires_dates():
    import pytest
    e = np.array([1.0, 0.0])
    df = pd.DataFrame({"unit_id": ["a", "b", "c"], "cik": [1, 2, 3], "cur_fy": [2023] * 3,
                       "cur_filing_date": ["2023-03-01", "2023-02-01", "2023-02-02"],
                       "label_sod": ["potential_omission", "potential_omission", "extraction_failure"], "reason_sod": ["x"] * 3})
    out = peer_context(df, {u: e for u in df["unit_id"]}, THR).set_index("unit_id")
    assert out.loc["a", "peer_n_banks_similar"] == 1 and out.loc["a", "label_sod"] == "potential_omission"
    with pytest.raises(ValueError):
        peer_context(df.drop(columns=["cur_filing_date"]), {u: e for u in df["unit_id"]}, THR)


def test_ecdf_tie_handling():
    import pandas as pd

    from silence_ai.silence_index.csi import ECDF
    tr = pd.Series([0, 0, 0, 0, 1, 2, 3, 4])
    assert abs(ECDF.fit(tr, "mid")(0.0) - 0.25) < 1e-9     # mid-rank of the 4 zeros
    assert ECDF.fit(tr, "left")(0.0) == 0.0                # strictly-below share
    assert ECDF.fit(tr, "left")(10.0) == 1.0


def test_csi_abstains_below_coverage():
    import numpy as np
    import pandas as pd

    from silence_ai.silence_index.csi import CorporateSilenceIndex
    tr = pd.DataFrame({"a": [0.1, 0.2, 0.3], "b": [1, 2, 3], "c": [5, 6, 7]})
    m = CorporateSilenceIndex(["a", "b", "c"]).fit(tr)
    out = m.transform(pd.DataFrame({"a": [0.2, np.nan], "b": [np.nan, np.nan], "c": [6, np.nan]}))
    assert not np.isnan(out["csi"].iloc[0]) and abs(out["csi_coverage"].iloc[0] - 2 / 3) < 1e-9
    assert np.isnan(out["csi"].iloc[1])                    # coverage 0 -> abstain, not 0 or 100
