# RESEARCH LOG

Chronological log of research activity. Each entry: date, who (Claude / researcher), what,
evidence (file or command), outcome.

## 2026-12-12 (Claude, session 1)
- Stage 0: inspected environment. macOS 27.2.1, Apple M4 Pro (14 cores), 24 GB unified memory,
  723 GB free disk, system Python 3.15.2, uv 0.13.13, git 2.54. Node.js, Docker, LaTeX, pandoc
  absent. Created `.venv` with CPython 3.13.18; installed torch 2.15.0 (MPS available),
  sentence-transformers 6.3.0, transformers 5.27.1, scikit-learn 1.10.0, pandas 3.1.2,
  duckdb 2.0.1, fastapi 0.168.0, statsmodels 0.15.0 (see `uv.lock`).
- Probed external access: data.sec.gov 200 (generic UA), Crossref 200, Semantic Scholar 200,
  Hugging Face 200, FDIC 200, OpenAlex 429 (rate limited on first probe).

## 2026-12-12 (Claude, session 1 continued — summary of milestones)
- Literature search (93 searches), verification of 95 references; prior art found (Masson & Montariol 2020;
  Lyle, Riedl & Siano 2023; Beatty, Cheng & Zhang 2019) → contribution narrowed.
- Protocol frozen before outcomes; pilot (105 10-Ks) and panel (674 banks) collected; detection, CSI, panel
  experiments v1; SVB case study; semi-synthetic benchmark; web UI; annotation sample frozen.
- AI council round 1 (Codex REJECT; Gemini fallback APPROVE WITH FIXES) → v2 corrections.
- AI council round 2 (Codex REJECT; Antigravity REJECT) → accepted; partially applied before the usage limit.

## 2026-12-12 (Claude, session 2)
- Applied all round-2 fixes (v3): filing-date splits with label maturity; full association sample;
  rolling-window prior-only peers with eligibility first; split-adjusted declared-dividend labels (Y2
  positives 89 → 38); stricter renames (7.6% confirmed); history control; MLP baseline; text peer context and
  persistence gating; annotation design weights, schema, adjudication, McNemar; API 503/caching; run manifest.
- v3 results: H1/H4/H5 not supported; secondary null; SVB CSI rank 6/9.
- Wrote final report, QA report, integrity audit, working paper draft, learning materials.
- Corrected a rounding error in documents (H1 OR is 1.05 [0.86, 1.29], not 1.06 [0.86, 1.30]).

## 2026-12-12 (Claude, session 3)
- Retook UI screenshots with v3 results; built the portfolio site from result files (local only, not deployed).
- Wrote handbook chapters 1–50 in full and PhD questions 49–150; every project fact was checked against code,
  configs and result files. Corrections made while checking: the portfolio's passage count (13,218 compared,
  not the 14,649 extracted), the benchmark note (the semi-synthetic set has no reworded text, so lexical
  false-positive costs are unmeasured), the CSI component count (six in the pilot, three in the panel), and the
  definition of `contextually_explained` (peer-wide removal).

## 2026-12-14 (Claude, session 3, at the researcher's request)
- Feasibility check of a European (ESEF) extension: `research/european_extension_feasibility.md`. Exploratory
  scoping only — no data added to the project, protocol unchanged. Conclusion: detection on block-tagged IFRS risk
  notes is feasible from FY2022; replicating the US outcome tests is not credible (short history, almost no
  failures of listed EU banks). Coverage probe of filings.xbrl.org completed for 41 banks plus 6 LEI lookups (4
  rate-limited, not retried): good coverage for NL/ES/BE/AT/Nordic/IE/UK; German parents absent; gaps for IT/GR/PL/CZ.
  Corrected an unverified provider claim that Irish filings were absent.

## 2026-12-14 (final package, at the author's request)
- Named the author (Deepak Reddy) and reduced AI-assistance wording in front-facing files to one accurate
  statement; detailed disclosure records unchanged in docs/.
- Wrote the consolidated final report (US study, SVB case, European feasibility) with an HTML edition; every figure
  re-read from result files. Corrected two draft statements while checking (peer-context rule wording; SVB's added
  passages did not mention deposit funding).

