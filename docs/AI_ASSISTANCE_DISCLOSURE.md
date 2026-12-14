# AI Assistance Disclosure

SILENCE AI is an independent research project of a single researcher. It is **not** affiliated with,
supervised by, reviewed by or endorsed by any university (including Anglia Ruskin University, where
the researcher is an MBA student, and Erasmus University Rotterdam, where the researcher hopes to
apply). It has not been peer reviewed or published.

## Tool used
Claude Code (Anthropic), model Claude Opus 5.5, operated from the Claude desktop app on the
researcher's MacBook Pro, session of 2026-12-12 (including an unattended overnight period requested by
the researcher). The researcher also configured two AI "judges" (OpenAI Codex and Google Antigravity,
via the researcher's own subscriptions) through the `/boss` review workflow; they reviewed Claude's work
and proposed corrections, which Claude verified before applying (see `docs/COUNCIL_REVIEW.md`).

## What Claude did (substantial)
- Designed the architecture, research protocol, hypotheses' operationalisation, sampling and
  evaluation design (based on the researcher's written brief).
- Wrote essentially all source code, scripts, tests, the web interface and configuration.
- Ran all data collection from SEC EDGAR and the FDIC API, all parsing, model inference, training,
  experiments and statistical tests.
- Ran the literature searches, screening, reference verification, and wrote the literature review,
  novelty assessment, documentation, paper draft and learning handbooks.
- Made and recorded engineering and methodological decisions (`DECISIONS.md`).

## What the researcher did (as recorded at the time of writing)
- Conceived the project idea, research question, hypotheses and the detailed brief (master prompt).
- Chose the tools, approved the AI-review workflow, and authorised unattended development.
- **Everything else the researcher does must be recorded by the researcher in
  `docs/RESEARCHER_ACTIVITY_LOG.md`.** Claude has not marked any task as independently completed by the
  researcher.

## Models used inside the system
- `sentence-transformers/all-MiniLM-L6-v2`: pretrained by others, used frozen (inference only).
- TF-IDF, BM25, Jaccard, keyword baselines: no learned weights except TF-IDF IDF (training years).
- Logistic regression, gradient boosting and a small PyTorch MLP: trained by Claude's code on the
  project's data (the MLP from random initialisation).
- No commercial LLM is used to produce any label, score or result in the pipeline.

## Labels
No human annotation exists yet. Detector outputs are model outputs. No AI-generated label is stored as
a human annotation; the API rejects annotator IDs that look like AI systems.

## How to describe this work honestly
Suggested wording for CVs/applications: "Independent research project (AI-assisted: implementation and
documentation produced with Claude Code under my direction). I designed the research question and
specification, [list only what you have personally verified, modified or extended]."
