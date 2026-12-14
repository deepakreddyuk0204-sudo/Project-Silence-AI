# Contributing
1. `make setup && make test` must pass before and after changes.
2. Never commit raw filings, secrets or model weights (see `.gitignore`).
3. Any methodological change after the protocol freeze goes in `DECISIONS.md` with date and reason,
   stating whether test-period results had been seen.
4. Do not hand-edit anything in `results/` or `experiments/registry.jsonl`.
5. Human annotations only in `data/annotations/human_annotations*`; never AI-generated labels.
6. Mark AI-assisted contributions in commit messages.
