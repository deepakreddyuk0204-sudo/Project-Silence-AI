# Research Gap (formal statement)

Date: 2026-12-12 (revised after the prior-art findings in `prior_art_analysis.md`).

## What is known
- Textual change between consecutive filings is informative (Brown & Tucker 2011; Cohen et al. 2020).
- Individual risk factors are added and removed over time, and these changes are informative to
  markets (Beatty et al. 2019; Lyle et al. 2023).
- Omitted risk factors can be framed as an NLP task using peer distributions and synthetic omissions
  (Masson & Montariol 2020).
- Firms that stop voluntary disclosures tend to be worse performers (Chen et al. 2011; Houston et al.
  2010); stopping disclosure of quantitative items has identifiable determinants (Depoers & Jeanjean 2012).
- Bank text (emerging risks, sentiment) carries information about distress (Hanley & Hoberg 2019;
  Gandhi et al. 2019).

## What is not established (in the literature found)
1. **Separation of omission from look-alikes.** Existing change/removal measures do not systematically
   distinguish true absence from rephrasing, relocation to another section, renamed items,
   industry-wide (regulatory/event-driven) removals, and extraction failures — and they rarely abstain
   when evidence is ambiguous.
2. **Numerical omissions in XBRL.** Discontinuation of standard XBRL concepts by a filer, adjusted for
   value-continuity renames and taxonomy/peer waves, has not been used as an omission measure.
3. **Incremental predictive value for bank distress.** Whether omission measures add out-of-sample
   predictive value beyond conventional bank ratios — tested with chronological splits and a
   pre-registered protocol, including negative results — has not been shown.
4. **Explainable evidence.** Prior measures are scores; few provide per-item evidence (earlier text,
   closest later text, location, alternative explanations) suitable for human investigation.

## Gap addressed by SILENCE AI (scoped)
An explainable, abstaining framework that classifies what happened to each previously disclosed item
(text and XBRL) and an honest, pre-registered test of whether the resulting omission measures carry
incremental information about subsequent adverse outcomes for US banks.

## What SILENCE AI does NOT claim
It does not claim to be the first omission detector, the first risk-factor-removal measure, or a
validated early-warning system. Detection accuracy is unvalidated until human annotation is done, and
the confirmatory predictive tests were negative (see `FINAL_PROJECT_REPORT.md`).
