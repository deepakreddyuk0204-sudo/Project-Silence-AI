# Changelog

## [1.0.0] - 2026-12-14 (final package)
### Added
- Consolidated final report `final/SILENCE_AI_Final_Report.md` with a self-contained HTML edition
  (`scripts/build_final_report.py`, `make final-report`); release archive built from git into `dist/`.
- European (ESEF) extension feasibility note.
### Changed
- Author named (Deepak Reddy) in README, citation file (version 1.0.0), paper, final report, web app and portfolio;
  AI assistance described in one short statement, with full details kept in `docs/AI_ASSISTANCE_DISCLOSURE.md`.
- Portfolio republished privately; laboratory screenshot retaken.

## [0.4.0] - 2026-12-12 (session 3)
### Added
- Portfolio website generated from result files (`scripts/build_portfolio.py` → `portfolio/`): static,
  self-contained, interactive SVG charts, real application screenshots; not deployed.
- All 50 learning-handbook chapters written in the full template; PhD interview handbook extended to 150 questions.
### Changed
- Application screenshots retaken with v3 results at 1280×860.

## [0.3.0] - 2026-12-12 (session 2)
### Fixed (AI council round 2; results v3)
- Filing-date split boundaries with label maturity; H1/H5 on the full association sample; rolling-window
  prior-only peers; split-adjusted declared-dividend labels; stricter renames; extraction gating of peers and
  persistence; character-weighted relocation; annotation design weights and validation; API 503 handling;
  evidence provenance from run manifest; strict embedding-cache checks; annotation UI paging.
### Added
- Final project report, QA report, integrity audit, working paper draft with generated tables, learning
  materials, MLP baseline and filing-lag sensitivity, attrition audit categories.

## [0.2.0] - 2026-12-12 (session 1, after council round 1)
- v2 corrections: fiscal periods, NetIncomeLoss outcome, failure-window truncation, label-independent CSI,
  strict renames, relocation fix, API write protection, pinned embedding model.

## [0.1.0] - 2026-12-12 (session 1, AI-assisted)
### Added
- Repository, Python 3.13 environment (uv.lock), persistent project memory files.
- Logged literature search (93 searches), verification of 95 references, literature review, prior-art
  analysis, novelty assessment (contribution narrowed after finding Masson & Montariol 2020, Lyle et al.
  2023, Beatty et al. 2019).
- Frozen research protocol v1.0 (before any outcome computation).
- SEC EDGAR ingestion (cached, rate-limited, provenance), HTML parser, Risk Factors extraction (105/105).
- Corporate memory corpus, sentence embeddings, Semantic Omission Detector with abstention and peer
  context, lexical baselines.
- XBRL bank panel (674 registrants), rename and peer-common drop adjustment, FDIC failure links.
- Corporate Silence Index (text and numeric), temporal risk models (logit, GBM, PyTorch MLP),
  confirmatory tests H1/H4/H5 (not supported), SVB retrospective case study, semi-synthetic benchmark.
- Explainability engine, FastAPI backend, static web UI, blind annotation tool and frozen 400-item sample.
- Tests (unit + integration), Makefile, documentation, paper draft, learning materials, portfolio site.
