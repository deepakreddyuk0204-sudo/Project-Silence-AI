# How to Run SILENCE AI

Tested on macOS 27.2 (Apple M4 Pro, 24 GB), Python 3.13.18 via uv 0.13. Node.js, Docker and LaTeX are
not required.

## 1. Environment
```bash
cd "Project Silence AI"
make setup                 # uv venv --python 3.13 .venv && uv sync --extra dev
cp .env.example .env       # optional: set SEC_USER_AGENT to include your own contact (SEC policy)
make test
```

## 2. Full reproduction (real data; resumable; ~1.5 h, ~4 GB disk)
| Step | Command | Output |
|------|---------|--------|
| Pilot filings + XBRL facts | `make pilot-data` | `data/raw/sec/...`, `data/metadata/*manifest*.csv` |
| Parse, extract Risk Factors | `make corpus` | `data/interim/corpus_pilot/` |
| Sentence embeddings (MPS/CPU) | `make embeddings` | `data/interim/embeddings/` (~3 min on M4 Pro) |
| Omission detection | `make detect` | `data/processed/unit_comparisons_pilot.parquet` |
| Bank panel universe + facts | `make panel-data` | `data/metadata/panel_universe.csv` (~10 min) |
| Panel features + outcomes | `make panel` | `data/processed/panel_*.parquet` |
| Experiments (dev + final) | `make experiments` | `results/panel/`, `experiments/registry.jsonl` |
| Pilot CSI | `make pilot-csi` | `results/pilot/` |
| SVB case study | `make case-study` | `results/case_studies/svb/` |
| Semi-synthetic benchmark | `make benchmark` | `results/semisynthetic/` |
| Annotation evaluation | `make evaluate-annotations` | `results/annotation_evaluation.json` |
| Everything | `make reproduce` | all of the above |

Literature: `make lit-search`, `make lit-verify`, `python scripts/build_literature_outputs.py`.
Data quality: `python scripts/data_quality_report.py`.

## 3. Application
```bash
make api      # http://127.0.0.1:8000  (API docs: /docs)
```
Annotation tool: http://127.0.0.1:8000/annotate.html (see `docs/ANNOTATION_GUIDE.md`).

## 4. Execution profiles
`SILENCE_PROFILE=lightweight|standard|expanded` (see `configs/profiles.yaml`); `SILENCE_DEVICE=auto|mps|cuda|cpu`.

## 5. Paper and documents
`paper/main.tex` compiles on Overleaf (upload `paper/` folder) or with MacTeX: `latexmk -pdf main.tex`.

## 6. Notes on determinism
Embeddings on MPS can differ in the last float digits between runs/devices; classification thresholds
make labels robust to this but exact similarity values may vary slightly. All random seeds are fixed
(`configs/default.yaml: project.random_seed`).
