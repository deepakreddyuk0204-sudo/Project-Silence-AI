# Corporate Silence Index (CSI) — Mathematical Methodology

Implementation: `src/silence_ai/silence_index/csi.py`. Pilot construction: `scripts/build_pilot_csi.py`.
Panel construction: `scripts/run_panel_experiments.py`.

## 1. Notation
- *i*: registrant (CIK); *t*: fiscal year of the 10-K being scored; *t−1*: the previous 10-K.
- *U(i,t−1)*: Risk Factors units (paragraphs, bold headlines) of filing *t−1*; *n_u*: characters of unit *u*.
- *S(i,t)*: all narrative sentences of filing *t* (primary 10-K + Exhibit 13).
- *C(i,t)*: set of `us-gaap` XBRL concepts with at least one fact carrying the accession number of 10-K *t*.
- *T*: training firm-years (fiscal years 2015–2019).

## 2. Unit-level evidence (text)
For a sentence *s* of unit *u*, with embedding e(·) from the frozen Sentence-Transformer
(L2-normalised):

  cos*(s) = max_{s' ∈ S(i,t)} e(s)·e(s'),   J*(s) = max_{s'} |tok(s) ∩ tok(s')| / |tok(s) ∪ tok(s')|

Unit aggregates (character-weighted over the unit's sentences, weights w_s = |s|):

  r(u) = Σ w_s 1[cos*(s) ≥ 0.80] / Σ w_s           (retained share)
  x(u) = Σ w_s 1[J*(s) ≥ 0.90] / Σ w_s             (verbatim share)
  m(u) = Σ w_s cos*(s) / Σ w_s                     (mean best similarity)
  o(u) = Σ_{s retained} w_s 1[max_{s' ∈ RF(t)} e(s)·e(s') < 0.80] / Σ_{s retained} w_s
         (character-weighted share of retained text with NO retained match inside the later Risk Factors)

Classification (thresholds frozen in `configs/default.yaml`):
- extraction failure if either filing fails quality checks;
- r ≥ 0.80: relocated if o ≥ 0.50; else unchanged if x ≥ 0.80; else rephrased;
- 0.30 ≤ r < 0.80: reduced detail;
- r < 0.30: potential omission if m < 0.62; insufficient evidence if 0.62 ≤ m ≤ 0.68; else reduced detail;
- a potential omission becomes *contextually explained* if ≥ 2 other banks — each represented by its most
  recent comparison whose later filing was filed in the 365 days BEFORE the focal filing, excluding
  extraction-failed or abstaining units — had a similar unit (unit-embedding cosine ≥ 0.60) and ≥ 50 % of
  those banks had dropped theirs. This indicates an industry-wide change, not proof of a legitimate one.

Confidence of a label: min(dist(r, {0.30, 0.80})/0.2, |m − 0.65|/0.15) clipped to [0, 1]
(distance from the nearest decision boundary; 0 for extraction failures). Confidence is reported
separately from the CSI.

## 3. Raw components (firm-year)
Text (pilot):
1. omission share  ω(i,t) = Σ_{u: potential omission} n_u / Σ_u n_u
2. semantic discontinuity  δ(i,t) = 1 − Σ_u n_u m(u) / Σ_u n_u
3. detail reduction  ρ(i,t) = max(0, 1 − |RF(i,t)| / |RF(i,t−1)|)  (|RF| = Risk Factors characters)
4. persistence  π(i,t) = Σ_{u ∈ U(i,t−2): omitted at t−1 and still omitted at t} n_u / Σ_{u ∈ U(i,t−2)} n_u
   (unavailable unless filings t−2, t−1 and t all pass extraction checks)
5. peer deviation  φ(i,t) = max(0, ω(i,t) − median_j ω_j), over the other pilot banks' most recent
   comparisons filed in the 365 days before the focal filing (≥ 3 banks; otherwise unavailable)

Numerical (pilot and panel):
6. idiosyncratic XBRL drop rate  ξ(i,t) = |D_idio(i,t)| / |C(i,t−1)|, where
   D(i,t) = C(i,t−1) \ C(i,t), minus **confirmed renames** (v2: a newly added concept reports, in filing
   *t*, the same USD value (±0.5 %, |value| ≥ 100k) for the identical period (start and end) that the
   dropped concept reported in *t−1*, AND the concept names share ≥ 60 % of camel-case tokens (≥ 50 %
   when values match in ≥ 2 periods); one-to-one; other value matches are 'possible renames' and stay drops), minus **peer-common** concepts (v3: among the latest transitions of OTHER eligible firms whose
   10-K was filed in the 365 days before the focal filing, ≥ 3 reported the concept in their prior filing
   and ≥ 50 % of those dropped it; leave-one-out).

Panel CSI-numeric (v2) uses ξ, the persistent idiosyncratic drop rate
π_x(i,t) = |D_idio(i,t−1) \ C(i,t)| / |C(i,t−2)| (idiosyncratic drops at *t−1* still absent at *t*), and
the peer deviation of ξ relative to the median of the same rolling 365-day peer transitions (≥ 5).

## 4. Normalisation
For each component k, F̂_k is the empirical CDF over training firm-years, with mid-rank ties:

  x_k(i,t) = F̂_k(raw_k(i,t)) = (#{v < raw} + #{v ≤ raw}) / (2|T_k|)  ∈ [0, 1]

Values above (below) the training range map to 1 (0). x_k = 0.9 means "higher than 90 % of training
firm-years". The ECDF is never refitted on validation/test years.

## 5. Aggregation, missing data and abstention
  CSI(i,t) = 100 × Σ_{k ∈ A} w_k x_k(i,t) / Σ_{k ∈ A} w_k,   coverage = Σ_{k ∈ A} w_k
where A is the set of available components and Σ_all w_k = 1, w_k ≥ 0. If coverage < 0.5 the CSI is
not reported. Missing evidence therefore never forces the index high or low; it reduces coverage.

Contribution of component k (index points): c_k = 100 w_k x_k / Σ_{A} w_k, so Σ c_k = CSI.

## 6. Weights
- **Primary: equal weights** (w_k = 1/K). No optimality is claimed.
- Secondary (panel only, fitted on training years): first principal component loadings of the
  normalised components (negative loadings clipped to 0, renormalised); non-negative logistic
  regression weights (L-BFGS-B with bounds β ≥ 0, small L2 penalty), normalised to sum to 1.

## 7. Properties and diagnostics (actual results)
- Pilot component redundancy (v3): Spearman(ω, φ) = 0.91 (φ is a peer-centred ω); other pairs
  |ρ| ≤ 0.40 (`results/pilot/pilot_component_spearman.csv`).
- Leave-one-component-out Spearman correlation with the full pilot CSI: 0.92–0.97
  (`results/pilot/pilot_csi_component_ablation.csv`) — no single component dominates.
- Panel (v3, outcome Y1, test = filings from 2023): controls alone test ROC-AUC 0.851; adding the CSI with
  equal, PCA, non-negative-logit or strict-left-ECDF weighting changed AUC by +0.002, +0.001, +0.009 and
  +0.002 (firm-clustered paired bootstrap p = 0.70, 0.90, 0.24, 0.69). The corrected dividend-cut outcome
  shows no effect either (equal weights ΔAUC +0.002, p = 0.19).
- Normalisation population (v3): ECDFs are fitted on all eligible firm-years filed before 2021-01-01,
  independent of whether an outcome is later observed; the CSI is reported for every eligible firm-year.
- Tie handling: the primary mid-rank ECDF maps a zero component to half the share of training zeros
  (so a firm with no omissions does not score 0). A strict-left ECDF (zero → 0) is reported as a
  sensitivity; it did not change conclusions.

## 8. Assumptions and limitations
1. Percentile normalisation assumes the training period is a meaningful reference; 2015–2019 contains
   few crises.
2. Equal weights are a transparent default, not an estimate of importance.
3. Components inherit detector errors; detector accuracy is not yet validated by human labels.
4. Peer adjustment for text uses only 8 other pilot banks; for XBRL, the full panel.
5. The CSI describes unusual omission behaviour; it is not a probability of distress and has no causal
   interpretation.
