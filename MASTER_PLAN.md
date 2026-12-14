# MASTER PLAN: SILENCE AI

Created 2026-12-12. Stage numbering follows the original project brief (Section 30).
Status values: `done`, `partial`, `in progress`, `not started`, `blocked`.
The live status of each stage is in `PROJECT_STATUS.md`; this file holds the plan and its rationale.

## Strategy

1. **Small, valid, end-to-end pilot first** (9 SEC-registered US banking organisations,
   10-K filings FY2014 to latest available), then scale.
2. **Two omission modalities**: (a) textual: Item 1A Risk Factors paragraphs compared against
   the *entire* next filing (main document plus Exhibit 13 where the annual report is
   incorporated by reference); (b) numerical: XBRL `us-gaap` concepts reported in one 10-K and
   absent from the next.
3. **Context before suspicion**: every candidate omission passes through relocation search,
   peer comparison (is the whole industry dropping it?), taxonomy/regulatory-change checks and
   extraction-quality checks before it can be labelled `potential_omission`.
4. **Honest evaluation**: detection quality needs human labels; until the researcher
   annotates the frozen evaluation sample, detection metrics are reported only on a clearly
   labelled semi-synthetic mechanical-perturbation benchmark built from real text.
5. **Risk association** is tested on a larger, point-in-time bank panel built from SEC XBRL
   data, with outcomes defined before analysis and chronological splits.

## Stages

| # | Stage | Main outputs |
|---|-------|--------------|
| 0 | Environment and repository | `pyproject.toml`, `uv.lock`, folder layout, memory files |
| 1 | Novelty and literature investigation | `research/*.md`, `literature_matrix.csv`, `references.bib` |
| 2 | Research protocol and contribution | `research/research_protocol.md` (frozen, dated) |
| 3 | Official data collection | `src/silence_ai/ingestion/`, provenance registry |
| 4 | Pilot dataset construction and validation | `data/metadata/*`, `docs/DATA_VALIDATION_REPORT.md` |
| 5 | Corporate memory and document comparison | `src/silence_ai/corporate_memory/`, DuckDB store |
| 6 | Annotation methodology | `docs/ANNOTATION_GUIDE.md`, annotation sample + tool |
| 7 | Baseline omission detectors | keyword, Jaccard, TF-IDF, BM25 |
| 8 | Semantic / advanced detectors | Sentence-Transformer bi-encoder, NLI cross-encoder check |
| 9 | Corporate Silence Index | `src/silence_ai/silence_index/`, `docs/CSI_METHODOLOGY.md` |
| 10 | Financial risk prediction | panel, outcome labels, logistic / GBM / PyTorch MLP |
| 11 | Scientific experiments | `experiments/registry.jsonl`, `results/` |
| 12 | Ablation and robustness | ablation tables |
| 13 | Explainability | evidence cards, coefficient/SHAP-style attributions |
| 14 | Backend | FastAPI app in `backend/` |
| 15 | Frontend | static no-build UI in `frontend/` (Node.js unavailable) |
| 16 | Testing | `tests/`, `docs/QUALITY_ASSURANCE_REPORT.md` |
| 17 | Documentation and paper | `paper/main.tex`, `docs/` |
| 18 | Learning handbooks | `learning/` |
| 19 | GitHub portfolio and website | `README.md`, `.github/`, `portfolio/` |
| 20 | Integrity and software audit | `docs/RESEARCH_INTEGRITY_AUDIT.md` |
| 21 | Final package | `FINAL_PROJECT_REPORT.md` etc. |

## Execution profiles

`configs/profiles.yaml`: `lightweight` (2 banks, 3 years, CPU, small model), `standard`
(pilot, MPS), `expanded` (bank panel; cloud-scale settings documented, not run without approval).
