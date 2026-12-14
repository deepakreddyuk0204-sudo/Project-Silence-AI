"""SILENCE AI research API (FastAPI).

Run:  make api    (or: .venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8000)
Docs: http://127.0.0.1:8000/docs (OpenAPI)

Design notes
* Read-only over generated research outputs, except POST /api/annotations which appends validated
  human labels to data/annotations/human_annotations.jsonl.
* Every statistic returned comes from files produced by the pipeline; when a file is missing the
  API returns an explicit empty state ("not available"), never placeholder numbers.
* Inputs are validated (typed path params, regex-checked IDs, bounded pagination). No request value
  is ever used to build a filesystem path. CORS is limited to localhost. Filing text is returned as
  data; the frontend renders it with textContent (no HTML injection).
"""

from __future__ import annotations

import json
import re
from typing import Literal

import numpy as np
import pandas as pd
import fcntl
import hmac
import os

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from silence_ai.evaluation.registry import load_registry
from silence_ai.explainability.evidence import ArtifactMissing, firm_year_explanation, model_version, unit_evidence
from silence_ai.utilities.config import ROOT, load_config, path
from silence_ai.utilities.io import append_jsonl, read_jsonl, utc_now

app = FastAPI(title="SILENCE AI Research API", version="0.1.0",
              description="Explainable detection of omissions in corporate financial disclosures (independent research prototype).")
ALLOWED_ORIGINS = {"http://127.0.0.1:8000", "http://localhost:8000"}
app.add_middleware(CORSMiddleware, allow_origins=sorted(ALLOWED_ORIGINS), allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-Annotation-Token"])
# Reject requests whose Host header is not local (defends against DNS-rebinding attacks on the local API).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

UNIT_ID = re.compile(r"^\d{1,10}_\d{10}-\d{2}-\d{6}:\d{1,2}:\d{1,6}$")
ITEM_ID = re.compile(r"^A1-\d{4}$")
PILOT = {19617: "JPMorgan Chase & Co.", 70858: "Bank of America Corporation", 831001: "Citigroup Inc.",
         72971: "Wells Fargo & Company", 886982: "The Goldman Sachs Group, Inc.", 895421: "Morgan Stanley",
         36104: "U.S. Bancorp", 713676: "The PNC Financial Services Group, Inc.", 719739: "SVB Financial Group"}
TICKER = {19617: "JPM", 70858: "BAC", 831001: "C", 72971: "WFC", 886982: "GS", 895421: "MS", 36104: "USB",
          713676: "PNC", 719739: "SIVB"}


def _clean(obj):
    """Make pandas/numpy values JSON-safe (NaN -> None)."""
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return None if (obj != obj) else float(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp,)):
        return obj.isoformat()
    return obj


def _records(df: pd.DataFrame) -> list[dict]:
    return _clean(df.replace({np.nan: None}).to_dict(orient="records"))


_FILE_CACHE: dict = {}


def _load(rel: str, reader) -> pd.DataFrame:
    """Read a pipeline output; cached per modification time; a missing file is never cached."""
    p = ROOT / rel
    if not p.exists():
        return pd.DataFrame()
    key = (rel, p.stat().st_mtime)
    if key not in _FILE_CACHE:
        _FILE_CACHE[key] = reader(p)
    return _FILE_CACHE[key]


def _pq(rel: str) -> pd.DataFrame:
    return _load(rel, pd.read_parquet)


def _csv(rel: str) -> pd.DataFrame:
    return _load(rel, pd.read_csv)


def _json(rel: str):
    p = ROOT / rel
    return json.loads(p.read_text()) if p.exists() else None


def _need(df: pd.DataFrame, what: str) -> pd.DataFrame:
    """Return df or raise 503 with an explicit 'not available' message (never placeholder data)."""
    if df.empty:
        raise HTTPException(503, f"{what} not available: run the pipeline first (see HOW_TO_RUN.md)")
    return df


def _require_pilot(cik: int) -> None:
    if cik not in PILOT:
        raise HTTPException(404, f"CIK {cik} is not in the pilot sample (text analysis covers the 9 pilot registrants).")


