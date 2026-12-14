# Practical Exercises (do these WITHOUT AI help; record them in docs/RESEARCHER_ACTIVITY_LOG.md)

## A. Pen-and-paper (solutions in EXERCISE_SOLUTIONS.md)
1.1 Compute cos((3,0,4), (0,5,0)).
2.1 Why does Jaccard miss that "loans" and "lending" are related? What would catch it?
3.1 Compute the scikit-learn smoothed idf of a word appearing in every one of N documents.
4.1 What does BM25's length normalisation become when b = 0?
5.1 A unit has sentences of 100 and 300 characters with best cosines 0.9 and 0.5. Compute r and m and the label.
6.1 Training values {0, 0, 1, 2}: compute mid-rank and left ECDF at 0, 1 and 5.
7.1 One of six equally weighted CSI components is missing: coverage and renormalised weights?
8.1 β = 0.0534, SE = 0.105: odds ratio and 95% CI.
12.1 Holm-adjust p = (0.02, 0.04, 0.30).

## B. Code reading
B1 In `matcher.py`, find where a relocated sentence is defined. Why are inside and outside best matches
computed separately?
B2 In `classifier.py`, why does `peer_context` exclude peers labelled `extraction_failure`?
B3 In `build_panel.py`, why is the failure window truncated at the next 10-K filing?
B4 In `run_panel_experiments.py`, list every object fitted on training data only.

## C. Hands-on (run in the terminal)
C1 `make test`. Change `retained_semantic` in `configs/default.yaml` to 0.85 in a copy of the repo, re-run
`make detect`, and explain how the label counts change. Revert.
C2 Open http://127.0.0.1:8000 (`make api`), choose PNC FY2023, and explain from the evidence cards why
its CSI is 94.
C3 Pick 10 rows of `results/data_quality/risk_section_boundary_spotcheck.csv`, open the SEC documents and
check the first and last unit of each Risk Factors section. Record any boundary errors.
C4 Annotate 20 development items with the annotation tool, then run `make evaluate-annotations --split dev`.

## D. Extension (genuine independent contribution)
D1 Add a financial-domain sentence encoder as an alternative and compare label counts (do not change the
frozen primary results; register it as a new experiment).
D2 Implement an NLI retention check for units labelled `insufficient_evidence`.
D3 Write a short memo (1 page) on whether the null result could be a power problem: how many test events
would be needed to detect ΔAUC = 0.02?
