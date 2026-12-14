# SILENCE AI — reproducible command interface. Run `make help`.
PY := .venv/bin/python
.PHONY: help setup test test-unit pilot-data corpus embeddings detect panel-data panel experiments pilot-csi case-study benchmark annotation-sample evaluate-annotations portfolio final-report release api reproduce lit-search lit-verify clean-interim

help:
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-22s %s\n", $$1, $$2}'

setup: ## Create .venv (Python 3.13) and install locked dependencies
	uv venv --python 3.13 .venv && uv sync --extra dev

test: ## Run all tests (unit + integration; network tests skipped)
	$(PY) -m pytest -q

test-unit: ## Run unit tests only
	$(PY) -m pytest -q tests/unit

lit-search: ## Run the logged literature search (Crossref, Semantic Scholar, OpenAlex)
	$(PY) scripts/literature_search.py

lit-verify: ## Verify references against Crossref/arXiv
	$(PY) scripts/literature_search.py --verify research/screening/verify_list.csv

pilot-data: ## Download pilot 10-Ks (+Exhibit 13) and XBRL company facts from SEC EDGAR (resumable)
	$(PY) scripts/collect_filings.py

corpus: ## Parse filings, extract Risk Factors, build units and sentences
	$(PY) scripts/build_corpus.py

embeddings: ## Embed all sentences (frozen Sentence-Transformer; cached)
	$(PY) scripts/build_embeddings.py

detect: ## Run SOD + lexical baselines on consecutive filing pairs
	$(PY) scripts/run_detection.py

panel-data: ## Collect XBRL bank panel universe and company facts
	$(PY) scripts/collect_panel.py

panel: ## Build panel features, outcomes (needs panel-data and data/metadata/failure_links.csv)
	$(PY) scripts/build_panel.py

experiments: ## Panel experiments: development run, then final pre-registered evaluation (Y1 and Y2)
	$(PY) scripts/run_panel_experiments.py
	$(PY) scripts/run_panel_experiments.py --final
	$(PY) scripts/run_panel_experiments.py --final --outcome y2_div_cut

pilot-csi: ## Build pilot text features and CSI-text
	$(PY) scripts/build_pilot_csi.py

case-study: ## SVB retrospective case study
	$(PY) scripts/case_study_svb.py

benchmark: ## Semi-synthetic benchmark + threshold sensitivity (exploratory)
	$(PY) scripts/semisynthetic_benchmark.py
	$(PY) scripts/sod_threshold_sensitivity.py

annotation-sample: ## Freeze the annotation sample (refuses to overwrite)
	$(PY) scripts/build_annotation_sample.py

evaluate-annotations: ## Evaluate detectors against human labels (reports 'not evaluated' if none)
	$(PY) scripts/evaluate_annotations.py

portfolio: ## Rebuild the static portfolio site in portfolio/ from result files (local only)
	$(PY) scripts/build_portfolio.py

final-report: ## Rebuild the HTML edition of final/SILENCE_AI_Final_Report.md (self-contained)
	$(PY) scripts/build_final_report.py

RELEASE := SILENCE_AI_v1.0_2026-12-14
release: ## Zip the committed project into dist/ (code, docs, results; excludes working notes and study materials)
	mkdir -p dist
	git archive --format=zip --prefix=SILENCE_AI/ -o dist/$(RELEASE).zip HEAD  # exclusions: .gitattributes (export-ignore)
	@ls -lh dist/$(RELEASE).zip

api: ## Start API + web UI at http://127.0.0.1:8000
	.venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8000

reproduce: pilot-data corpus embeddings detect panel-data panel experiments pilot-csi case-study benchmark evaluate-annotations ## Full pipeline
	@echo "Reproduction complete. Compare results/ with the committed versions."

clean-interim: ## Remove regenerable interim data (keeps raw downloads)
	rm -rf data/interim/*
