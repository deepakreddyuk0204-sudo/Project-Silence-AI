"""Data-validation and leakage tests on the real pilot/panel outputs (skipped if absent)."""
import json

import numpy as np
import pandas as pd
import pytest

from silence_ai.utilities.config import ROOT, load_config
from silence_ai.utilities.io import sha256_file

META = ROOT / "data/metadata"
pytestmark = pytest.mark.skipif(not (META / "documents_manifest.csv").exists(), reason="data not collected")


def _require_pipeline_outputs(*rel_paths: str) -> None:
    """Skip when uncommitted pipeline artefacts are absent (fresh clone / CI checkout)."""
    missing = [p for p in rel_paths if not (ROOT / p).exists()]
    if missing:
        pytest.skip("pipeline outputs not present: " + ", ".join(missing))


def test_every_document_checksum_matches_manifest():
    d = pd.read_csv(META / "documents_manifest.csv").sample(frac=1.0, random_state=0).head(25)
    for r in d.itertuples():
        p = ROOT / r.local_path
        if not p.exists():
            pytest.skip("raw data not present on this machine")
        assert sha256_file(p) == r.sha256, r.local_path


def test_provenance_records_have_required_fields():
    rows = [json.loads(x) for x in open(META / "provenance.jsonl")][:500]
    for r in rows:
        for k in ("url", "sha256", "retrieved_utc", "local_path"):
            assert r.get(k), k
        assert r["url"].startswith("https://")


def test_no_duplicate_original_10k_per_fiscal_year():
    f = pd.read_csv(META / "filings_manifest.csv")
    o = f[~f["is_amendment"]]
    assert not o.duplicated(["cik", "fiscal_year"]).any()


def test_risk_factors_found_for_all_pilot_filings():
    _require_pipeline_outputs("data/interim/corpus_pilot/filings.parquet")
    f = pd.read_parquet(ROOT / "data/interim/corpus_pilot/filings.parquet")
    assert f["risk_found"].all()
    assert (f["risk_chars"] > 30_000).all()


def test_extraction_failure_never_labelled_omission():
    _require_pipeline_outputs("data/processed/unit_comparisons_pilot.parquet")
    u = pd.read_parquet(ROOT / "data/processed/unit_comparisons_pilot.parquet")
    bad = u[(~u["cur_extraction_ok"]) | (~u["prev_extraction_ok"])]
    assert (bad["label_sod"] == "extraction_failure").all()


def test_tfidf_fitted_only_on_training_years():
    reg = [json.loads(x) for x in open(ROOT / "experiments/registry.jsonl")]
    det = [r for r in reg if r["exp_id"].startswith("DET-pilot")][-1]
    assert det["config"]["tfidf_fit_years"] == f"<= {load_config()['splits']['train'][1]}"


def test_panel_outcomes_use_next_year_netincomeloss_only():
    _require_pipeline_outputs("data/processed/panel_firm_years.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    nxt = fy.set_index(["cik", "fiscal_year"])["net_income_strict"]
    s = fy[fy["y1_adverse"].notna() & ~fy["failure_within_window"]].sample(300, random_state=1)
    for r in s.itertuples():
        ni_next = nxt.get((r.cik, r.fiscal_year + 1), np.nan)
        assert not np.isnan(ni_next)
        assert r.y1_adverse == float(ni_next < 0)


def test_failure_window_truncated_at_next_filing():
    """A failure is attributed to at most one firm-year: the window ends at the next 10-K filing."""
    _require_pipeline_outputs("data/processed/panel_firm_years.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    f = fy[fy["failure_within_window"]]
    assert not f.duplicated("cik").any()
    svb = fy[fy["cik"] == 719739].set_index("fiscal_year")
    assert bool(svb.loc[2022, "failure_within_window"]) and not bool(svb.loc[2021, "failure_within_window"])


def test_label_observed_after_feature_filing():
    _require_pipeline_outputs("data/processed/panel_firm_years.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    # analysis sample only (FY2015-2024); catch-up filers that filed several years on one day exist
    # before 2015 (e.g. CIK 1070523 FY2012-2014 all filed 2015-05-15) and are outside the window
    s = fy[fy["y1_adverse"].notna() & fy["eligible"] & fy["fiscal_year"].between(2015, 2024)]
    assert (pd.to_datetime(s["label_observed_date"]) > pd.to_datetime(s["filed"])).all()


def test_peer_common_uses_only_prior_filings():
    """Rolling-window peers: the earliest eligible filing in the panel can have no peers at all, and no
    drop can have more peer reporters than eligible firms that filed in the prior 365 days."""
    _require_pipeline_outputs(
        "data/processed/panel_drops.parquet",
        "data/processed/panel_firm_years.parquet",
    )
    drops = pd.read_parquet(ROOT / "data/processed/panel_drops.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    el = fy[fy["eligible"]].sort_values("filed")
    first = el.iloc[0]
    d0 = drops[(drops["cik"] == first["cik"]) & (drops["fiscal_year"] == first["fiscal_year"])]
    assert (d0["peer_n_reporters_window"] == 0).all() and not d0["is_peer_common"].any()
    sample = drops.sample(300, random_state=3).merge(fy[["cik", "fiscal_year", "filed"]], on=["cik", "fiscal_year"])
    for r in sample.itertuples():
        window = el[(el["filed"] < r.filed) & (el["filed"] >= r.filed - pd.Timedelta(days=365)) & (el["cik"] != r.cik)]
        assert r.peer_n_reporters_window <= window["cik"].nunique()


def test_eligibility_point_in_time_deposits():
    _require_pipeline_outputs("data/processed/panel_firm_years.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    assert (fy.loc[fy["eligible"], "deposits"] > 0).all()


def test_features_do_not_depend_on_future_filings():
    """Recompute xbrl_drop_rate for a sample from concept sets of t-1 and t only."""
    _require_pipeline_outputs(
        "data/processed/panel_concepts.parquet",
        "data/processed/panel_firm_years.parquet",
    )
    c = pd.read_parquet(ROOT / "data/processed/panel_concepts.parquet")
    fy = pd.read_parquet(ROOT / "data/processed/panel_firm_years.parquet")
    sets = c.groupby(["cik", "fiscal_year"])["concept"].apply(set).to_dict()
    s = fy[fy["eligible"]].sample(100, random_state=2)
    for r in s.itertuples():
        s0, s1 = sets[(r.cik, r.fiscal_year - 1)], sets[(r.cik, r.fiscal_year)]
        assert abs(len(s0 - s1) / len(s0) - r.xbrl_drop_rate) < 1e-9


def test_annotation_sample_frozen_and_blind():
    a = pd.read_csv(ROOT / "data/annotations/annotation_sample_v1.csv")
    assert len(a) == 400 and set(a["split"]) == {"dev", "heldout"}
    assert not any(c.startswith("label_") for c in a.columns)  # predictions kept in a separate file