@app.get("/api/health")
def health():
    return {"status": "ok", "time_utc": utc_now(), "model_version": model_version(),
            "data_available": {"corpus": (ROOT / "data/interim/corpus_pilot/filings.parquet").exists(),
                               "unit_comparisons": (ROOT / "data/processed/unit_comparisons_pilot.parquet").exists(),
                               "panel": (ROOT / "data/processed/panel_firm_years.parquet").exists()}}


@app.get("/api/companies")
def companies(sample: Literal["pilot", "panel"] = "pilot", limit: int = Query(50, ge=1, le=500),
              offset: int = Query(0, ge=0), q: str | None = Query(None, max_length=60)):
    if sample == "pilot":
        f = _pq("data/interim/corpus_pilot/filings.parquet")
        rows = []
        for cik, name in PILOT.items():
            g = f[f["cik"] == cik] if not f.empty else f
            rows.append({"cik": cik, "name": name, "ticker": TICKER[cik], "n_10k": len(g),
                         "first_fy": int(g["fiscal_year"].min()) if len(g) else None,
                         "last_fy": int(g["fiscal_year"].max()) if len(g) else None,
                         "status": "failed 2023-03-10 (bank receivership)" if cik == 719739 else "active filer"})
        df = pd.DataFrame(rows)
    else:
        u = _csv("data/metadata/panel_universe.csv")
        if u.empty:
            return {"total": 0, "items": [], "note": "panel not built"}
        df = u[u["included"]][["cik", "edgar_name", "sic", "years_with_deposits"]].rename(columns={"edgar_name": "name"})
    if q:
        df = df[df["name"].str.contains(re.escape(q), case=False, na=False)]
    return {"total": len(df), "items": _records(df.iloc[offset:offset + limit])}


@app.get("/api/companies/{cik}")
def company(cik: int):
    _require_pilot(cik)
    reg = _csv("data/metadata/company_registry.csv")
    r = reg[reg["cik"] == cik] if not reg.empty else reg
    return _clean({"cik": cik, "name": PILOT[cik], "ticker": TICKER[cik],
                   "registry": _records(r)[0] if len(r) else None})


@app.get("/api/companies/{cik}/filings")
def filings(cik: int):
    _require_pilot(cik)
    f = _need(_pq("data/interim/corpus_pilot/filings.parquet"), "corpus")
    fm = _need(_csv("data/metadata/filings_manifest.csv"), "filings manifest")
    g = f[f["cik"] == cik].merge(fm[["accession", "index_url", "acceptance_datetime"]], on="accession", how="left")
    cols = ["filing_id", "accession", "fiscal_year", "filing_date", "doc_types", "risk_found", "risk_chars", "risk_n_units",
            "risk_start_text", "risk_end_text", "extraction_ok", "index_url", "doc_sha256"]
    return {"items": _records(g[cols].sort_values("fiscal_year"))}


@app.get("/api/companies/{cik}/disclosures")
def disclosures(cik: int, fiscal_year: int = Query(..., ge=2000, le=2100), limit: int = Query(50, ge=1, le=500),
                offset: int = Query(0, ge=0)):
    _require_pilot(cik)
    u = _need(_pq("data/interim/corpus_pilot/units.parquet"), "units")
    g = u[(u["cik"] == cik) & (u["fiscal_year"] == fiscal_year)]
    return {"total": len(g), "items": _records(g.iloc[offset:offset + limit][["unit_id", "unit_type", "category", "headline", "text", "source_url"]])}


@app.get("/api/companies/{cik}/silence-index")
def silence_index(cik: int):
    csi = _pq("data/processed/pilot_csi.parquet")
    pcsi = _pq("data/processed/panel_csi.parquet")
    out = {"cik": cik, "csi_text": [], "csi_numeric": []}
    if not csi.empty and cik in PILOT:
        cols = ["fiscal_year", "csi", "csi_coverage", "omission_share", "semantic_discontinuity", "detail_reduction",
                "persistence", "peer_deviation", "xbrl_idiosyncratic_drop_rate"] + [c for c in csi.columns if c.startswith("contrib_")]
        out["csi_text"] = _records(csi[csi["cik"] == cik][cols].sort_values("fiscal_year"))
    if not pcsi.empty:
        out["csi_numeric"] = _records(pcsi[pcsi["cik"] == cik][["fiscal_year", "csi_eq", "csi_coverage"]].sort_values("fiscal_year"))
    if csi.empty and pcsi.empty:
        raise HTTPException(503, "CSI outputs not available: run the pipeline first (see HOW_TO_RUN.md)")
    if not out["csi_text"] and not out["csi_numeric"]:
        raise HTTPException(404, "No CSI available for this CIK.")
    return out


