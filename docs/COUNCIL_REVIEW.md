# AI Council Review Record (/boss workflow)

The researcher requested the `/boss` workflow: Claude does the work; OpenAI Codex (`gpt-6-astra`,
read-only) and Google Antigravity judge; Claude verifies every issue and decides. Judges' outputs are
advice, not authority.

## Round 1 (2026-12-12)

| Judge | Verdict | Issues raised | Accepted (incl. partial) |
|-------|---------|---------------|--------------------------|
| Codex (`gpt-6-astra`, read-only, repository access) | REJECT | 17 | 17 (3 partial) |
| Antigravity | — (failed: headless mode could not grant a shell permission) | — | — |
| Gemini (`gemini-4-hydrogen`, fallback for Antigravity, given a bundle of key files) | APPROVE WITH FIXES | 9 | 8 (2 partial); 1 rejected |

Before ruling, Claude verified the main claims against the data: e.g. spurious renames
(`ContractualObligationDueInFourthYear` → held-to-maturity fair value), fiscal-year mis-mapping (CIK
718413 FY2014 → 2015), 275 primary labels from fallback concepts, and SVB's failure counted in both
FY2021 and FY2022 labels. All were confirmed.

### Accepted fixes (who found them)
1. **Failure window double counting / validation labels not mature before test** — both. Window
   truncated at next 10-K; label-maturity purge; fixed-C sensitivity (PROTOCOL-CHANGE-3).
2. **Peer statistics used later-published filings** — Codex. Earlier-filer peers only (PC-4).
3. **Fiscal periods mis-identified** — Codex. SEC `reportDate` (PC-1).
4. **Primary outcome used fallback concepts** — Codex. NetIncomeLoss only; fallback as sensitivity (PC-2).
5. **Retrospective universe** — Codex. Point-in-time eligibility via own Deposits > 0 (PC-8); current SIC
   remains a documented limitation (partial).
6. **Spurious XBRL renames; unit/period/10-KT handling** — both. Strict one-to-one renames (PC-5), USD
   units, 10-K only (PC-1).
7. **Persistence measured on unadjusted sets; H5 not as specified** — both. PC-6; v1 definition kept as
   sensitivity.
8. **H1/H5 preprocessing fitted on full sample** — Codex. Training-only (PC-7).
9. **CSI population depended on outcome availability; FY2025/censored rows missing** — both (PC-7).
10. **Extraction failures not propagated; baselines not gated** — Codex (PC-9). No pilot filing currently
    fails extraction, so this has no numeric effect.
11. **Relocation tie handling** — Codex. 124 v1 "relocations" re-labelled (PC-9).
12. **Evidence cards mixed scores from different targets** — Codex. Each method shows its own target.
13. **Annotation CSV workflow crash** — Codex. Field whitelist; split from frozen sample.
14. **Unweighted annotation metrics** — Codex. Design weights (1/inclusion probability) + documented
    stratification deviation.
15. **Annotation poisoning via unauthenticated API** — Codex. Writes off by default, token, Host/Origin
    checks, file lock, revisions (D-011).
16. **Overclaiming in documents** — Codex. README, CSI methodology and validation report corrected
    (peer-common ≠ legitimate; added real paired tests; attrition audited).
17. **Unpinned model / weak cache keys** — Codex. Revision pinned, content-hashed caches (partial:
    per-run immutable manifests for evidence cards not implemented).
18. **Ablations were not CSI ablations** — Gemini. True 2-component CSI ablations added.
19. **API crashes when data missing** — Gemini. 503 "not available" guards.
20. **Mid-rank ECDF compresses zero-inflated components** — Gemini (partial). Primary unchanged
    (pre-specified); strict-left ECDF sensitivity added — conclusions unchanged.
21. **Few validation positives / change-control naming** — Gemini (partial). Fixed-C sensitivity; protocol
    changes recorded as PROTOCOL-CHANGE-n.
22. **Missing analyses** — both: Deposits ≥ $1bn robustness (pre-registered, previously omitted) now run;
    censoring/attrition audit added; leakage tests added (`tests/integration/test_data_integrity.py`).

