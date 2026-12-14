"""API tests (run against the real generated outputs; skipped if the pipeline has not been run)."""
import pytest
from fastapi.testclient import TestClient

from silence_ai.utilities.config import ROOT

pytestmark = pytest.mark.skipif(not (ROOT / "data/processed/unit_comparisons_pilot.parquet").exists(),
                                reason="pipeline outputs not present")


@pytest.fixture(scope="module")
def client():
    from backend.app import app
    return TestClient(app)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_companies_and_pagination(client):
    r = client.get("/api/companies?limit=3&offset=0")
    assert r.status_code == 200 and r.json()["total"] == 9 and len(r.json()["items"]) == 3
    assert client.get("/api/companies?limit=100000").status_code == 422


def test_non_pilot_and_malformed_inputs(client):
    assert client.get("/api/companies/1/filings").status_code == 404
    assert client.get("/api/companies/abc/filings").status_code == 422
    assert client.get("/api/evidence/not-a-unit").status_code == 422
    assert client.get("/api/companies/719739/omissions?label=DROP%20TABLE").status_code == 422
    assert client.get("/figures/..%2F..%2Fetc%2Fpasswd").status_code in (404, 422)


def test_omissions_and_evidence_card_fields(client):
    r = client.get("/api/companies/719739/omissions?fiscal_year=2022&label=potential_omission").json()
    uid = r["items"][0]["unit_id"]
    ev = client.get(f"/api/evidence/{uid}").json()
    for k in ("cik", "earlier_text", "classification", "reason", "confidence", "alternative_explanations",
              "model_version", "limitations", "earlier_document_url", "sentence_evidence"):
        assert k in ev
    assert ev["earlier_document_url"].startswith("https://www.sec.gov/")


def test_metrics_come_from_files(client):
    m = client.get("/api/research/metrics").json()
    assert m["annotation_evaluation"] is None or m["annotation_evaluation"].get("status") in ("not evaluated", "evaluated")


def test_annotation_validation_rejects_ai_and_bad_labels(client):
    bad = {"item_id": "A1-0000", "human_label": "rephrased", "human_confidence": 3, "annotator_id": "claude"}
    assert client.post("/api/annotations", json=bad).status_code == 422
    bad2 = {"item_id": "A1-0000", "human_label": "nonsense", "human_confidence": 3, "annotator_id": "R1"}
    assert client.post("/api/annotations", json=bad2).status_code == 422
    bad3 = {"item_id": "../x", "human_label": "rephrased", "human_confidence": 3, "annotator_id": "R1"}
    assert client.post("/api/annotations", json=bad3).status_code == 422


def test_annotation_writes_disabled_by_default(client, monkeypatch):
    monkeypatch.delenv("SILENCE_ENABLE_ANNOTATION", raising=False)
    ok = {"item_id": "A1-0000", "human_label": "rephrased", "human_confidence": 3, "annotator_id": "R1"}
    assert client.post("/api/annotations", json=ok).status_code == 403


def test_annotation_requires_token_when_enabled(client, monkeypatch):
    monkeypatch.setenv("SILENCE_ENABLE_ANNOTATION", "1")
    monkeypatch.setenv("SILENCE_ANNOTATION_TOKEN", "correct-horse-battery")
    ok = {"item_id": "A1-0000", "human_label": "rephrased", "human_confidence": 3, "annotator_id": "R1"}
    assert client.post("/api/annotations", json=ok, headers={"X-Annotation-Token": "wrong-token-123"}).status_code == 401
    assert client.post("/api/annotations", json=ok, headers={"X-Annotation-Token": "correct-horse-battery",
                                                              "Origin": "https://evil.example"}).status_code == 403


def test_untrusted_host_rejected(client):
    assert client.get("/api/health", headers={"Host": "attacker.example"}).status_code == 400


def test_missing_artifacts_return_503(client, monkeypatch):
    import pandas as pd

    import silence_ai.explainability.evidence as ev
    empty = {k: pd.DataFrame() for k in ("uc", "sm", "units", "filings", "csi", "drops", "sents", "docs")}
    monkeypatch.setattr(ev, "_tables", lambda: empty)
    r = client.get("/api/evidence/719739_0000719739-22-000023:0:390")
    assert r.status_code == 503
    assert client.get("/api/companies/719739/evidence?fiscal_year=2022").status_code == 503


def test_annotation_items_paginate_full_heldout(client):
    r = client.get("/api/annotations/items?split=heldout&limit=400").json()
    assert r["total"] == 300 and len(r["items"]) == 300
