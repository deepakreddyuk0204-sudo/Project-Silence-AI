# Systematic Search Protocol and Log (Stage 1)

- **Searches run:** 2026-12-12 (UTC), by the project's AI coding assistant on behalf of the author.
- **Reproducible with:** `make lit-search` (database searches), `make lit-verify` (verification),
  `python scripts/screen_literature.py` (stage-1 screen), `python scripts/build_literature_outputs.py`.
- **Raw evidence:** every API response is stored in `research/search_logs/raw/`; the per-search log is
  `research/search_logs/search_log.csv`; verification results in `research/search_logs/verification.csv`.

## 1. Review questions

1. What prior work detects, measures or interprets *omissions* (information that stops being
   disclosed) in corporate reporting?
2. What methods exist for comparing a firm's disclosures over time (textual change, semantic
   similarity, risk-factor additions/removals)?
3. Do disclosure changes or textual signals predict financial distress, in particular for banks?
4. What theory explains why firms withhold or stop disclosing information?
5. Are the names "SILENCE AI" and "Corporate Silence Index" already in use?

## 2. Sources

| Source | Access in this project | Used for |
|--------|------------------------|----------|
| Crossref REST API | full (public API) | database search (31 queries) + DOI/title verification |
| OpenAlex API | full (public API) | database search (31 queries) + abstracts by DOI |
| Semantic Scholar Graph API | **partial**: unauthenticated rate limit; 22 of 31 queries failed even after a slow retry | database search |
| arXiv API | full | verification of preprints |
| ACL Anthology | web page + PDF | verification of Masson & Montariol (2020) |
| General web search (US index) | via assistant tool | name checks, prior-art follow-up, patent search |
| Google Scholar, SSRN search, IEEE Xplore, ACM DL, ScienceDirect, SpringerLink, Wiley, AIS eLibrary | **not queried directly** (no API access / terms of use for automated querying). Their content is partly reachable through Crossref/OpenAlex metadata (e.g. SSRN, Elsevier, Wiley, Springer DOIs appear in results). | — |
| Google Patents, Espacenet, USPTO | **not queried directly**; patents found only through general web search (see `patent_review.md`) | patents |
| GitHub, Hugging Face | Hugging Face used only to obtain the embedding model; no systematic repository search was run | — |

**Coverage gap (must be reported):** Google Scholar, SSRN full-text search, IEEE, ACM, AIS eLibrary and
patent databases were not searched systematically. The novelty investigation is therefore **not
complete**; it is a documented partial search supplemented by targeted known-item searching.

## 3. Search strings

31 queries grouped by topic (`scripts/literature_search.py`, `QUERIES`): corporate disclosure omission;
omitted information; strategic silence; firms stop disclosing; stopping guidance; disclosure
withdrawal; voluntary/discretionary disclosure theory; information asymmetry and cost of capital;
transparency and disclosure quality; selective disclosure / Reg FD; 10-K text changes and returns;
MD&A modifications; textual analysis of 10-Ks; text as data; risk factor informativeness; risk factor
changes and boilerplate; semantic change detection; sentence embeddings / STS; missing XBRL data
quality; disclosure anomaly detection; distress prediction with text; bank failure prediction;
bankruptcy prediction with ratios; FinBERT; LLMs and annual reports; peer disclosure comparison;
omission detection with NLI; detecting missing information with language models; readability;
bank risk disclosure; Silicon Valley Bank failure.

## 4. Eligibility criteria

**Include** (all of): (I1) journal article, conference/workshop paper, book chapter or recognised
working paper (SSRN/arXiv); (I2) addresses corporate disclosure content/quality/change/omission/
withholding, disclosure theory, textual analysis of financial reports, financial or semantic NLP
methods used here, financial distress or bank failure prediction, or XBRL data; (I3) English;
(I4) bibliographic record verifiable against Crossref, arXiv or the publisher/anthology page.

**Exclude:** (E1) off-domain (medicine, education, unrelated "silence" literature, etc.);
(E2) no usable metadata; (E3) duplicates/versions (journal version preferred over SSRN where both
exist); (E4) non-scholarly items (news, blogs — used only as pointers to papers); (E5) tangential
(no domain terms); (E6) record could not be verified (excluded from citation).

## 5. Screening flow (actual counts)

| Step | Count | Notes |
|------|-------|-------|
| Searches executed | 93 | 31 queries × 3 databases; Semantic Scholar 22 failed (rate limit) |
| Records retrieved | 1,775 | raw API responses stored |
| Unique candidates after de-duplication (DOI or normalised title) | 1,586 | `research/search_logs/candidates.csv` |
| Stage 1 automated rule screen (`scripts/screen_literature.py`) | 1,206 pass; 210 E1; 167 E5; 3 E2 | transparent keyword rules |
| Stage 2 title/abstract screen by the AI assistant | top 330 passing records by priority score were read (title, venue, year) | 39 selected for verification |
| Targeted known-item search (foundational/seminal works not returned by the queries, plus web-search follow-up of prior art) | 59 | recorded as `targeted` / `targeted_websearch` in `verify_list.csv` |
| Verification (Crossref DOI or exact title; arXiv; ACL Anthology) | 98 attempted → 93 verified + 2 verified with corrected titles + 1 manual (ACL) ; 4 not verifiable (E6) | `verification.csv`, `manual_verifications.csv` |
| Included in literature matrix | **95** (22 core, 39 supporting, 19 methods, 15 theory) | `research/literature_matrix.csv` |

Stage-2 screening was performed by the AI assistant, not by independent human reviewers; no inter-rater
reliability can be reported. Records ranked below 330 in the stage-1 priority order were not
individually screened (limitation).

## 6. Verification failures and corrections (examples of why verification matters)

- DOIs supplied from the AI assistant's memory for Dye (1985), Jung & Kwon (1988), Skinner (1994) and Meyer &
  Pifer (1970) resolved to **different papers**; they were re-verified by exact title (Meyer & Pifer
  could not be verified and is excluded).
- Leuz & Wysocki (2016) and Huang, No & Vasarhelyi (2018) titles differed from memory; the Crossref
  titles are used.
- A DOI found in search results for "Earnings management and annual report readability" belonged to
  a different 2019 paper with the same title; the JAE (2017) version by Lo, Ramos & Rogo is used.
- Not verifiable and excluded: Li (2010) survey record; Meyer & Pifer (1970); two grey-literature items.

## 7. Name checks (2026-12-12)

- "Corporate Silence Index": no exact-name index found by web search. Related but different uses:
  "corporate silence" research on firms not speaking on social issues (marketing/management
  literature) and an index of companies' use of restrictive (silencing) clauses for workers. The
  term is therefore not established for disclosure-omission measurement, but "corporate silence" is an
  existing concept in other fields; this must be acknowledged when using the name.
- "SILENCE AI": no product, tool or framework of that name found for disclosure analysis. Common words;
  trademark status not checked (not legal advice).

## 8. Bias and limitations of the search

Database coverage gaps (§2); English-only; one automated screener; reliance on titles for most
stage-2 decisions; recent preprints (2025–2026) may be under-represented in Crossref; the
assistant's own knowledge guided targeted searches, which risks confirmation bias toward
well-known accounting/finance papers.
