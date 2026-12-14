# SILENCE AI — Code Walkthrough

Read the files in this order. For each: what it does, the key functions, the design decision behind it,
and what to try. Line counts are approximate.

## 1. Configuration and utilities (`src/silence_ai/utilities/`)
- `config.py` — `load_config()` merges `configs/default.yaml`, the selected profile (`configs/profiles.yaml`,
  env `SILENCE_PROFILE`) and environment variables (`.env`). `path(key)` returns data folders.
  *Decision:* one source of truth for thresholds and splits, so changing a threshold is a visible config
  change (and recorded in the run manifest hash).
- `device.py` — `select_device("auto")` picks Apple MPS, then CUDA, else CPU.
- `io.py` — SHA-256 hashing, atomic writes (`.part` then rename: an interrupted download never leaves a
  half-file), JSON-lines append.

## 2. Ingestion (`src/silence_ai/ingestion/`)
- `sec_client.py` — `SECClient.fetch(url)`: rate limiter (≤ 4 req/s), declared User-Agent, retries with
  exponential back-off on 429/5xx/403, cache path derived from the URL by `url_to_cache_path` (rejects
  non-SEC hosts and `..`), provenance record per download. *Try:* fetch a submissions JSON twice and see the
  second call served from cache.
- `filings.py` — `get_submissions` (company metadata + all filings incl. older pages), `annual_reports`,
  `filing_index` (parses the `-index.htm` table to find document types such as EX-13),
  `documents_to_fetch` (primary 10-K + Exhibit 13).
- `xbrl.py` — `load_facts` (company facts → long table), `camel_tokens`, `detect_renames` (v3 strict rules:
  USD, identical period, |value| ≥ 100k, name similarity ≥ 0.60 or ≥ 0.50 with two periods; returns confirmed
  and possible renames). *Note:* `tenk_filings` / `filing_values` are legacy helpers; the pipeline uses
  `scripts/build_panel.py`, which takes fiscal periods from SEC `reportDate`.
- `fdic.py` — official BankFind API: `failures`, `institution` (holding-company names).

## 3. Preprocessing (`src/silence_ai/preprocessing/`)
- `html_parser.py` — `parse_html_blocks(raw)`: drops scripts/hidden XBRL headers, collapses source
  newlines (a session-1 bug treated them as paragraph breaks), marks table rows, treats long alphabetic
  table rows as narrative ("layout tables"), merges page-split paragraphs; `split_sentences` handles "U.S.",
  "N.A." etc.
- `sections.py` — `find_risk_factors(docs_blocks)`: start candidates (Item 1A / Risk Factors headings, run-in
  headings, not table-of-contents rows), end markers (Item 1B, Cybersecurity, Citigroup and U.S. Bancorp
  specific headings), longest valid span; `section_units` returns paragraphs and bold headlines with their
  category, skipping repeated page headers.

## 4. Corporate memory (`src/silence_ai/corporate_memory/corpus.py`)
`build_filing` turns one filing into a filing record (extraction-quality fields), Risk Factors units and all
narrative sentences of the whole filing (flagged `in_risk_section`). IDs encode the exact source block:
`<cik>_<accession>:<doc_index>:<block_idx>` — that is how evidence cards link back to SEC documents.

## 5. Detection (`src/silence_ai/semantic_detection/`)
- `embeddings.py` — `EmbeddingStore`: per-filing float16 caches keyed by model, pinned revision and text
  hash; `get` refuses caches built with another model revision.
- `lexical.py` — `tokenize`, `jaccard_best`, `TfidfModel`, `bm25_best`, `keywords`, `gram_set`.
- `matcher.py` — `consecutive_pairs`, `match_pair` → `match_to_target` (cosine to all later sentences, best
  inside and outside Risk Factors, lexical scores, keyword presence) and `aggregate_units` (character-
  weighted shares).
- `classifier.py` — `classify_semantic` (rules), `classify_baseline`, `apply_classifiers` (also gates every
  detector on extraction quality), `peer_context` (rolling 365-day peers, failed peers excluded; stores
  `label_sod_raw`).

## 6. Index and risk models
- `silence_index/csi.py` — `ECDF` (mid / left ties), `CorporateSilenceIndex` (fit on reference rows,
  `transform` gives CSI, coverage, per-component contributions), `pca_weights`.
- `temporal_risk/panel_models.py` — `CONTROLS`, `OMISSION`, `Preprocessor` (winsorise, impute, scale on
  observed values, missing indicators), `fit_l2_logit`, `metrics`, `clustered_bootstrap_auc_diff`,
  `nonneg_logit_weights`, `reliability_table`.
- `models/mlp.py` — `MLPConfig`, `train_mlp` (AdamW, BCE with positive weight, early stopping on validation),
  `predict_mlp`.

## 7. Explainability and API
- `explainability/evidence.py` — `unit_evidence` and `firm_year_explanation` build evidence cards (earlier
  text, each method's own best later sentence, location, URLs, reason, confidence, alternative explanations,
  model version from the run manifest, annotation status). `ArtifactMissing` → HTTP 503.
- `backend/app.py` — FastAPI endpoints (`/api/...`), Trusted-Host middleware, annotation write protection,
  mtime-keyed file cache, static frontend.
- `frontend/app.js` — router and pages; `el()` builds DOM with text nodes only (no HTML injection);
  `lineChart`/`barChart` draw SVG.

## 8. Pipeline scripts (`scripts/`) — run order
`collect_filings.py` → `build_corpus.py` → `build_embeddings.py` → `run_detection.py` →
`collect_panel.py` → `build_panel.py` → `run_panel_experiments.py` (dev, then `--final`) →
`build_pilot_csi.py` → `case_study_svb.py` → `semisynthetic_benchmark.py` → `sod_threshold_sensitivity.py`
→ `build_annotation_sample.py` (once; frozen) → `refresh_annotation_predictions.py` →
`evaluate_annotations.py`; literature: `literature_search.py`, `screen_literature.py`,
`build_literature_outputs.py`; reports: `data_quality_report.py`, `make_paper_tables.py`.

## 9. Tests (`tests/`)
Unit tests use small synthetic strings; integration tests run against real outputs and enforce the
integrity rules (checksums, no future information, extraction failures never omissions, API security).
Run `make test`; read one failing test message deliberately by changing a threshold in a copy.
