# SILENCE AI — Final Project Report (2026-12-14)

Author: Deepak Reddy (independent researcher). Not affiliated with or endorsed by any university; not peer
reviewed. The consolidated narrative report is `final/SILENCE_AI_Final_Report.md`; this file is the
requirement-by-requirement status record. All numbers below are read from generated outputs (`results/`,
`experiments/registry.jsonl`); none were typed by hand from memory.

## 1. Executive summary
SILENCE AI asks whether AI can find what companies *stop* disclosing, and whether such omissions predict
later financial trouble beyond financial ratios. A complete, tested pipeline was built on real SEC data:
105 10-K filings of 9 US banking organisations (text) and the XBRL data of 674 bank registrants (numbers).
After two rounds of independent AI-based review that uncovered and corrected implementation errors, the
pre-registered confirmatory hypotheses about prediction (H1, H4, H5) are **not supported**: firm-specific
XBRL omissions show no association with next-year losses or failures (OR per SD 1.05, 95% CI 0.86–1.29)
and a Corporate Silence Index adds no out-of-sample predictive value (ΔAUC +0.002, p = 0.70). Detection
accuracy against human judgement (H2, H3, H6) is **not yet evaluated**: a frozen 400-item annotation
sample awaits the researcher. The main contributions are an explainable, abstaining omission taxonomy
across text and XBRL, an adjusted XBRL discontinuation measure, and a transparent negative result.

## 2. Final project status
| Requirement (brief §32) | Status |
|---|---|
| Novelty assessment / literature review / research gap | partial — 95 verified references; Google Scholar, SSRN, IEEE, ACM, patent databases not searched systematically |
| Research protocol | done (frozen; errata and PROTOCOL-CHANGE-1…16 recorded) |
| Real-world data pipeline, dataset, provenance registry | done (2,709 provenance records, SHA-256 verified) |
| Annotation framework | done; **0 human annotations** (researcher task) |
| Corporate Memory, Semantic Omission Detector, Peer Intelligence, CSI, Temporal Risk, Explainability | done (v3) |
| Trained/evaluated models, baselines, experiments, ablations, statistics | done for the panel; detection metrics not evaluated |
| Case studies | SVB retrospective done; First Republic not possible (FDIC filer) |
| Backend, frontend, API | done (static frontend — Node.js unavailable) |
| Reproducibility scripts, tests, security review | done (54 tests; pip-audit clean) |
| Academic manuscript | partial — working-paper draft `paper/main.tex` (not compiled: no LaTeX) |
| Learning handbook, mathematics handbook, code walkthrough, PhD handbook | done for current scope — 50 chapters; 150 interview questions (see §23) |
| AI assistance declaration | done |
| GitHub-ready repository | done locally (not published) |
| Portfolio website | built locally from result files (`portfolio/`); not deployed |
| Final integrity audit | done (`docs/RESEARCH_INTEGRITY_AUDIT.md`) |

## 3. Research originality assessment
Detecting omitted or removed risk factors is established (Masson & Montariol 2020; Lyle, Riedl & Siano
2023; Beatty, Cheng & Zhang 2019). SILENCE AI's contributions are classified in
`research/novelty_assessment.md`: incremental extensions (abstaining 8-class taxonomy, relocation search
across the whole filing, peer-common context), one potentially novel component with unverified
originality (XBRL concept discontinuation adjusted for value-continuity renames and filing-time peer
waves), and a methodological contribution (pre-registered test with reported negative results). The
project does not claim to be the first omission detector.

## 4. Implemented architecture
SEC EDGAR ingestion (cached, ≤ 4 req/s, provenance) → HTML block parser → Risk Factors locator (10-K
and Exhibit 13) → corpus of units and sentences → frozen MiniLM embeddings (revision pinned) →
Semantic Omission Detector + keyword/Jaccard/TF-IDF/BM25 baselines → rolling-window peer context →
XBRL concept sets, strict renames, peer-common drops → CSI (training-percentile components, coverage,
abstention) → temporal risk models (logit, gradient boosting, PyTorch MLP) → evidence cards → FastAPI +
static web UI + blind annotation tool. Details: `README.md`, `docs/CSI_METHODOLOGY.md`.

