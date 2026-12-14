# Quality Assurance Report (2026-12-12, end of session 2)

## Automated tests (executed)
Command: `make test` (= `.venv/bin/python -m pytest -q`). Result: **54 collected, 54 passed, 0 failed,
0 skipped.** No network tests are executed by default.

| Suite | Tests | Covers |
|---|---|---|
| `tests/unit/test_html_parser.py` | 6 | hidden content removal, page-split merge, table rows, bold headings, empty/malformed HTML, sentence splitter (synthetic fixtures) |
| `tests/unit/test_sections.py` | 4 | ToC skipping, run-in headings, missing section → extraction failure, Exhibit 13 |
| `tests/unit/test_lexical.py` | 5 | Jaccard, BM25, TF-IDF, keywords, empty inputs |
| `tests/unit/test_classifier.py` | 8 | SOD rules, abstention, extraction failure never omission, baselines, rolling-window peer context, failed peers excluded, ECDF ties, CSI abstention |
| `tests/unit/test_ingestion_safety.py` | 2 | non-SEC hosts, path traversal, CIK/accession validation |
| `tests/unit/test_xbrl.py` | 5 | strict renames, possible renames, materiality floor, reviewer false-rename regressions, fiscal year |
| `tests/integration/test_api.py` | 11 | endpoints, pagination, malformed input, annotation write protection (disabled/token/origin), untrusted Host, 503 on missing artefacts, held-out paging |
| `tests/integration/test_data_integrity.py` | 13 | SHA-256 of documents, provenance fields, duplicates, extraction coverage, extraction-failure gating, TF-IDF fit years, NetIncomeLoss-only labels, failure-window truncation, label after feature filing, prior-only peers, point-in-time eligibility, frozen blind annotation sample |

## Other checks (executed)
- Dependency audit: `uvx pip-audit` against the frozen lock export — no known vulnerabilities.
- Lint: `ruff check` — remaining warnings are stylistic (closure-in-loop, subprocess `check`), reviewed.
- Data-quality script: `scripts/data_quality_report.py` (see `docs/DATA_VALIDATION_REPORT.md`).
- Manual UI check in the built-in browser: home, dashboard, company, laboratory, explainability,
  evidence and annotation pages render with no console errors (session 1; laboratory re-checked with v2).
- Determinism: re-running detection after lint changes and after re-embedding reproduced identical labels.

## Not executed
Docker build/compose (Docker absent); LaTeX compilation (no TeX); React/Node tests (no Node); browser
accessibility audit tooling (none installed — colour contrast and keyboard focus were designed in CSS
but not measured); load/performance testing of the API.

## Defects found and fixed
Two AI review rounds found 39 issues (Codex 28, Gemini 9, Antigravity 13, with overlap); all accepted
issues were fixed and are listed in `docs/COUNCIL_REVIEW.md` with the corresponding DECISIONS entries.
