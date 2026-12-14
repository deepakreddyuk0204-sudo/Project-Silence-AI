# Research Integrity Audit (2026-12-12)

| Rule | Evidence | Status |
|---|---|---|
| Real, traceable data | SEC/FDIC only; provenance.jsonl with URL, SHA-256, time; checksum test | met |
| No fabricated data/results | all metrics produced by scripts into `results/` and `experiments/registry.jsonl`; documents quote those files | met |
| No fabricated citations | 95 references verified via Crossref/arXiv/ACL; 4 unverifiable excluded; first-author guard; summaries labelled by basis (52 "known" flagged for researcher check) | met, with flagged caveat |
| Synthetic data isolated | synthetic strings only in unit tests; temporary synthetic annotation files used for functional tests were deleted; semi-synthetic benchmark labelled exploratory | met |
| Omission ≠ accusation | evidence cards list alternative explanations; peer-common described as common cause, not legitimacy | met |
| Extraction failure ≠ omission | gated in all detectors and CSI; tested | met |
| No future information in features | filing-date splits with label maturity; rolling prior-only peers; training-only transforms; tests | met in v3 (v1/v2 violated this; corrected and documented) |
| Protocol frozen; changes documented | protocol committed before outcomes; errata; PROTOCOL-CHANGE-1…16 | met |
| Post-hoc changes transparent | v1 and v2 results preserved; all changes made after seeing earlier results are labelled as such | met |
| Negative results reported | H1/H4/H5 and secondary null; SVB negative; SOD recall weakness | met |
| AI labels not presented as human | 0 human labels; API rejects AI-like annotator ids; evaluator filters them | met |
| No overclaiming of novelty | novelty assessment cites closest prior art | met |
| Researcher contribution not overstated | activity log left for researcher; contribution statement marks pending items | met |
| No publishing / paid services | nothing pushed, deployed or purchased | met |
| Untrusted content treated as data | parser never executes content; frontend uses textContent | met |

Residual risks: forking-paths concern from three analysis versions (mitigated by preserving all versions
and because conclusions did not change); summaries of classic papers partly from model knowledge;
section-boundary checks not yet done by a human.