## 5–8. Dataset coverage, sources, counts
- Official sources: SEC EDGAR submissions API, filing indexes, Archives, XBRL company facts and frames
  (https://www.sec.gov/edgar, https://data.sec.gov/); FDIC BankFind Suite API (https://api.fdic.gov/banks).
- Pilot companies: **9** (JPMorgan Chase, Bank of America, Citigroup, Wells Fargo, Goldman Sachs, Morgan
  Stanley, U.S. Bancorp, PNC, SVB Financial Group). First Republic Bank excluded (filed with the FDIC).
- Pilot filings: **105** original 10-Ks FY2014–2025 (+24 Exhibit 13; 3 10-K/A recorded, not compared);
  14,649 Risk Factors units; 428,950 sentences; 13,218 unit comparisons across 96 consecutive pairs.
- Panel: 1,161 entities screened, **674** included; **6,284** 10-K firm-years; 3,837 eligible FY2015–2024;
  148,014 classified XBRL concept drops; FDIC failures 2014–2026: 63, of which 3 linked to SEC registrants
  (SVB Financial Group, Republic First Bancorp, First NBC Bank Holding).

## 9. Annotation count
Human annotations: **0**. Frozen sample: 400 items (100 development / 300 held-out), blind to detector
outputs. No AI-generated labels are stored as annotations.

## 10. Trained models
| Model | Training | Data |
|---|---|---|
| all-MiniLM-L6-v2 sentence encoder | none (pretrained, frozen; revision 1110a243…) | — |
| TF-IDF vectoriser | IDF fitted on FY ≤ 2019 pilot sentences | pilot |
| L2 logistic regressions (15 specifications) | fitted on training split; C chosen on validation | panel |
| HistGradientBoosting (2) | fitted on training split; depth/learning rate chosen on validation | panel |
| PyTorch MLP (controls; controls + components), 16-8 hidden units, 353 / 417 parameters | random initialisation, AdamW, early stopping on validation | panel |
Weights/configs: `models/` (small files); seeds in `configs/default.yaml`.

## 11–13. Experimental results, statistics, hypotheses (v3, current)
Splits (filing-date boundaries with label maturity): train = filed and labelled before 2021-01-01
(1,441 firm-years, 49 events); validation = filed 2021–2022, labelled before 2023 (332, 4 events);
test = filed from 2023-01-01, FY ≤ 2024 (928, 67 events). Association sample for H1/H5: 3,364.

| Hypothesis | Test | Result | Verdict |
|---|---|---|---|
| H1 | clustered logit, year FE, controls | OR/train-SD 1.05 (0.86–1.29), p = 0.61; ≥ $1bn deposits: p = 0.81 | not supported |
| H4 | test ROC-AUC, controls vs controls + CSI, firm-clustered bootstrap | 0.851 → 0.853; ΔAUC +0.002 (−0.008, 0.012), p = 0.70; all weighting/fixed-C/filing-lag sensitivities null | not supported |
| H5 | Wald test persistent − new idiosyncratic drops | β 0.162 vs 0.114, difference p = 0.75 | not supported |
| H2, H3, H6 | human-labelled detection metrics, McNemar | code ready; no labels | not evaluated |
| H7 | text + numeric detection vs either | not testable with unit-level labels | not evaluated |
Holm–Bonferroni over H1, H4, H5: adjusted p = 1.0 for all. Secondary outcome (dividend cut, split-adjusted;
9 test events): H1 p = 0.27, H4 p = 0.19. Alternative net-income concepts: null.

Exploratory: the PyTorch MLP with omission components beat an MLP on controls only (ΔAUC +0.048, p =
0.001), but both were below logistic regression on controls alone (0.826 and 0.777 vs 0.851); this reflects
MLP instability with ~50 training events, not incremental value. Semi-synthetic benchmark (mechanically
deleted real paragraphs): strict recall on deleted units SOD 0.061, keyword 0.133, Jaccard 0.894, TF-IDF
0.944, BM25 0.794; SOD relocation detection 0.922.

## 14. Scientific contributions
(1) An explainable, abstaining classification of what happened to each previously disclosed item, with
extraction failure and relocation kept apart from omission. (2) An adjusted XBRL concept-discontinuation
measure (renames by value continuity and name similarity; filing-time rolling peer waves). (3) A
pre-registered, chronologically split test showing no incremental predictive value for US bank adverse
outcomes. (4) Open, reproducible tooling and a frozen annotation design for future validation.

## 15. Negative findings
All confirmatory predictive hypotheses unsupported; secondary outcome null; SVB showed no distinctive
pre-failure omission signal (CSI rank 6 of 9 in FY2022; it *added* rate and liquidity risk language);
the semantic detector at frozen thresholds is conservative on mechanically deleted text.

## 16. Technical limitations
No human labels; single frozen general-purpose encoder (256-token limit); rule-based section extraction;
no NLI cross-encoder; static frontend; Docker and LaTeX not executed; peer adjustment for text uses 8 peers.

## 17. Research limitations
Hindsight-selected 9-bank pilot; current SIC codes; coarse outcome proxy (net loss); only 3 linked
failures; few validation events (4); observational associations only; results after two post-review
corrections were obtained with earlier results already seen (all versions preserved); incomplete
literature coverage. Full list: `docs/KNOWN_LIMITATIONS.md`.

## 18. Test outcomes
54 tests collected; **54 passed, 0 failed, 0 skipped** on 2026-12-12 (`make test`). Network tests:
none defined beyond markers. Dependency audit: pip-audit — no known vulnerabilities. See
`docs/QUALITY_ASSURANCE_REPORT.md`.

## 19. Computational resources
Apple M4 Pro (14 cores, 24 GB), macOS 27.2, Python 3.13, PyTorch 2.15 (MPS). Embedding 428,950 sentences:
~2.5 min (MPS). Detection over 96 pairs: ~25 s. Panel build: ~1.5 min (cached data). Panel experiments:
~2–4 min per outcome. Raw data 3.3 GB; interim 380 MB. No cloud resources or paid APIs used.

## 20. Author contribution and AI assistance
Deepak Reddy conceived the project, defined the research question and wrote the specification. The software,
data processing, analyses and first drafts of the documents were produced by an AI coding assistant under the
author's direction, and two rounds of independent AI-based review checked the work. Details:
`docs/AI_ASSISTANCE_DISCLOSURE.md`, `docs/CONTRIBUTION_STATEMENT.md`, `docs/AI_GENERATED_COMPONENTS.md`. The
author's own verified activities are recorded in `docs/RESEARCHER_ACTIVITY_LOG.md`.

## 21. Reproduction instructions
`make setup && make test && make reproduce` (≈1.5 h, ~4 GB); `make api` for the interface. Details:
`HOW_TO_RUN.md`, `QUICK_START.md`.

## 22. File inventory (tracked files)
`src/silence_ai/` 31 files (~2,300 Python lines) · `scripts/` 18 (~2,400) · `backend/` 2 · `frontend/` 5 ·
`tests/` 9 (54 tests) · `research/` 109 (protocol, literature, search logs) · `docs/` 17 · `results/` 63 ·
`data/metadata/` 7 manifests · `paper/`, `learning/` (see FINAL_DELIVERABLES.md) · root status files.

## 23. Unfinished tasks
Human annotation and evaluation (H2, H3, H6); researcher protocol sign-off and failure-link check;
systematic Google Scholar/SSRN/patent searches; full reading of closest prior art; compiled paper PDF;
researcher review of the portfolio site before any sharing or deployment; HTML editions of learning files;
historical SIC codes; taxonomy succession files for renames; NLI retention check;
React frontend and Docker execution (tooling absent).

## 24. Potential publication opportunities (after validation only)
Once human annotation exists and results are re-examined: accounting-information-systems or financial-NLP
venues that accept replication/negative results (e.g. workshop tracks on financial NLP such as FinNLP), or
a data/software paper. No submission without the researcher's review and approval.

## 25. Future research directions
Human-validated detection metrics and threshold calibration on the development split; NLI and
financial-domain encoders; paragraph-coherent matching; larger samples beyond banks; market-based
outcomes (returns, volatility, CDS) where licensed data allow; FDIC/FFIEC call-report linkage for bank
subsidiaries; survival analysis for rare failures; integration of earnings-call non-answers.
