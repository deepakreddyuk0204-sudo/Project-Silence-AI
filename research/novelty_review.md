# Novelty Review (Phase Zero summary)

Date: 2026-12-12 · Status: **partial** (documented coverage gaps; see `systematic_search_protocol.md`).

## What was done
- 93 logged database searches (Crossref, OpenAlex, Semantic Scholar — the latter largely rate-limited),
  1,586 unique candidates, automated + assistant screening, 59 targeted known-item searches,
  verification of every included reference (95 included). Web searches for prior art, the project
  name and the index name; a limited patent search.

## Key findings
1. The core idea — detecting disclosure omissions / removed risk factors — **already exists**:
   Masson & Montariol (2020, FinNLP) on omitted risk factors; Lyle, Riedl & Siano (2023, TAR) and
   Beatty, Cheng & Zhang (2019, CAR) on removed/discontinued risk factors; Depoers & Jeanjean (2012,
   EAR) on stopping disclosure of quantitative items; Chen et al. (2011) / Houston et al. (2010) on
   stopping guidance; Gow et al. (2021) on non-answers.
2. The project therefore was **redesigned around a narrower gap** (`research_gap.md`): separating
   omissions from rephrasing/relocation/renaming/regulatory waves/extraction failures with abstention,
   adding XBRL numerical omissions, and testing incremental predictive value honestly.
3. **Names.** "SILENCE AI": no conflicting research tool found. "Corporate Silence Index": no index of
   that name for disclosure omission found; "corporate silence" is an existing concept in management/
   marketing (firms not speaking on social issues) and an unrelated workplace-silencing index exists.
   Using the name requires a clear definition and acknowledgement of these other uses. Trademarks not
   checked.

## Classification of contributions
See `novelty_assessment.md`. Summary: established (2), existing combinations (2), incremental
extensions (4), potentially novel with unverified originality (1: adjusted XBRL concept
discontinuation).

## Not done (must not be described as complete)
Systematic Google Scholar, SSRN, IEEE Xplore, ACM DL, AIS eLibrary, ScienceDirect, Espacenet/Google
Patents/USPTO searches; full-text reading of most included papers; second independent screener.
