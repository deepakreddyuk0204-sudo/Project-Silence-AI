# Researcher: Read This First

1. **What exists**: a working, tested pipeline on real SEC data; a web UI; documented negative results;
   a literature review with 95 verified references; a working paper draft; learning materials.
2. **What the results say**: in a 553-bank XBRL panel, omission measures did **not** predict next-year
   losses/failures beyond financial ratios (H1, H4, H5 not supported). Detection accuracy is unknown
   until you annotate.
3. **Most important next step (only you can do it)**: annotate the 100 development items, then the
   300 held-out items (`docs/ANNOTATION_GUIDE.md`, `make api` → /annotate.html). Without this, H2/H3/H6/H7
   cannot be tested.
4. **Prior art you must read**: Masson & Montariol (2020), Lyle, Riedl & Siano (2023), Beatty, Cheng &
   Zhang (2019). The project does not claim to be the first omission detector.
5. **Honesty about AI assistance**: Claude Code wrote the code and documents. Record what you do
   yourself in `docs/RESEARCHER_ACTIVITY_LOG.md`; use `learning/` to master every part before
   presenting it as your work (`learning/RESEARCHER_CONTRIBUTION_WORKBOOK.md`).
6. **Decisions to review**: `research/research_protocol.md` (sign-off box), `DECISIONS.md`,
   `data/metadata/failure_links.csv`.
7. **Do not**: publish the repo, deploy the API publicly, or submit the paper before reviewing it.
