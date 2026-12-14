# Known Limitations

## Data
1. Pilot = 9 large US banking organisations selected from the brief with knowledge of SVB's failure
   (hindsight); results are descriptive. First Republic and Signature (FDIC filers) are absent.
2. Panel P2 uses current SEC SIC codes; banks reclassified over time may be misassigned.
3. XBRL company facts exclude extension elements; zero/nil values and omissions are indistinguishable.
4. Only original 10-Ks compared; 10-K/A, 10-Q and 8-K not analysed for omissions.
5. Risk Factors extraction is rule-based; boundary checks were automated/assistant spot-checks.

## Ground truth and evaluation
6. **No human annotations exist.** Detection precision/recall, H2, H3, H6 and H7 are not evaluated.
7. The semi-synthetic benchmark deletes/moves real text mechanically; it does not test robustness to
   real rephrasing and its "kept" units are trivial.
8. The frozen semantic thresholds are conservative (strict recall 6.1% on mechanically deleted units).

## Outcomes and inference
9. Primary outcome (next-year net loss or failure) is a coarse distress proxy; only 3 SEC-registered
   failures could be linked (SVB, Republic First, First NBC).
10. Under the v3 filing-date splits, training has 49 and validation 4 positive Y1 outcomes; model
    selection is very noisy (fixed-C sensitivity reported) and 663 observed firm-years are excluded from
    model fitting by the label-maturity rule.
11. Observational associations only; no causal interpretation.
12. The final evaluation was re-run twice after AI council reviews corrected implementation errors
    (DECISIONS PROTOCOL-CHANGE-1…16). v2 and v3 results were obtained after earlier test results had been
    seen; all versions are preserved. A v2 secondary-outcome signal was a labelling artefact (stock splits).
18. Peer-common removal is evidence of an industry-wide cause, not proof of a legitimate one; renamed
    concepts are inferred from value continuity and name similarity, not from official taxonomy mappings.
19. The annotation sample was stratified by detector class only (not by bank/period); corpus-level
    metrics require design weights.

## Methods
13. One frozen general-purpose embedding model (MiniLM, max 256 word pieces) — long sentences are
    truncated; no financial-domain encoder or NLI cross-encoder was run (planned).
14. Peer adjustment for text uses 8 peers only.
15. CSI weights are equal; components omission share and peer deviation are highly redundant.

## Engineering
16. No React/Node frontend (Node absent); Docker files written but not executed; LaTeX not compiled.
17. Literature search coverage gaps (no systematic Google Scholar/SSRN/IEEE/ACM/patent search).