@app.get("/api/companies/{cik}/omissions")
def omissions(cik: int, fiscal_year: int | None = Query(None, ge=2000, le=2100),
              label: str | None = Query(None, pattern=r"^[a-z_]{3,40}$"), limit: int = Query(100, ge=1, le=1000),
              offset: int = Query(0, ge=0)):
    _require_pilot(cik)
    uc = _need(_pq("data/processed/unit_comparisons_pilot.parquet"), "unit comparisons")
    g = uc[uc["cik"] == cik]
    if fiscal_year:
        g = g[g["cur_fy"] == fiscal_year]
    if label:
        g = g[g["label_sod"] == label]
    units = _need(_pq("data/interim/corpus_pilot/units.parquet"), "units")[["unit_id", "text"]]
    g = g.merge(units, on="unit_id", how="left")
    cols = ["unit_id", "prev_fy", "cur_fy", "unit_type", "category", "label_sod", "confidence_sod", "reason_sod",
            "frac_ret_cos", "mean_cos", "label_keyword", "label_tfidf", "text"]
    summary = g["label_sod"].value_counts().to_dict()
    return {"total": len(g), "label_counts": summary, "items": _records(g.iloc[offset:offset + limit][cols])}


@app.get("/api/evidence/{unit_id}")
def evidence(unit_id: str):
    if not UNIT_ID.match(unit_id):
        raise HTTPException(422, "Malformed unit_id")
    try:
        ev = unit_evidence(unit_id)
    except ArtifactMissing as exc:
        raise HTTPException(503, f"{exc} not available: run the pipeline first") from exc
    if ev is None:
        raise HTTPException(404, "Unit not found in comparisons")
    return _clean(ev)


@app.get("/api/companies/{cik}/evidence")
def company_evidence(cik: int, fiscal_year: int = Query(..., ge=2000, le=2100)):
    _require_pilot(cik)
    try:
        ex = firm_year_explanation(cik, fiscal_year)
    except ArtifactMissing as exc:
        raise HTTPException(503, f"{exc} not available: run the pipeline first") from exc
    if ex is None:
        raise HTTPException(404, "No CSI explanation for this company-year")
    return _clean(ex)


@app.get("/api/companies/{cik}/peer-comparison")
def peer_comparison(cik: int, fiscal_year: int = Query(..., ge=2000, le=2100)):
    _require_pilot(cik)
    csi = _need(_pq("data/processed/pilot_csi.parquet"), "pilot CSI")
    g = csi[csi["fiscal_year"] == fiscal_year][["bank", "cik", "csi", "omission_share", "semantic_discontinuity",
                                                "detail_reduction", "persistence", "xbrl_idiosyncratic_drop_rate",
                                                "n_potential_omission", "n_contextually_explained", "n_relocated"]]
    return {"fiscal_year": fiscal_year, "focal_cik": cik, "items": _records(g.sort_values("csi", ascending=False))}


@app.get("/api/research/experiments")
def experiments(limit: int = Query(100, ge=1, le=1000)):
    reg = load_registry()
    return {"total": len(reg), "items": _clean(reg[-limit:])}


@app.get("/api/research/metrics")
def research_metrics():
    return _clean({
        "panel_primary_y1": _json("results/panel/panel_results_y1_adverse_final.json"),
        "panel_secondary_y2": _json("results/panel/panel_results_y2_div_cut_final.json"),
        "panel_model_comparison_y1": _records(_csv("results/panel/model_comparison_y1_adverse_final.csv").drop(columns=["coefficients", "features"], errors="ignore")),
        "panel_model_comparison_y2": _records(_csv("results/panel/model_comparison_y2_div_cut_final.csv").drop(columns=["coefficients", "features"], errors="ignore")),
        "semisynthetic_benchmark": _records(_csv("results/semisynthetic/benchmark_results.csv")),
        "sod_threshold_sensitivity": _records(_csv("results/semisynthetic/sod_threshold_sensitivity.csv")),
        "annotation_evaluation": _json("results/annotation_evaluation.json"),
        "pilot_label_counts": _pq("data/processed/unit_comparisons_pilot.parquet")["label_sod"].value_counts().to_dict()
        if not _pq("data/processed/unit_comparisons_pilot.parquet").empty else {},
    })


