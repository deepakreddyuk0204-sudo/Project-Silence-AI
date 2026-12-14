# Dataset Card: SILENCE AI Pilot Disclosure Corpus and XBRL Bank Panel (v0.1, 2026-12-12)

**Motivation.** Study what US banking organisations stop disclosing in Form 10-K Risk Factors and XBRL
financial data, and whether this relates to later adverse outcomes.

**Composition.**
- Pilot: 105 original 10-K filings (FY2014–2025) of 9 SEC registrants (JPMorgan Chase, Bank of America,
  Citigroup, Wells Fargo, Goldman Sachs, Morgan Stanley, U.S. Bancorp, PNC, SVB Financial Group), with
  24 Exhibit 13 annual reports; 14,649 Risk Factors units; 428,950 narrative sentences; 13,218 unit
  comparisons across 96 consecutive filing pairs.
- Panel: XBRL company facts of 674 registrants (bank SIC codes + GS, MS) screened from 1,161 entities
  reporting deposits; 6,210 10-K firm-years; 3,807 eligible firm-years FY2015–2024; 145,016 classified
  concept drops; outcomes from next-year 10-Ks and the FDIC failures API (3 linked failures).

**Collection.** Official SEC EDGAR endpoints (submissions, filing indexes, Archives, XBRL company facts and
frames) and the FDIC BankFind API, 2026-12-12, generic declared User-Agent, ≤ 4 requests/s, SHA-256
provenance for every file.

**Preprocessing.** HTML → blocks (lxml), Risk Factors located by documented rules, sentences split by a
rule-based splitter, embeddings from a frozen MiniLM Sentence-Transformer.

**Labels.** Detector outputs only (no human labels yet). Outcomes: next-year net loss or failure (Y1);
dividend cut (Y2).

**Uses.** Research on disclosure change; teaching. **Not** for making accusations, investment advice or
automated supervisory decisions.

**Licensing.** SEC EDGAR filings and FDIC data are public US government information; the original
documents are not redistributed in the repository (only manifests with URLs and checksums). Derived data
can be regenerated with `make reproduce`.

**Biases and limitations.** See `docs/KNOWN_LIMITATIONS.md` (hindsight pilot selection, current SIC codes,
few failures, rule-based extraction, no human ground truth).

**Maintenance.** Independent researcher; versions tracked by git commits and `CHANGELOG.md`.
