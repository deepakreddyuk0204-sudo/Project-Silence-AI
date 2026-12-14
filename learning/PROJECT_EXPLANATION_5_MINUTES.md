# SILENCE AI in 5 minutes
1. **Problem (45 s).** Disclosure theory says silence can be informative but also costly to interpret. Prior
   work shows that changes in 10-K text matter (Cohen, Malloy & Nguyen 2020) and that risk factors are added
   and removed (Lyle, Riedl & Siano 2023); detecting omitted risks has been proposed (Masson & Montariol 2020).
2. **What I built (90 s).** A pipeline on official SEC data: it finds the Risk Factors section (including
   annual reports filed as Exhibit 13), compares every earlier sentence with the whole later filing using a
   sentence-embedding model and lexical baselines, and assigns one of eight classes with an "insufficient
   evidence" option. For XBRL data it finds discontinued financial items, recognising renamed items and
   industry-wide waves. A Corporate Silence Index combines these into a 0–100 score with exact explanations.
3. **How I tested it (60 s).** A protocol frozen before outcomes; 674 banks; outcome = next-year net loss or
   failure; strict time-based splits; firm-clustered statistics; Holm correction.
4. **Results (60 s).** No support for association (OR 1.05), incremental prediction (ΔAUC 0.002) or the
   persistence hypothesis. SVB did not go silent before failing — it added risk language. Detection accuracy
   still needs human annotation, which I am doing.
5. **Integrity and AI (45 s).** Two AI reviewers found real errors (e.g. look-ahead in peer comparisons,
   double-counted failures); I corrected them and kept every version. Claude Code wrote most of the code; my
   role and what I have verified myself are documented.