@app.get("/api/research/models")
def research_models():
    cfg = load_config()
    mlp_cfg = _json("models/mlp_panel_y1_adverse/mlp_config.json")
    return _clean({"models": [
        {"name": "Sentence-Transformer bi-encoder", "id": cfg["detection"]["embedding_model"], "role": "semantic sentence matching",
         "training": "pretrained, frozen; inference only (no fine-tuning)"},
        {"name": "TF-IDF (uni+bigram)", "role": "lexical baseline", "training": "IDF fitted on FY<=2019 pilot sentences"},
        {"name": "BM25 / Jaccard / keyword", "role": "lexical baselines", "training": "no training"},
        {"name": "SOD rule classifier", "role": "omission classes + abstention", "training": "no training; frozen thresholds",
         "thresholds": cfg["detection"]["thresholds"]},
        {"name": "L2 logistic regression", "role": "P2 risk models (H4)", "training": "fitted on FY2015-2019; C chosen on FY2020-2021"},
        {"name": "HistGradientBoosting", "role": "exploratory risk model", "training": "fitted on FY2015-2019"},
        {"name": "Custom PyTorch MLP", "role": "exploratory risk model", "training": "random initialisation, early stopping on validation",
         "config": mlp_cfg},
    ], "model_version": model_version()})


@app.get("/api/data/provenance")
def provenance():
    fm = _csv("data/metadata/filings_manifest.csv")
    dm = _csv("data/metadata/documents_manifest.csv")
    prov_p = ROOT / "data/metadata/provenance.jsonl"
    prov_n = 0
    if prov_p.exists():
        with open(prov_p) as fh:
            prov_n = sum(1 for _ in fh)
    u = _csv("data/metadata/panel_universe.csv")
    return _clean({
        "sources": [{"name": "SEC EDGAR", "url": "https://www.sec.gov/edgar"}, {"name": "SEC data APIs", "url": "https://data.sec.gov/"},
                    {"name": "FDIC BankFind Suite API", "url": "https://api.fdic.gov/banks/docs/"}],
        "pilot_filings": int((~fm["is_amendment"]).sum()) if not fm.empty else 0,
        "pilot_amendments_recorded": int(fm["is_amendment"].sum()) if not fm.empty else 0,
        "pilot_documents": int((dm["doc_type"] != "XBRL-COMPANYFACTS").sum()) if not dm.empty else 0,
        "pilot_documents_bytes": int(dm["bytes"].sum()) if not dm.empty else 0,
        "provenance_records": prov_n,
        "panel_entities_screened": len(u), "panel_entities_included": int(u["included"].sum()) if not u.empty else 0,
        "filings": _records(fm[["cik", "company", "accession", "form", "fiscal_year", "filing_date", "index_url", "status"]]) if not fm.empty else [],
        "data_quality_report": "docs/DATA_VALIDATION_REPORT.md",
    })


# ---------------- annotation workflow (human labels only) ----------------
HUMAN_LABELS = {"unchanged", "rephrased", "renamed", "relocated", "reduced_detail", "legitimately_discontinued",
                "regulatory_or_standard_change", "potential_omission", "extraction_failure", "insufficient_evidence"}


class Annotation(BaseModel):
    item_id: str = Field(..., max_length=10)
    human_label: str
    human_confidence: int = Field(..., ge=1, le=3)
    evidence_location: str = Field("", max_length=300)
    alternative_explanation: str = Field("", max_length=1000)
    annotator_id: str = Field(..., min_length=1, max_length=20)
    notes: str = Field("", max_length=2000)

    @field_validator("item_id")
    @classmethod
    def _item(cls, v):
        if not ITEM_ID.match(v):
            raise ValueError("malformed item_id")
        return v

    @field_validator("human_label")
    @classmethod
    def _label(cls, v):
        if v not in HUMAN_LABELS:
            raise ValueError(f"label must be one of {sorted(HUMAN_LABELS)}")
        return v

    @field_validator("annotator_id")
    @classmethod
    def _annot(cls, v):
        if not re.fullmatch(r"[A-Za-z0-9_\-]+", v):
            raise ValueError("annotator_id: letters, digits, _ and - only")
        if re.search(r"claude|gpt|llm|\bai\b", v, re.IGNORECASE):
            raise ValueError("AI-generated labels must not be stored as human annotations")
        return v


