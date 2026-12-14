# DECISIONS (architecture and methodology decision record)

Format: ID, date, decision, alternatives considered, rationale, consequences.

## D-001 (2026-12-12) Python 3.13 via uv, not system Python 3.15
- Alternatives: system Python 3.15.2.
- Rationale: 3.15 is very new; PyTorch / scientific wheels are most reliable on 3.12/3.13.
  uv already had CPython 3.13.18 installed.
- Consequence: `requires-python = ">=3.12,<3.14"`; `uv.lock` pins the full dependency set.

## D-002 (2026-12-12) Repository root is the existing folder `Project Silence AI/`
- The brief's tree uses `SILENCE-AI/` as root; the researcher's folder already exists.
  The Python package lives in `src/silence_ai/` (importable name) instead of bare `src/<engine>`
  directories so that `import silence_ai.ingestion` works without path hacks.

## D-003 (2026-12-12) Static frontend instead of React/Next.js
- Node.js is not installed. A no-build HTML/CSS/JS frontend served by FastAPI keeps the
  project reproducible with Python alone. Revisit if Node is installed.

## D-004 (2026-12-12) SEC User-Agent
- SEC asks automated clients to declare a User-Agent. The researcher's personal email is not
  sent by default (privacy). Default UA is a generic project name; configurable via
  `SEC_USER_AGENT`. Rate limit 4 req/s (SEC maximum is 10 req/s).

## D-005 (2026-12-12) FDIC data via the official BankFind API, not the website
- www.fdic.gov returned "Access Denied" to automated requests; it is not accessed again and no
  workaround is attempted. The official public API https://api.fdic.gov/banks (failures,
  institutions) is used instead, with caching and provenance.

## D-006 (2026-12-12) Failure linking
- FDIC failures 2014–2026 (63) were linked to panel registrants via the FDIC holding-company name
  (NAMEHCR). Automatic normalised-name matches were checked by Claude against state and timeline;
  5 of 8 automatic matches were rejected as different companies with similar names (River Valley
  Bancorp IN vs IA/IL; three Farmers & Merchants entities; Citizens Holding Co MS vs IA). Accepted
  links (data/metadata/failure_links.csv): SVB Financial Group, Republic First Bancorp, First NBC
  Bank Holding Co. Signature Bank and First Republic Bank had no SEC-registered holding company.
  These links should be re-checked by the researcher.

## D-007 (2026-12-12) 10-K/A amendments excluded from v1.0 comparisons
- Recorded in the filings manifest but not compared (mostly Part III / exhibit-only amendments).

## PROTOCOL-CLARIFICATION-1 (2026-12-12, before any outcome was computed)
- Peer-common XBRL drops (protocol §6.2) are computed **leave-one-out**: the focal firm is excluded
  when computing the share of peers that also dropped a concept, and at least 3 other reporting
  peers are required (otherwise the drop cannot be explained by peers and stays idiosyncratic).
  Without leave-one-out, a concept reported by a single firm would trivially count as a
  "peer-common" drop. Renamed concepts (value continuity, see `xbrl.detect_renames`) are not
  counted as drops.
- Fiscal-year mapping for XBRL filings: period end = latest fact end date not after the filing
  date (guards against future-dated contexts).

## RUN-NOTE-1 (2026-12-12) Final P2 evaluation executed once; bug fix after first final run
- The first `--final` run printed the test-period model comparison and then crashed in the H1
  regression (singular Hessian: identical missing-value indicator columns, e.g. missing net
  income ⇔ missing ROA, are perfectly collinear). Fix: drop duplicated / constant columns before
  the statsmodels fit. No specification, feature, split or hyper-parameter was changed. The re-run
  reproduced the model-comparison numbers exactly (verified programmatically), then completed H1/H5.
- Test-period numbers were therefore seen before H1/H5 were computed; H1/H5 specifications were
  frozen in the protocol and were not altered.

