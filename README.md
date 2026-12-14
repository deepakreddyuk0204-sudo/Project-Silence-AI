# SILENCE AI

**Semantic Intelligence for Latent Evidence and Non-disclosure in Corporate Environments**

An independent research prototype by **Deepak Reddy** that investigates what US banking organisations
*stop* disclosing in their annual reports (Form 10-K Risk Factors and XBRL financial data), separates
genuine omissions from rephrasing, relocation, renaming, regulatory change and extraction failure, and
tests whether unusual omissions carry information about later financial difficulty. Detector outputs are
candidate classifications, not yet validated against human judgement; an industry-wide removal is evidence of
a common cause, not proof of a legitimate one.

> Status (2026-12-12): working pipeline on real SEC data; **confirmatory predictive hypotheses not
> supported**; detection accuracy **not yet evaluated** (awaiting human annotation). Not peer reviewed.
> Not affiliated with any university. The software, analyses and document drafts were produced by an AI coding
> assistant under the author's direction — see the [AI assistance disclosure](docs/AI_ASSISTANCE_DISCLOSURE.md).
> Consolidated final report: [final/SILENCE_AI_Final_Report.md](final/SILENCE_AI_Final_Report.md).

![Research dashboard](docs/screenshots/dashboard.jpg)

## Research question
Can AI identify meaningful omissions in corporate financial disclosures, and do these omissions provide
incremental predictive value for future financial risk beyond conventional financial indicators?

## What the system does
```
SEC EDGAR (10-K + Exhibit 13, XBRL company facts)      FDIC BankFind API (failures)
        │  cached, rate-limited, SHA-256 provenance            │
        ▼                                                      ▼
HTML → blocks → Risk Factors section (105/105 found)     outcome labels (next-year loss / failure)
        ▼
Corporate Memory: units, sentences, frozen MiniLM embeddings
        ▼
Semantic Omission Detector  ──  lexical baselines (keyword, Jaccard, TF-IDF, BM25)
  8 classes + abstention: unchanged · rephrased · relocated · reduced detail · potential omission ·
  contextually explained (peer-common) · insufficient evidence · extraction failure
        ▼                                   ▼
XBRL concept drops: renamed (value continuity) · peer-common (leave-one-out) · idiosyncratic
        ▼
Corporate Silence Index (0–100; training-period percentiles; coverage & abstention)
        ▼
Temporal risk models (chronological splits)  ·  Explainable evidence cards  ·  FastAPI + web UI
```

## Key results (v3, after two rounds of independent review; all from `results/`)
Two rounds of independent AI-based review found implementation errors in earlier versions (v1, v2:
fiscal-period mapping, outcome definition, split chronology, peer look-ahead, spurious renames,
split-distorted dividend labels). They were corrected; superseded results are kept. Current v3 results:

| Question | Result |
|----------|--------|
| H1: firm-specific XBRL omissions associated with next-year net loss/failure (3,364 firm-years) | **Not supported**: OR per training-SD 1.05 (95% CI 0.86–1.29), p = 0.61 |
| H4: CSI adds out-of-sample predictive value (test: filings 2023+, 928 firm-years, 67 events) | **Not supported**: ΔAUC +0.002 (−0.008, 0.012), p = 0.70 |
| H5: persistent > new omissions | **Not supported** (difference p = 0.75) |
| Secondary outcome (dividend cut, split-adjusted) | **Not supported** (H1 p = 0.27; H4 p = 0.19; 9 test events); the v2 "signal" was a labelling artefact |
| H2, H3, H6: detection quality vs human labels | **Not evaluated** (400-item frozen sample awaits annotation); H7 not testable with unit-level labels |
| Semi-synthetic deletion benchmark (exploratory) | Lexical detectors recover mechanically deleted text far better than the conservative semantic detector (strict recall 0.94 TF-IDF vs 0.06 SOD) |
| SVB retrospective case study | No distinctive omission signal before failure (CSI rank 6/9 in FY2022); SVB *added* rate/liquidity risk language |

## Prior art and positioning
Detecting omitted or removed risk factors is **not new** (Masson & Montariol 2020; Lyle, Riedl & Siano
2023; Beatty, Cheng & Zhang 2019). SILENCE AI's contribution is an incremental, explainable framework
that separates omissions from look-alikes across text and XBRL, plus an honest pre-registered test. See
[novelty assessment](research/novelty_assessment.md).

## Quick start
```bash
make setup     # Python 3.13 venv via uv, locked dependencies
make test      # 54 tests
make api       # web UI at http://127.0.0.1:8000 (requires pipeline outputs)
```
Full reproduction from SEC data: see [HOW_TO_RUN.md](HOW_TO_RUN.md) (`make reproduce`, ~1.5 h, ~4 GB).

## Technical stack
Python 3.13 · requests · lxml · pandas · PyArrow · scikit-learn · statsmodels · PyTorch (MPS) ·
sentence-transformers · FastAPI · vanilla JS/SVG frontend (no build step) · pytest · uv.

## Data sources
SEC EDGAR (https://www.sec.gov/edgar), SEC data APIs (https://data.sec.gov/), FDIC BankFind Suite API
(https://api.fdic.gov/banks/docs/). Raw documents are not committed; manifests with URLs and checksums are.

## Repository map
`src/silence_ai/` engines · `scripts/` pipeline · `backend/` API · `frontend/` UI · `tests/` ·
`research/` protocol & literature · `docs/` methodology, QA, security, integrity · `paper/` working paper ·
`learning/` handbooks · `portfolio/` showcase site · `results/` generated outputs.

## Limitations
Nine-bank pilot chosen with hindsight; few linked failures; coarse outcome proxy; no human ground truth;
one frozen embedding model; incomplete literature coverage. Full list: [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Citation and licence
See [CITATION.cff](CITATION.cff). Code: MIT. Third-party data/model licences listed in [LICENSE](LICENSE).