@app.get("/api/annotations/items")
def annotation_items(split: Literal["dev", "heldout"] = "dev", limit: int = Query(20, ge=1, le=400), offset: int = Query(0, ge=0),
                     annotator_id: str | None = Query(None, pattern=r"^[A-Za-z0-9_\-]{1,20}$")):
    a = _csv("data/annotations/annotation_sample_v1.csv")
    if a.empty:
        return {"total": 0, "items": []}
    done = {r["item_id"] for r in read_jsonl(path("annotations") / "human_annotations.jsonl")
            if annotator_id is None or r.get("annotator_id") == annotator_id}  # per-annotator status
    g = a[a["split"] == split].copy()
    g["already_annotated"] = g["item_id"].isin(done)
    keep = [c for c in g.columns if not c.startswith("human_") and c not in ("annotator_id", "annotation_status")]
    return {"total": len(g), "annotated": int(g["already_annotated"].sum()), "items": _records(g.iloc[offset:offset + limit][keep])}


def _check_write_allowed(request: Request, token: str | None) -> None:
    """Annotation writes are OFF unless SILENCE_ENABLE_ANNOTATION=1 and a matching token is sent.

    The token (SILENCE_ANNOTATION_TOKEN, set by the researcher in .env) identifies the person running
    the local tool; requests from other web origins are refused.
    """
    if os.environ.get("SILENCE_ENABLE_ANNOTATION") != "1":
        raise HTTPException(403, "Annotation writes are disabled. Set SILENCE_ENABLE_ANNOTATION=1 and SILENCE_ANNOTATION_TOKEN in .env.")
    expected = os.environ.get("SILENCE_ANNOTATION_TOKEN", "")
    if len(expected) < 12 or not token or not hmac.compare_digest(token, expected):
        raise HTTPException(401, "Missing or invalid annotation token")
    origin = request.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        raise HTTPException(403, "Cross-origin annotation writes are not allowed")


@app.post("/api/annotations")
def post_annotation(a: Annotation, request: Request, x_annotation_token: str | None = Header(default=None)):
    _check_write_allowed(request, x_annotation_token)
    sample = _csv("data/annotations/annotation_sample_v1.csv")
    if sample.empty or a.item_id not in set(sample["item_id"]):
        raise HTTPException(404, "unknown item_id")
    p = path("annotations") / "human_annotations.jsonl"
    rec = {**a.model_dump(), "annotation_status": "annotated", "label_source": "human", "timestamp_utc": utc_now()}
    with open(p.with_suffix(".lock"), "w") as lock:  # serialise writers; append-only with revision history
        fcntl.flock(lock, fcntl.LOCK_EX)
        prior = [r for r in read_jsonl(p) if r.get("item_id") == a.item_id and r.get("annotator_id") == a.annotator_id]
        rec["revision"] = len(prior) + 1  # re-labelling creates a new revision; evaluation uses the latest
        append_jsonl(p, [rec])
    return {"stored": True, "item_id": a.item_id, "revision": rec["revision"]}


# ---------------- static frontend ----------------
FRONT = ROOT / "frontend"
if FRONT.exists():
    app.mount("/static", StaticFiles(directory=FRONT), name="static")

    @app.get("/")
    def index():
        return FileResponse(FRONT / "index.html")

    @app.get("/annotate.html")
    def annotate_page():
        return FileResponse(FRONT / "annotate.html")

    @app.get("/figures/{name}")
    def figure(name: str):
        if not re.fullmatch(r"[A-Za-z0-9_\-]+\.png", name):
            raise HTTPException(422, "bad figure name")
        p = path("results") / "figures" / name
        if not p.exists():
            raise HTTPException(404, "figure not found")
        return FileResponse(p)