## D-008 (2026-12-12) Annotation sample display evidence regenerated (items unchanged)
- The first build showed only each source sentence's single best match, so many items had fewer
  than three candidates. Before any human annotation existed, the display-only evidence columns
  were regenerated with a true top-3 search (max cosine / max Jaccard over the unit's sentences).
  item_id, unit_id and split were verified identical (same seed); no labels existed.

## RUN-NOTE-2 (2026-12-12) Final panel runs repeated for an artefact-naming fix
- The Y2 run overwrote `panel_csi_final.parquet` (shared filename), so the API lost SVB's CSI-numeric
  (SVB pays no common dividend and is absent from the Y2 sample). Output renamed to
  `panel_csi_<outcome>_final.parquet`; both final runs were repeated and their confirmatory results
  verified identical to the first runs. The registry therefore contains duplicate PANEL-*-final
  entries with identical results.

## D-009 (2026-12-12) Web UI: FastAPI-served static frontend
- See D-003. Pages: home, dashboard, company, comparison, evidence, laboratory, explainability,
  methodology, provenance, documentation, annotation tool. All values come from API responses that
  read pipeline outputs; DOM is built with textContent (no innerHTML) to avoid injecting filing text.

## Post-review corrections (2026-12-12) — AI council round 1 (Codex; Gemini fallback for Antigravity)
All entries below were made AFTER the v1 test-period results had been seen. They correct
implementation errors or tighten point-in-time rules identified by the reviewers; none was chosen to
change a result in a desired direction. v1 outputs are preserved in `results/*_v1_superseded/`.
Full rulings: `docs/COUNCIL_REVIEW.md`.

### PROTOCOL-CHANGE-1 Fiscal period from SEC report dates
v1 took the latest XBRL fact end date, which mis-assigned fiscal years for some filers (e.g. CIK 718413
FY2014→2015). v2 uses the submissions `reportDate` of the accession (6,277 of 6,284 filings); fallback =
latest `Assets` instant; conflicts with the XBRL `fy` field are quarantined (0 occurred). Concept sets use
all facts of the accession (no end-date filter). 10-KT transition reports excluded.

### PROTOCOL-CHANGE-2 Primary outcome uses NetIncomeLoss only
v1 silently fell back to ProfitLoss / income available to common (275 labels). v2: Y1 uses
NetIncomeLoss only; the fallback definition is reported as sensitivity `y1_alt_concepts`.

### PROTOCOL-CHANGE-3 Failure window and label maturity
v1's 15-month failure window could attribute one failure to two firm-years (SVB FY2021 validation and
FY2022 test). v2 truncates the window at the next 10-K filing and records `label_observed_date`.
Validation rows whose label was observed on/after the first test-period filing (2022-06-15) are purged
from hyper-parameter selection (324 of 656 Y1 validation rows). The protocol's statement "no overlapping
outcome windows" was not true for v1; see the errata in `research/research_protocol.md`.
Sensitivity: models with fixed C = 1 (no validation labels used).

### PROTOCOL-CHANGE-4 Filing-time availability of peer information
v1 peer statistics used all filings of the same fiscal year, including those published after the focal
filing. v2: XBRL peer-common drops, XBRL peer deviation, text peer context and pilot peer deviation use
only peers whose filing for that fiscal year was filed BEFORE the focal filing (minimum 3 / 5 peers).

### PROTOCOL-CHANGE-5 Strict XBRL rename detection
v1 accepted any single near-equal value as a rename (e.g. `ContractualObligationDueInFourthYear` →
held-to-maturity fair value). v2 requires unit USD, identical period (start and end), |value| ≥ USD 100k,
and either concept-name token similarity ≥ 0.25 or value matches in ≥ 2 periods, one-to-one. Value-only
matches are "possible renames" and stay counted as drops. Renamed share fell from 20.3% to 13.7%.

### PROTOCOL-CHANGE-6 Persistence and H5
v1 measured persistence on raw concept sets (re-including renamed and peer-common drops) while the "new"
measure was adjusted; the protocol's `isolated_drop_rate` was never constructed. v2: persistent =
idiosyncratic drops at t−1 still absent at t (share of t−2 concepts); new = idiosyncratic drops at t.
H5 tests their coefficient difference (clustered Wald test). The v1 raw definition is reported as a
sensitivity.

### PROTOCOL-CHANGE-7 Label-independent CSI population; preprocessing for H1/H5
CSI ECDFs are fitted on all eligible training firm-years (not only those with observed outcomes) and the
CSI is produced for every eligible firm-year (incl. FY2025 and censored firms). H1/H5 winsorisation,
imputation and standardisation are fitted on training rows only (v1 used the full sample).

### PROTOCOL-CHANGE-8 Point-in-time eligibility
A firm-year is eligible only if the firm's own 10-K for t reports Deposits > 0 (v1 used membership of
any year's Deposits frame, admitting 26 firm-years before a firm first qualified).

### PROTOCOL-CHANGE-9 Text detector corrections
Relocation now requires that no retained match remains INSIDE the later Risk Factors section (v1's single
global best match turned 124 retained units into "relocations" when a duplicate existed elsewhere).
All baseline detectors are gated on extraction quality; extraction failures make CSI text components
unavailable (lower coverage) instead of scoring them.

