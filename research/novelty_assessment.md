# Novelty Assessment

Date: 2026-12-12. Basis: `systematic_search_protocol.md` (partial coverage: Google Scholar, SSRN search,
IEEE, ACM, AIS eLibrary and patent databases not searched systematically), `prior_art_analysis.md`,
`patent_review.md`. **Originality claims below are provisional.**

Categories (from the project brief): Established methodology · Incremental extension · Potentially
novel contribution · Existing combination of methods · Unverified originality.

| # | Proposed contribution | Classification | Evidence / reasoning |
|---|-----------------------|----------------|----------------------|
| 1 | Detecting omitted risk factors with NLP | **Established methodology** | Masson & Montariol (2020) define the task; Lyle et al. (2023) and Beatty et al. (2019) measure removals/discontinued risk factors. |
| 2 | Year-over-year comparison of a firm's own filings | **Established methodology** | Brown & Tucker (2011); Cohen et al. (2020); Peterson et al. (2015). |
| 3 | Sentence-embedding + lexical matching of earlier units against the *whole* later filing, with relocation detection | **Existing combination of methods** (application-level extension) | SBERT/BM25/TF-IDF are standard; searching outside Item 1A to separate relocation from omission was not found in the closest prior art. |
| 4 | Eight-class omission taxonomy with explicit extraction-failure and abstention classes | **Incremental extension** | Prior measures are binary (added/removed) or continuous similarity; explicit abstention/extraction-failure classes not found. |
| 5 | Peer-common (industry-wide) removal adjustment for text | **Incremental extension** | Peer distributions used by Masson & Montariol (cross-sectional); here used to explain within-firm removals (e.g. LIBOR 2023). |
| 6 | XBRL concept discontinuation as numerical omission, with value-continuity rename detection and leave-one-out peer-common adjustment | **Potentially novel contribution** (originality unverified) | No prior work found; closest are XBRL extension-element studies and manual item-withholding studies. Coverage gaps prevent a stronger claim. |
| 7 | Corporate Silence Index (0–100, training-percentile components, coverage/abstention) | **Incremental extension** / **unverified originality** | Composite disclosure indices are common; this specific construction and name were not found ("corporate silence" exists as a concept in other fields). |
| 8 | Pre-registered chronological test of incremental predictive value for bank adverse outcomes, with negative results | **Incremental extension** | Methodological contribution (transparency), not a new method. |
| 9 | Per-item explainable evidence cards and blind annotation workflow | **Existing combination of methods** | Standard practice in IR/annotation; useful engineering contribution. |

## Overall position
SILENCE AI is best described as an **incremental, methodologically careful extension** of textual
disclosure-change research, with one **potentially novel** component (adjusted XBRL concept
discontinuation) whose originality still needs verification in Google Scholar/SSRN. The headline
empirical result is **negative** (no incremental predictive value found in the bank panel), which is
itself informative given the popularity of "what firms stop saying" narratives.

## Before any external claim of novelty
1. Systematic Google Scholar and SSRN searches for "XBRL element discontinuation", "dropped XBRL tags",
   "disclosure discontinuation", "removed risk factors" (2015–2026).
2. Read Masson & Montariol (2020), Lyle et al. (2023), Beatty et al. (2019) in full and cite precisely.
3. Have an academic in accounting information systems review the positioning.
