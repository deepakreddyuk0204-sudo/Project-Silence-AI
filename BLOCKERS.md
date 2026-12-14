# BLOCKERS

Each entry: date found, blocker, impact, workaround, what would unblock it.

| Date | Blocker | Impact | Workaround / status |
|------|---------|--------|---------------------|
| 2026-12-12 | Node.js / npm not installed | React/Next.js frontend cannot be built | Static HTML/CSS/vanilla-JS frontend served by FastAPI (no build step). Install Node 20+ to build a React version later. |
| 2026-12-12 | Docker not installed | `docker compose` deployment cannot be tested locally | Dockerfile and compose file written but marked *not executed*. |
| 2026-12-12 | No LaTeX distribution (pdflatex/latexmk) and no pandoc | Paper PDF and handbook PDF/DOCX cannot be compiled locally | LaTeX source is Overleaf-compatible; compile on Overleaf or install MacTeX. HTML editions generated with Python where possible. |
| 2026-12-12 | No independent human annotators | Omission-detection precision/recall against human ground truth cannot be measured; inter-annotator agreement impossible | Annotation guide, frozen sample and annotation tool delivered; researcher must annotate. Semi-synthetic perturbation benchmark reported separately. |
| 2026-12-12 | OpenAlex API returned HTTP 429 on first probe | Reduced literature-database coverage | Use Crossref + Semantic Scholar; retry OpenAlex with polite pool. |