### PROTOCOL-CHANGE-10 Added analyses
Pre-registered robustness (Deposits ≥ USD 1bn, protocol §5) — omitted in v1 — now run. Added
sensitivities: strict-left ECDF (zero maps to 0), PCA/non-negative-logit weights with paired bootstrap
tests, true 2-component CSI ablations, fixed-C models. Annotation evaluation now reports
design-weighted (1/inclusion probability) metrics; stratification was by detector class only (bank and
period were not stratification variables — deviation from protocol §8).

### D-010 Embedding model pinned
`all-MiniLM-L6-v2` pinned to Hugging Face revision 1110a243fdf4706b3f48f1d95db1a4f5529b4d41; embedding
caches now store a SHA-256 of the sentence texts and the revision and are rebuilt if either differs.

### D-011 Annotation writes protected
Annotation writes are off unless `SILENCE_ENABLE_ANNOTATION=1` and a token (`SILENCE_ANNOTATION_TOKEN`,
≥ 12 chars) is sent; non-local Host headers and cross-origin writes are rejected; writes are serialised
with a file lock and keep revision numbers.

## Post-review corrections, round 2 (applied in session 2, 2026-12-12) — results v3
Made after v1 and v2 test results had been seen; they implement the round-2 reviewers' accepted issues
(docs/COUNCIL_REVIEW.md). v2 outputs preserved in `results/panel_v2_superseded/`.

### PROTOCOL-CHANGE-11 Filing-date split boundaries with label maturity (replaces PC-3 purge)
Train: 10-K filed before 2021-01-01 AND label observed before 2021-01-01. Validation: filed in
[2021-01-01, 2023-01-01) AND label observed before 2023-01-01. Test: filed on/after 2023-01-01, FY ≤ 2024.
CSI reference population: eligible filings filed before 2021-01-01. 663 observed firm-years fall outside
these windows (e.g. December-FYE FY2019 and FY2021 rows whose labels mature after a boundary) and are
excluded from model fitting only.

### PROTOCOL-CHANGE-12 H1/H5 use the full association sample
The v2 validation purge had silently removed 324 rows from the association tests. v3 runs H1/H5 on all
eligible FY2015–2024 firm-years with an observed outcome (3,364 for Y1); preprocessing fitted on train.

### PROTOCOL-CHANGE-13 Rolling-window peers and eligibility-first
Peer pools (XBRL peer-common drops, XBRL peer deviation, text peer context, pilot peer deviation) are now
the latest transition of each OTHER eligible firm whose 10-K was filed in the 365 days before the focal
filing (replacing "same fiscal year, filed earlier", which gave early filers no peers and created a
filing-lag asymmetry). Eligibility is computed before peer statistics. Extraction-failed and abstaining
peer units are excluded from text peer context.

### PROTOCOL-CHANGE-14 Dividend-cut outcome (Y2) corrected
Declared dividends per share only; baseline = year-t DPS as re-reported (split-adjusted) in the t+1
filing (1,741 of 1,749 labels), else year-t as reported. Positives fell from 89 (v2) to 38. Y2 has its own
label-observation date. The v2 nominal Y2 signal is withdrawn as an artefact.

### PROTOCOL-CHANGE-15 Renames v3
Confirmed rename requires concept-name token similarity ≥ 0.60 (≥ 0.50 with ≥ 2 matching periods); other
value matches are possible renames counted as drops. Confirmed renames 11,300 (7.6%); possible 12,121.

### PROTOCOL-CHANGE-16 Models and measurement
Controls add `history_ge_2` (firm has a t−2 filing; removes a firm-age confound from CSI missingness);
Preprocessor scales on observed values before imputation; MLP controls-only baseline; filing-lag
sensitivity; H5 coefficients also reported per percentage point. Text: relocation share is
character-weighted; persistence requires valid extraction in t−2, t−1 and t; pre-context label stored as
`label_sod_raw` for H3/H6 comparisons.

### D-012 Annotation evaluation v3; evidence provenance; API robustness
Split-specific inclusion probabilities; schema validation; revisions; majority adjudication; McNemar tests
(H2: SOD vs keyword/TF-IDF; H3/H6: with vs without peer context); H7 declared not testable with unit-level
labels. Evidence cards report the version of the run that produced them (`run_manifest_detection.json`).
Missing artefacts → HTTP 503; mtime-keyed caches; embedding caches must match the pinned revision.
