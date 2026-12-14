# Independent Rebuild Guide
Goal: rebuild a minimal SILENCE AI yourself, without AI help, to prove understanding. Keep your code in a
separate folder (e.g. `rebuild/`) and compare outputs with the project.

1. **Fetch one filing pair.** Write a 30-line script that downloads two consecutive 10-Ks of one bank from
   EDGAR (declare a User-Agent, sleep between requests) and saves them with SHA-256.
2. **Extract text.** Use BeautifulSoup or lxml to get paragraphs; locate "Item 1A" and "Item 1B" by regex.
   Compare your section length with `data/interim/corpus_pilot/filings.parquet` (`risk_chars`).
3. **Sentence matching.** Split into sentences; compute Jaccard best matches; then embeddings with
   `sentence-transformers` and cosine best matches. Compare with `sentence_matches_pilot.parquet`.
4. **Classify.** Implement the five core rules (unchanged/rephrased/relocated/reduced/omission) yourself from
   MATHEMATICS §5; compare label counts for that pair with `unit_comparisons_pilot.parquet`.
5. **XBRL drops.** Load the bank's company facts; build concept sets per accession; compute the drop rate for
   one year; compare with `panel_firm_years.parquet`.
6. **One logistic regression.** Fit next-year loss on ROA and equity/assets for 2015–2019 filings; evaluate
   AUC on 2023+ filings.
7. **Write up** differences you found and why (record in RESEARCHER_ACTIVITY_LOG.md).
