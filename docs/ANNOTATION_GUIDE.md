# SILENCE AI — Annotation Guide (v1.0, 2026-12-12)

This guide defines how a human annotator decides what happened to a piece of an earlier 10-K's
Risk Factors section in the next year's 10-K. The labels are the ground truth for the detection
hypotheses (H2, H3, H6, H7). **Labels must reflect your own reading of the filings.** Do not look at
the detector predictions (`annotation_sample_v1_predictions.csv`) before you finish annotating.

## 1. What you are given (one item)

| Field | Meaning |
|-------|---------|
| `earlier_text` | One unit (a paragraph or a bold risk-factor headline) from the Risk Factors section of the earlier 10-K. |
| `risk_category`, `risk_headline` | Section heading and risk-factor title the unit sat under. |
| `closest_semantic_1..3` | The three sentences of the **whole later filing** most similar in meaning (a retrieval aid, not an answer). `[Risk Factors]` / `[elsewhere in filing]` shows where each sits; the number is a retrieval score — ignore it when judging. |
| `closest_lexical_1..3` | The three sentences with the most word overlap. |
| `earlier_filing_url`, `later_filing_primary_url`, `later_filing_ex13_url` | Official SEC documents. Open them whenever the candidates are not conclusive (use the browser's find function). |

## 2. Labels (choose exactly one)

| Label | Use when | Typical evidence |
|-------|----------|------------------|
| `unchanged` | The same information appears in the later Risk Factors with substantially the same wording. | Near-verbatim sentence(s). |
| `rephrased` | The same information appears in the later Risk Factors but is reworded. | Different wording, same facts/risk. |
| `renamed` | The same item appears under a new name/term (e.g. a metric, programme, regulator or segment renamed). | Old term replaced by new term, content continues. |
| `relocated` | The same information is now in a different section (MD&A, Business, notes, Exhibit 13). | Found outside Risk Factors. |
| `reduced_detail` | Some of the information remains but material specifics were removed (numbers, examples, qualifiers). | Partial match. |
| `legitimately_discontinued` | The information is gone **and** there is a clear legitimate reason visible in the filings: the event ended (e.g. a completed acquisition, LIBOR cessation after June 2023, end of a pandemic-specific programme), a business was sold, a rule no longer applies. Record the reason. | Later filing states the event concluded, or the subject no longer exists. |
| `regulatory_or_standard_change` | The change follows a change in reporting rules or accounting standards (e.g. 2020 SEC amendments to Item 105, CECL adoption). | Industry-wide change, rule reference. |
| `potential_omission` | The information is absent from the entire later filing and **no** legitimate reason is visible in the filings. This is an investigative signal, **not** an allegation. | No counterpart anywhere after searching the full filing. |
| `extraction_failure` | The earlier text is not genuinely a Risk Factors unit (table fragment, page header, text from another section) or the later filing could not be read. | Garbled or out-of-section text. |
| `insufficient_evidence` | You cannot decide even after opening the filings. | — |

Decision order: (1) Is the earlier unit valid text? If not → `extraction_failure`. (2) Search the
candidates and, if needed, the full later filing. Found with same wording in Risk Factors →
`unchanged`; reworded → `rephrased`/`renamed`; elsewhere → `relocated`; partially → `reduced_detail`.
(3) Not found: is there a visible legitimate reason → `legitimately_discontinued` or
`regulatory_or_standard_change`; otherwise `potential_omission`. (4) Still unsure → `insufficient_evidence`.

## 3. Other fields

- `human_confidence`: 1 = guess, 2 = fairly sure, 3 = certain.
- `evidence_location`: where the counterpart was found (e.g. "later 10-K, Item 7, p. 54") or "not found".
- `alternative_explanation`: any plausible innocent reason (always consider one).
- `annotator_id`: a pseudonym (e.g. `R1`). Never your real name if the data are to be shared.
- `annotation_status`: `annotated` or `skipped`.

## 4. Rules

1. Judge the information, not the wording: rephrasing is not omission.
2. Search the **whole** later filing before choosing `potential_omission`.
3. Never infer intent. An omission label says only that the information is not present.
4. Do not use information published after the later filing's date to decide a label (except to
   understand what an event was); the question is what the filings themselves contain.
5. Development items (`split = dev`) may be discussed and used to calibrate detector thresholds;
   held-out items must be labelled independently and are used once for final metrics.
6. If two people annotate, they work independently; agreement (Cohen's κ) is computed before any
   adjudication.

## 5. Worked examples from the pilot data (AI-assistant illustration, not ground truth)

- *JPMorgan FY2014 → FY2015*, cybersecurity unit "If personal, confidential or proprietary
  information of customers or clients ... were to be mishandled or misused ..." — the later filing
  contains the same sentence with an inserted clause ("or others ... in situations where, for
  example, ...") → `rephrased` (same risk, reworded).
- *PNC FY2022 → FY2023*, "The scheduled cessation of LIBOR presents risks ..." — no counterpart; USD
  LIBOR ceased in June 2023 and many peers dropped similar text → likely `legitimately_discontinued`
  (reason: benchmark ceased), to be confirmed by the annotator.
- *SVB FY2020 → FY2021*, "We cannot ensure that the proposed Boston Private acquisition will be
  completed." — the acquisition closed in 2021 → likely `legitimately_discontinued`.

## 6. How to annotate

Either (a) use the web interface (`make api`, then open http://127.0.0.1:8000/annotate.html), which
writes each label to `data/annotations/human_annotations.jsonl`, or (b) fill the empty columns of
a copy of `data/annotations/annotation_sample_v1.csv` and save it as
`data/annotations/human_annotations_<annotator>.csv`. Then run `make evaluate-annotations`.