### Overruled
- Gemini #3 "re-design SOD with block-level coherence / recalibrate thresholds now": the protocol allows
  threshold re-tuning only on the human-annotated development split; changing the detector after seeing
  the benchmark would be tuning on the evaluation. Recorded as future work and limitation.

### Open points (for the researcher)
- Human annotation (H2, H3, H6, H7); a second annotator for agreement.
- Researcher sign-off on the protocol; reading the closest prior art in full.
- Historical (point-in-time) SIC codes; immutable per-run provenance manifests for evidence cards.
- Text persistence in the pilot does not re-apply peer context in the t−2 → t comparison (minor).

### Effect on conclusions
Primary conclusions did not change (H1, H4, H5 not supported). The secondary dividend-cut outcome moved
from null (v1) to a weak nominal signal (v2) that does not survive multiplicity adjustment; it is
reported as exploratory with this history.

## Round 2 (2026-12-12) — rulings and fixes (applied in session 2; results v3)

| Judge | Verdict | Issues raised | Accepted | Status |
|-------|---------|---------------|----------|--------|
| Codex | REJECT | 11 | 11 (2 partial) | applied |
| Antigravity (worked this round) | REJECT | 13 | 12 (3 partial); 1 rejected | applied |

Verified by Claude: Northrim FY2025 dividend labelled a "cut" after a 4-for-1 split; 6,840 of 20,298 v2
"confirmed renames" had name similarity < 0.5 (e.g. unrealised-loss age bucket → maturity bucket, 0.32).
### Accepted and applied (PROTOCOL-CHANGE-11 … 16, D-012)
- Association sample shrunk by the purge — both → H1/H5 on full sample (PC-12).
- Chronology / immature training labels / late filings — both → filing-date boundaries (PC-11).
- Split-distorted dividend labels; paid/declared mixing — both → declared only, split-adjusted baseline;
  v2 Y2 signal withdrawn (PC-14).
- Loose renames — both → v3 thresholds + regression tests (PC-15).
- Same-year earlier-filer peer asymmetry; ineligible peers — Antigravity → rolling 365-day window,
  eligibility first (PC-13). Codex: failed/abstaining peers counted → excluded.
- Persistence without valid t−2 — both → gated (PC-16).
- Unweighted relocation share — Antigravity → character-weighted (PC-16).
- Annotation weights not split-specific; schema; revisions; adjudication; zero-label split — both (D-012).
- UI could not reach 300 held-out items; global "already annotated" — both → paging, per-annotator status.
- Stale caches, 404/500 instead of 503, evidence provenance from checkout, hard-coded annotation status —
  both → mtime caches, 503, run manifest, derived status (D-012).
- Embedding cache not verified on read; `model = None` bug — both → fixed.
- CSI missingness acting as firm-age proxy; SD shrinkage from imputation; H5 scale — Antigravity →
  `history_ge_2` control, observed-value scaling, per-pp coefficients (PC-16).
- Missing MLP controls baseline — Antigravity → added.
- Stale methodology numbers and v1 experiment ids — both → updated.
- 181 missing Y1 labels with an available next 10-K — Codex → attrition audit category added.

### Partial / overruled
- Codex #4 "require documented taxonomy succession before excluding any drop": partial — stricter name
  rule plus "possible rename" class; FASB deprecation/succession files not integrated (future work).
- Codex #8 "immutable per-run manifests for all outputs": partial — detection run manifest implemented;
  panel/pilot outputs rely on the experiment registry (git commit, config).
- Antigravity #7 "update public `tenk_filings()` / `filing_values()` helpers": partial — documented as
  legacy helpers not used by the pipeline; build_panel implements PC-1 directly.
- Antigravity #3 "train rows observed after first validation filing": accepted via PC-11 rather than the
  suggested first-filing anchor (which, with non-December fiscal years, would delete whole years).
- Overruled: none of the round-2 statistical points; Gemini round-1 #3 remains overruled (detector
  thresholds may only be re-tuned on human-labelled development data).

### Effect on conclusions (v3)
Primary conclusions unchanged: H1, H4, H5 not supported (Holm-adjusted p = 1.0). The secondary
dividend-cut signal reported in v2 disappears with corrected labels (p = 0.27 / 0.19).
