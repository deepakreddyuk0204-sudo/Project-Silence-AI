# SILENCE AI — Complete Learning Handbook (v1.0, 2026-12-12)

All 50 chapters follow one template: **Idea** (plain language) · **Definition** · **Example** ·
**In SILENCE AI** (where it is used, with file paths) · **Mistakes** · **Exercise** · **Check** (answer
hidden under "Answer") · **Reading** (well-known, verifiable resources — check the current edition).
Formulas are developed in `MATHEMATICS_HANDBOOK.md`; code in `CODE_WALKTHROUGH.md`; more exercises in
`PRACTICAL_EXERCISES.md` (solutions in `EXERCISE_SOLUTIONS.md`).

---
# Part I — Programming and data foundations

## 1. Python fundamentals
**Idea.** Python runs instructions line by line; code is organised into functions (reusable steps) and
modules (files). A *virtual environment* is a private set of installed libraries for one project.
**Definition.** A module is a `.py` file; a package is a folder of modules with `__init__.py`; `import`
loads them. Type hints (`def f(x: int) -> str`) document expected types.
**Example.** `from silence_ai.utilities.io import sha256_file` imports one function from the `io` module of
the `utilities` sub-package.
**In SILENCE AI.** The installable package `src/silence_ai/` (declared in `pyproject.toml`); `.venv`
created by `uv`; scripts in `scripts/` import the package.
**Mistakes.** Running scripts with the system Python instead of `.venv/bin/python` (missing libraries);
editing installed copies instead of the source.
**Exercise.** Run `.venv/bin/python -c "import silence_ai, sys; print(sys.executable)"` and explain the path.
**Check.** Why does the project pin Python 3.13 rather than the system's 3.15?
<details><summary>Answer</summary>Scientific libraries (PyTorch etc.) had reliable builds for 3.13; see DECISIONS D-001.</details>
**Reading.** The official Python tutorial (docs.python.org).

## 2. Data structures and algorithms
**Idea.** Choose containers that make the common operation fast: sets for "is X in here?", dicts for
"look up by key", sorted arrays for "find the position".
**Definition.** Set membership is on average O(1); list membership is O(n); binary search on a sorted array
is O(log n).
**Example.** Dropped XBRL concepts are `S_prev - S_cur` — a set difference — in `scripts/build_panel.py`.
**In SILENCE AI.** Sets of concepts and sentence IDs; `np.searchsorted` (binary search) for the rolling
365-day peer window (`build_panel.py`) and for the empirical CDF (`silence_index/csi.py`).
**Mistakes.** Testing membership in a list inside a loop over 148,000 drops (minutes instead of seconds).
**Exercise.** Time `x in list` vs `x in set` for 1 million integers.
**Check.** What does `np.searchsorted(sorted_values, v, side="left")` return?
<details><summary>Answer</summary>The number of values strictly less than v (the insertion index on the left).</details>
**Reading.** *Introduction to Algorithms* (Cormen et al.), chapters on hashing and searching.

## 3. Object-oriented programming
**Idea.** A class bundles data with the functions that act on it. A *fitted* object remembers what it learned.
**Definition.** Classes define attributes and methods; `@dataclass` generates constructors for data holders.
**Example.** `CorporateSilenceIndex(components).fit(train).transform(any_rows)` — fit learns the training
percentiles; transform applies them anywhere.
**In SILENCE AI.** `SECClient`, `EmbeddingStore`, `TfidfModel`, `CorporateSilenceIndex`, `ECDF`, `Preprocessor`,
`MLPConfig`.
**Mistakes.** Calling `fit` on test data ("re-fitting"), which leaks information.
**Exercise.** Read `Preprocessor.fit` and list the attributes it stores.
**Check.** Why is fitting separate from transforming?
<details><summary>Answer</summary>So that learned quantities come only from training data and are applied unchanged to validation/test data.</details>
**Reading.** Python documentation on classes and `dataclasses`.

## 4. API fundamentals
**Idea.** Programs talk over HTTP: a client sends a request to a URL; the server returns a status code and
data (often JSON).
**Definition.** Status codes: 200 OK, 404 not found, 422 invalid input, 429 too many requests, 503 service
(data) unavailable. A User-Agent identifies the client.
**Example.** `GET https://data.sec.gov/submissions/CIK0000719739.json` returns SVB's filing history.
**In SILENCE AI.** Client side: `ingestion/sec_client.py` (rate limiting, retries, back-off); server side:
`backend/app.py` (FastAPI routes; 503 when pipeline outputs are missing).
**Mistakes.** Ignoring rate limits (SEC allows at most 10 requests/s; the project uses 4); retrying a 403
aggressively; returning 404 when data are merely not yet generated.
**Exercise.** Use the browser to open `/api/health` on the running app and read the JSON.
**Check.** Why does the client sleep longer after a 403?
<details><summary>Answer</summary>SEC uses 403 when it considers access automated or too fast; backing off respects the policy instead of trying to evade it.</details>
**Reading.** MDN Web Docs: HTTP; FastAPI documentation; SEC "Accessing EDGAR Data".

# Part II — Finance and reporting

## 5. Financial statements
**Idea.** Three statements describe a company: what it owns and owes (balance sheet), what it earned
(income statement) and how cash moved (cash-flow statement).
**Definition.** Assets = liabilities + equity. Net income = revenues − expenses. For banks, deposits are
liabilities and loans are assets.
**Example.** A bank with assets of 211.8bn and equity of 16.0bn has equity/assets = 7.6%.
**In SILENCE AI.** Controls built in `build_panel.py`: ln(assets), equity/assets, ROA, loans/deposits,
prior loss, asset growth; outcome Y1 from next year's `NetIncomeLoss`.
**Mistakes.** Mixing per-share values (USD/share) with totals; comparing per-share dividends across a stock
split (the v2 dividend-cut error).
**Exercise.** Compute ROA for net income 1.5bn and assets 200bn.
**Check.** Why can a 4-for-1 stock split look like a 75% dividend cut?
<details><summary>Answer</summary>Dividends per share fall by a factor of four while total dividends are unchanged; the baseline must be split-adjusted.</details>
**Reading.** Any introductory financial accounting textbook; bank-specific: the FDIC's guide to call reports.

## 6. Corporate reporting and the 10-K
**Idea.** US listed companies file an annual report (10-K) with a fixed structure; Item 1A lists material
risks.
**Definition.** 10-K Parts I–IV; Item 1A Risk Factors (Regulation S-K Item 105); Item 7 MD&A; Item 8
financial statements; exhibits (e.g. Exhibit 13 = annual report incorporated by reference).
**Example.** Wells Fargo's 10-K Item 1A says the risk factors are in the "Risk Factors" section of the annual
report (Exhibit 13).
**In SILENCE AI.** `preprocessing/sections.py` searches the 10-K and Exhibit 13; `collect_filings.py` fetches
both.
**Mistakes.** Treating a cross-reference sentence as the whole Risk Factors section.
**Exercise.** Open one 10-K index page on EDGAR and identify each document type.
**Check.** Why are 10-K/A amendments excluded from comparisons?
<details><summary>Answer</summary>They usually contain only Part III or exhibits; comparing them with full 10-Ks would create false omissions (DECISIONS D-007).</details>
**Reading.** SEC: "How to Read a 10-K"; Regulation S-K Item 105.

## 7. SEC EDGAR
**Idea.** EDGAR is the SEC's public database of filings with free programmatic access.
**Definition.** Submissions API (company filing list), filing index pages, Archives (documents), XBRL company
facts (all tagged facts) and frames (one concept for all companies in a period).
**Example.** The frame `us-gaap/Deposits/USD/CY2019Q4I` lists every entity's deposits at end-2019.
**In SILENCE AI.** `filings.py`, `collect_filings.py`, `collect_panel.py`, `xbrl.py`; provenance in
`data/metadata/provenance.jsonl`.
**Mistakes.** Assuming the current filing list is complete for large filers (older pages must be fetched).
**Exercise.** Find SVB's NT 10-Q filing of May 2023 in the submissions data.
**Check.** Why was First Republic Bank not in EDGAR's periodic filings?
<details><summary>Answer</summary>It was a bank without a holding company and filed its Exchange Act reports with the FDIC.</details>
**Reading.** SEC "EDGAR Application Programming Interfaces" documentation.

## 8. HTML and XBRL parsing
**Idea.** HTML is a tree of elements; inline XBRL hides machine-readable tags inside it; company facts list
every tagged number with the filing that reported it.
**Definition.** Block elements (p, div, tr) form paragraphs; `ix:header` holds hidden XBRL context; each fact
has concept, unit, period (start/end), value and accession number.
**Example.** Two filings both report FY2019 net income; each report carries its own accession number.
**In SILENCE AI.** `html_parser.py` (blocks, tables, page splits), `xbrl.py` (facts, renames),
`build_panel.py` (concept sets per filing; fiscal period from the SEC `reportDate`).
**Mistakes.** Treating source-code newlines as paragraph breaks; taking the latest fact date as the fiscal
year (both happened and were fixed).
**Exercise.** Load one company-facts file and list the concepts reported in one accession.
**Check.** Why use only facts carrying the filing's own accession number?
<details><summary>Answer</summary>To see what that filing reported at the time, not later restatements (point-in-time data).</details>
**Reading.** XBRL International "XBRL for beginners"; SEC Inline XBRL guidance.

## 9. Data engineering
**Idea.** Keep raw downloads untouched, derive cleaned and processed data in steps, and make every step
repeatable.
**Definition.** Layers: raw → interim → processed; manifests with checksums; idempotent (re-running gives the
same result) and resumable steps.
**Example.** An interrupted download leaves a `.part` file that is ignored; the next run starts it again.
**In SILENCE AI.** `data/raw`, `data/interim`, `data/processed`, `data/metadata`; `utilities/io.py`
(`atomic_write_bytes`); the Makefile.
**Mistakes.** Editing raw files; overwriting outputs without keeping versions (superseded results are kept).
**Exercise.** Delete one cached filing and re-run `make pilot-data`; confirm only that file is downloaded.
**Check.** What does the SHA-256 in the manifest prove?
<details><summary>Answer</summary>That the local file is byte-for-byte the one downloaded and recorded.</details>
**Reading.** Kleppmann, *Designing Data-Intensive Applications* (data lineage and reproducibility themes).

## 10. SQL and databases
**Idea.** Tables are joined on keys and summarised by groups; pandas does the same in Python.
**Definition.** `JOIN` ↔ `merge`; `GROUP BY` ↔ `groupby`; Parquet is a column-oriented file format.
**Example.** `SELECT cik, fiscal_year, COUNT(*) FROM 'data/processed/panel_drops.parquet' GROUP BY 1, 2;`
(DuckDB can query Parquet directly).
**In SILENCE AI.** pandas merges/groupbys throughout `scripts/`; DuckDB installed for ad-hoc SQL.
**Mistakes.** Many-to-many joins that silently duplicate rows.
**Exercise.** Write the DuckDB query that counts idiosyncratic drops per fiscal year.
**Check.** What is the pandas equivalent of `LEFT JOIN`?
<details><summary>Answer</summary>`df1.merge(df2, on=key, how="left")`.</details>
**Reading.** DuckDB documentation; pandas user guide ("Merge, join, concatenate").

# Part III — Mathematics and statistics

## 11. Probability
**Idea.** Probability measures how likely events are; base rates matter when events are rare.
**Definition.** P(A|B) = P(A∩B)/P(B). Base rate = share of positives.
**Example.** 67 adverse outcomes in 928 test firm-years: base rate 7.2%; a model flagging 10% of banks
cannot be right on most flags unless it ranks very well.
**In SILENCE AI.** Rare outcomes explain why PR-AUC and calibration are reported alongside ROC-AUC.
**Mistakes.** Interpreting a high-looking accuracy on rare events (always predicting "no event" scores 93%).
**Exercise.** If 7% are positive and a test flags 20% with recall 0.8, what is precision?
**Check.** Why is ROC-AUC insensitive to the base rate?
<details><summary>Answer</summary>It compares rankings of positives against negatives, not counts.</details>
**Reading.** Blitzstein & Hwang, *Introduction to Probability*.

## 12. Statistics
**Idea.** Estimate an effect, quantify uncertainty, and avoid fooling yourself with many tests.
**Definition.** Confidence interval, p-value, clustered standard errors, multiple-testing correction, effect size
(see MATHEMATICS §8–15).
**Example.** H1: OR 1.05, 95% CI 0.86–1.29 — compatible with a 14% decrease or a 29% increase in odds.
**In SILENCE AI.** `scripts/run_panel_experiments.py` (clustered logit, bootstrap, Holm).
**Mistakes.** Reading p > 0.05 as "proved no effect"; testing many variants and reporting the best.
**Exercise.** MATHEMATICS exercise 8.1 and 12.1.
**Check.** Why cluster by bank?
<details><summary>Answer</summary>Repeated years of the same bank are correlated; ignoring that understates uncertainty.</details>
**Reading.** Wooldridge, *Introductory Econometrics*; Angrist & Pischke, *Mostly Harmless Econometrics*.

## 13. Linear algebra
**Idea.** Text becomes vectors; comparing many texts is a matrix product.
**Definition.** Matrix product (A·Bᵀ)ᵢⱼ = aᵢ·bⱼ; norms; normalisation.
**Example.** 600 earlier sentences × 4,000 later sentences → a 600×4,000 similarity matrix in one product.
**In SILENCE AI.** `S = A @ B.T` in `matcher.py`; sparse products for Jaccard/TF-IDF/BM25 in `lexical.py`.
**Mistakes.** Building dense matrices for huge vocabularies (use sparse matrices).
**Exercise.** Compute the 2×2 cosine matrix for a = (1,0), b = (0.6,0.8) against themselves.
**Check.** Why is a sparse matrix used for word counts?
<details><summary>Answer</summary>Almost all word counts are zero; storing only non-zeros saves memory and time.</details>
**Reading.** Strang, *Introduction to Linear Algebra*; 3Blue1Brown "Essence of linear algebra".

# Part IV — Natural language processing

## 14. NLP overview
**Idea.** NLP turns text into representations a computer can compare or classify.
**Definition.** Representations: bags of words, TF-IDF, embeddings; tasks: similarity, classification,
retrieval, inference.
**Example.** "Rates may rise" vs "interest rates could increase": low word overlap, high meaning similarity.
**In SILENCE AI.** Lexical (word-level) and semantic (embedding) similarity are compared side by side.
**Mistakes.** Assuming one representation is "the truth"; reporting superiority without human labels.
**Exercise.** Find a unit labelled "rephrased" and compare its Jaccard and cosine scores.
**Check.** When is lexical matching better than semantic matching?
<details><summary>Answer</summary>When exact deletion matters and the text is boilerplate-heavy — the semi-synthetic benchmark showed lexical methods recover deleted text better.</details>
**Reading.** Jurafsky & Martin, *Speech and Language Processing* (online draft).

## 15. Text preprocessing
**Idea.** Clean text before comparing it: same characters, no hidden content, sensible sentence boundaries.
**Definition.** Unicode normalisation (NFKC), whitespace collapsing, removal of hidden/script content,
sentence splitting, lower-casing and stop-word removal for lexical methods.
**Example.** "U.S. economy slowed." must stay one sentence; "Inc." and "N.A." are handled by the
abbreviation rule.
**In SILENCE AI.** `normalise_text`, `split_sentences` (`html_parser.py`), `tokenize` (`lexical.py`).
**Mistakes.** Splitting at every full stop; keeping invisible characters (zero-width spaces, soft hyphens) that break matching.
**Exercise.** Run `split_sentences` on a paragraph containing "U.S." and "Inc."
**Check.** Why are sentences shorter than 25 characters merged into the previous one?
<details><summary>Answer</summary>Very short fragments are usually headings or splitting artefacts and add noise to matching.</details>
**Reading.** Python `unicodedata` documentation; NLTK book chapter on text processing.

## 16. Tokenisation
**Idea.** Split text into units: whole words for lexical methods, sub-word pieces for transformers.
**Definition.** Word tokenisation (regular expressions); WordPiece/BPE sub-word tokenisation with a fixed
vocabulary; maximum sequence length (MiniLM: 256 word pieces).
**Example.** "securitization" may become several word pieces.
**In SILENCE AI.** `tokenize` (lexical); the Sentence-Transformer's own tokenizer; sentences longer than 256
word pieces are truncated (a documented limitation).
**Mistakes.** Embedding whole long paragraphs (truncation hides later text) — the project embeds sentences.
**Exercise.** Count word pieces for a 120-word sentence using the model tokenizer.
**Check.** Why does the project embed sentences, not paragraphs?
<details><summary>Answer</summary>To stay within the 256-piece limit and to align evidence at sentence level.</details>
**Reading.** Hugging Face course, "Tokenizers" chapter.

## 17. TF-IDF
**Idea.** Weight words by how distinctive they are. **Definition / maths.** MATHEMATICS §3.
**Example.** "LIBOR" outweighs "risk" by about 3.6× in the worked example.
**In SILENCE AI.** `TfidfModel` (`lexical.py`), fitted on FY ≤ 2019 text (`run_detection.py`).
**Mistakes.** Fitting the IDF on all years (leakage).
**Exercise.** MATHEMATICS 3.1. **Check.** What is the IDF of a word in every document (smoothed)?
<details><summary>Answer</summary>1.</details>
**Reading.** Manning, Raghavan & Schütze, *Introduction to Information Retrieval*, ch. 6.

## 18. Cosine similarity
**Idea / maths.** MATHEMATICS §1. **Example.** (1,2,0) vs (2,1,1) → 0.73.
**In SILENCE AI.** Normalised embeddings; `S = A @ B.T`; thresholds 0.80 (retained) and 0.62/0.68 (omission
/ abstention band).
**Mistakes.** Comparing cosines from different models as if on one scale.
**Exercise.** MATHEMATICS 1.1. **Check.** What does a cosine of 0 mean?
<details><summary>Answer</summary>Orthogonal vectors: no shared direction.</details>
**Reading.** *Introduction to Information Retrieval*, ch. 6.

## 19. Embeddings
**Idea.** A trained encoder maps text to a point in space where similar meanings are close.
**Definition.** f: text → ℝ³⁸⁴ for MiniLM; trained by others on sentence-pair objectives.
**Example.** "We may lose deposits" and "Deposit outflows could occur" land close together.
**In SILENCE AI.** `embeddings.py`; model pinned to revision 1110a243…; caches verified by text hash.
**Mistakes.** Saying the project trained the encoder — it did not; it is frozen.
**Exercise.** Embed three sentences and compute their cosine matrix.
**Check.** Why pin the model revision?
<details><summary>Answer</summary>A model updated upstream could change every similarity silently; pinning makes results reproducible.</details>
**Reading.** Reimers & Gurevych (2019), Sentence-BERT; sentence-transformers documentation.

# Part V — Neural networks and transformers

## 20. Neural networks
**Idea.** A neural network is a stack of simple functions: multiply by weights, add a bias, apply a
non-linearity; repeat. Training adjusts the weights.
**Definition.** A layer computes h = σ(Wx + b). ReLU σ(z) = max(0, z). Dropout randomly zeroes units during
training to reduce overfitting. Parameters = all entries of every W and b.
**Example.** 16 inputs (10 variables plus missing-value indicators) → 16 → 8 → 1 output has (16·16+16) + (16·8+8) + (8·1+1) = 272 + 136 + 9 = **417**
parameters — the exact count saved in `models/mlp_panel_y1_adverse/mlp_config.json`.
**In SILENCE AI.** `src/silence_ai/models/mlp.py` (`_build`): hidden units (16, 8), ReLU, dropout 0.2, trained
from random initialisation. The controls-only MLP has 12 inputs and 353 parameters.
**Mistakes.** Using a big network on 1,441 training rows with 49 events (it memorises); calling a 417-parameter
MLP "deep learning" in a way that suggests more than it is.
**Exercise.** Compute the parameter count for 12 → 16 → 8 → 1.
**Check.** Why is the network deliberately tiny?
<details><summary>Answer</summary>Few rows and very few positive events: capacity must be small, or the model fits noise.</details>
**Reading.** Goodfellow, Bengio & Courville, *Deep Learning*, ch. 6 (free online).

## 21. PyTorch
**Idea.** PyTorch stores numbers in tensors, builds models from modules and computes gradients automatically.
**Definition.** `torch.tensor`, `nn.Module`/`nn.Sequential`, `optimizer.step()`, devices (`cpu`, `mps` on
Apple silicon); `model.train()` vs `model.eval()` switch dropout on and off.
**Example.** `loss = loss_fn(model(Xb), yb); loss.backward(); opt.step()` is one training step.
**In SILENCE AI.** `train_mlp` and `predict_mlp` (`models/mlp.py`); device chosen in `utilities/device.py`.
**Mistakes.** Forgetting `opt.zero_grad()` (gradients accumulate); predicting in train mode (dropout active).
**Exercise.** In `train_mlp`, mark the forward pass, loss, backward pass, optimiser step and validation pass.
**Check.** Why is validation wrapped in `torch.no_grad()`?
<details><summary>Answer</summary>No gradients are needed for evaluation; it saves memory and prevents accidental updates.</details>
**Reading.** PyTorch "Learn the Basics" tutorial (pytorch.org).

## 22. Backpropagation
**Idea.** To improve a weight, you need to know how the loss changes when it changes: the gradient. The chain
rule passes that information backwards layer by layer.
**Definition.** For loss L(f(g(x))), ∂L/∂x = ∂L/∂f · ∂f/∂g · ∂g/∂x. Autograd records operations in the forward
pass and applies the chain rule in reverse.
**Example.** For y = w·x and L = (y − t)², ∂L/∂w = 2(y − t)·x.
**In SILENCE AI.** `loss.backward()` in `train_mlp` — no hand-written gradients.
**Mistakes.** Thinking backpropagation is a learning algorithm by itself (it computes gradients; the optimiser
uses them).
**Exercise.** With w = 0.5, x = 2, t = 2, compute the gradient and the new w after one step with learning rate 0.1.
**Check.** What would make all gradients zero for a ReLU unit?
<details><summary>Answer</summary>Its input being negative for every example ("dead ReLU"): the slope of max(0, z) is 0 there.</details>
**Reading.** Nielsen, *Neural Networks and Deep Learning*, ch. 2 (free online).

## 23. Loss functions
**Idea.** The loss is the number training tries to reduce; it should match what you care about.
**Definition.** Binary cross-entropy L = −[y log p + (1 − y) log(1 − p)]. With `pos_weight` w, positive terms
are multiplied by w (here w = negatives/positives in the training split).
**Example.** 49 events among 1,441 training rows → w ≈ 28: missing an event costs about 28 times more.
**In SILENCE AI.** `BCEWithLogitsLoss(pos_weight=...)` in `models/mlp.py`; logistic regression minimises the
same loss plus an L2 penalty.
**Mistakes.** Reading weighted-loss probabilities as calibrated risks (weighting inflates them — see ch. 39).
**Exercise.** Compute BCE for y = 1, p = 0.1 and for y = 0, p = 0.1.
**Check.** Why use `BCEWithLogitsLoss` rather than a sigmoid followed by `BCELoss`?
<details><summary>Answer</summary>It combines both in a numerically stable way (avoids log(0) for extreme logits).</details>
**Reading.** Murphy, *Probabilistic Machine Learning: An Introduction*, logistic regression chapter.

## 24. Optimisation
**Idea.** Take repeated small steps downhill on the loss; stop when validation performance stops improving.
**Definition.** AdamW: adaptive step sizes with decoupled weight decay. Learning rate = step size. Early
stopping: keep the weights with the best validation loss; stop after `patience` epochs without improvement.
**Example.** lr 0.001, weight decay 0.001, batch 256, up to 400 epochs, patience 30 (`MLPConfig`).
**In SILENCE AI.** `train_mlp` saves the best state and its training history (`mlp_history.json`).
**Mistakes.** Early-stopping on the test set (leakage); comparing runs with different seeds as if identical.
**Exercise.** Plot `train_loss` and `val_loss` from one `mlp_history.json`; mark the stopping epoch.
**Check.** What does a falling training loss with a rising validation loss mean?
<details><summary>Answer</summary>Overfitting: the model is learning training-specific noise.</details>
**Reading.** Loshchilov & Hutter (2019), "Decoupled Weight Decay Regularization" (ICLR).

## 25. Transformers
**Idea.** A transformer reads all words at once and lets every word look at every other word to build
context-aware representations.
**Definition.** Layers of multi-head self-attention plus feed-forward blocks, with residual connections and
layer normalisation; encoders (BERT-style) produce token vectors that can be pooled into sentence vectors.
**Example.** In "the bank raised rates", the vector for "bank" is shaped by "rates" (finance, not river).
**In SILENCE AI.** MiniLM is a small transformer encoder (6 layers, 384-dimensional output); used frozen.
**Mistakes.** Assuming a transformer "understands" regulation; it encodes statistical patterns of language.
**Exercise.** Read the model card of `sentence-transformers/all-MiniLM-L6-v2` and note its training data.
**Check.** Why can a transformer tell "rates" in "interest rates" from "rates" in "tax rates" while TF-IDF cannot?
<details><summary>Answer</summary>Its token vectors depend on context through attention; TF-IDF counts the same word identically everywhere.</details>
**Reading.** Vaswani et al. (2017), "Attention Is All You Need"; Jay Alammar, "The Illustrated Transformer".

## 26. Attention mechanisms
**Idea.** Attention is a learned weighted average: each word decides how much to draw from every other word.
**Definition.** Attention(Q, K, V) = softmax(QKᵀ/√d)·V. Multi-head attention runs several of these in parallel.
**Example.** Three tokens with scores (2, 1, 0) → softmax weights ≈ (0.67, 0.24, 0.09).
**In SILENCE AI.** Inside the encoder only; the project does not inspect or interpret attention weights.
**Mistakes.** Treating attention weights as explanations of a decision (contested in the literature).
**Exercise.** Compute softmax of (1, 1, 1) and of (3, 0, 0).
**Check.** Why divide by √d?
<details><summary>Answer</summary>Dot products grow with dimension; scaling keeps the softmax from saturating.</details>
**Reading.** Bahdanau, Cho & Bengio (2015); Jain & Wallace (2019), "Attention is not Explanation".

## 27. FinBERT
**Idea.** Language models further trained on financial text can represent finance vocabulary better.
**Definition.** "FinBERT" names several BERT models adapted to finance (e.g. Araci 2019; Huang, Wang & Yang
2023), mostly fine-tuned for sentiment classification.
**Example.** "Impairment" and "charge-off" are frequent in bank filings but rare in general text.
**In SILENCE AI.** Not used. A domain encoder is listed as future work; results with MiniLM may not transfer.
**Mistakes.** Using a sentiment classifier's embeddings as a similarity model without validation.
**Exercise.** Write down how you would test whether a finance encoder improves omission detection (hint: the
human-annotated held-out set, not the panel outcome).
**Check.** Why was a general encoder chosen first?
<details><summary>Answer</summary>A well-documented sentence-similarity model, small enough for a laptop, with a fixed revision; a sentiment model is trained for a different task.</details>
**Reading.** Araci (2019) arXiv:1908.10063; Huang, Wang & Yang (2023), *Contemporary Accounting Research*.

## 28. Sentence Transformers
**Idea.** Train an encoder so that sentences with similar meaning get nearby vectors, then compare by cosine.
**Definition.** Siamese/bi-encoder: both sentences go through the same encoder independently; a pooled vector
per sentence; trained on pairs (paraphrases, question–answer pairs) with contrastive objectives.
**Example.** 600 × 4,000 sentence comparisons need only 4,600 encodings, not 2.4 million pair encodings.
**In SILENCE AI.** `semantic_detection/embeddings.py` (batch encoding, cache keyed by text hash, revision check).
**Mistakes.** Using a cross-encoder for all pairs (accurate but far too slow at this scale).
**Exercise.** Encode two paraphrases and two unrelated sentences; compare the four cosines.
**Check.** What is the trade-off between bi-encoders and cross-encoders?
<details><summary>Answer</summary>Bi-encoders are fast and cacheable but less precise; cross-encoders read both sentences together and are slower.</details>
**Reading.** Reimers & Gurevych (2019); Wang et al. (2020), "MiniLM" (NeurIPS).

## 29. Semantic similarity
**Idea.** Meaning-level similarity survives rewording — but generic boilerplate also looks similar to many
sentences.
**Definition.** Cosine between sentence embeddings; in SILENCE AI a sentence is "retained" at ≥ 0.80; a unit
with low similarity everywhere (< 0.62) is an omission candidate; 0.62–0.68 abstains.
**Example.** The SVB "reopening of offices" passage had a mean best similarity of 0.57 (< 0.62) anywhere in the
later filing and 0% of its sentences retained → potential omission.
**In SILENCE AI.** `matcher.py` and `classifier.py`; semi-synthetic benchmark: SOD recall of deleted text 0.061
versus TF-IDF 0.944, because deleted bank boilerplate often has close paraphrases elsewhere.
**Mistakes.** Concluding "semantic is better" without human labels; the benchmark shows a trade-off.
**Exercise.** Find two potential omissions and judge whether the text really disappeared.
**Check.** Why does a conservative detector suit an investigative tool?
<details><summary>Answer</summary>False accusations of omission are costly; abstaining and flagging fewer, better-evidenced cases is safer — at the price of recall.</details>
**Reading.** Cer et al. (2017), "SemEval-2017 Task 1: Semantic Textual Similarity".

# Part VI — Machine learning

## 30. Anomaly detection
**Idea.** Find observations that are unusual compared with a reference population.
**Definition.** Methods range from percentiles and z-scores to isolation forests and autoencoders. "Unusual" is
always relative to a reference set.
**Example.** A drop rate at the 95th percentile of 2015–2020 filings is unusual for that period.
**In SILENCE AI.** The CSI is a transparent percentile score (ECDF of training-period components), not a learned
anomaly model; the reference is eligible filings before 2021.
**Mistakes.** Re-fitting the reference on all years, so the "unusual" threshold uses future data.
**Exercise.** Compute the mid-rank percentile of 5 in (1, 3, 5, 5, 9).
**Check.** Why choose percentiles over z-scores here?
<details><summary>Answer</summary>The components are skewed with many zeros; percentiles are robust and comparable across components.</details>
**Reading.** Chandola, Banerjee & Kumar (2009), "Anomaly Detection: A Survey", *ACM Computing Surveys*.

## 31. Supervised learning
**Idea.** Learn a function from examples with known answers, then predict answers for new examples.
**Definition.** Features X, label y, model f; fit on training data, choose settings on validation, judge once on test.
**Example.** X = financial ratios + omission measures for a bank-year; y = next-year loss or failure.
**In SILENCE AI.** L2 logistic regression, histogram gradient boosting and the MLP (`run_panel_experiments.py`).
**Mistakes.** Features computed with information from after the filing date (leakage) — ruled out by design.
**Exercise.** List the seven control variables (`CONTROLS` in `temporal_risk/panel_models.py`; they become 12 model
inputs once missing-value indicators are added) and say when each becomes known.
**Check.** Why is logistic regression the primary model?
<details><summary>Answer</summary>It is transparent, stable with few events, and gives interpretable coefficients for hypothesis tests.</details>
**Reading.** James, Witten, Hastie & Tibshirani, *An Introduction to Statistical Learning* (free online).

## 32. Unsupervised learning
**Idea.** Find structure without labels — groups, directions of variation, unusual points.
**Definition.** Clustering, dimensionality reduction (PCA), density estimation.
**Example.** PCA on six CSI components: the first component's loadings become a set of weights.
**In SILENCE AI.** CSI weights are equal (primary) or PCA-derived (sensitivity), both without outcome labels; a
learned non-negative logit weighting is reported separately because it uses labels.
**Mistakes.** Choosing component weights by looking at test-set outcomes.
**Exercise.** Read the PCA weights in `results/panel/` and compare them with equal weights.
**Check.** Why keep the primary CSI label-free?
<details><summary>Answer</summary>So that testing it against outcomes is a genuine test, not a circular one.</details>
**Reading.** *An Introduction to Statistical Learning*, unsupervised learning chapter.

## 33. Temporal modelling
**Idea.** With data over time, you must never let the future leak into the past.
**Definition.** Panel data (entities × years); chronological splits; label maturity (a label is usable only after
its outcome is observable); point-in-time features.
**Example.** A FY2020 10-K filed in March 2021 has an outcome known only in 2022 — it cannot be in a training set
that ends on 2021-01-01.
**In SILENCE AI.** v3 splits by filing date with label maturity (MATHEMATICS §16; `build_panel.py`).
**Mistakes.** Splitting by fiscal year only (labels of late training years were observed during validation).
**Exercise.** Assign three example filings (filed 2020-03, 2021-02, 2023-04) to splits.
**Check.** Why does the association test (H1) use the full sample?
<details><summary>Answer</summary>H1 is an in-sample association test with clustered errors, not an out-of-sample prediction; purging only shrank power (council round 2).</details>
**Reading.** Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (time-series cross-validation).

## 34. Financial distress prediction
**Idea.** Accounting ratios have predicted corporate failure for decades; any new signal must beat them.
**Definition.** Altman (1968) Z-score; Ohlson (1980) O-score; Shumway (2001) hazard models; for banks,
capital, asset quality, earnings and liquidity ratios (e.g. Cole & White 2011).
**Example.** Low equity/assets and a prior loss raise next-year loss risk.
**In SILENCE AI.** Controls: ln(assets), equity/assets, ROA, loans/deposits, a loss in the current year, asset growth
and a flag for at least two years of history.
They reach a test ROC-AUC of 0.851 alone — the bar omission measures failed to raise.
**Mistakes.** A weak baseline that makes any new feature look useful.
**Exercise.** Explain why a strong baseline makes the null result more informative, not less.
**Check.** Why is net loss only a proxy for distress?
<details><summary>Answer</summary>Many banks with a loss year recover; true failures are rare (three linked SEC-registrant failures).</details>
**Reading.** Altman (1968), *Journal of Finance*; Shumway (2001), *Journal of Business*.

## 35. Model training
**Idea.** Training is a controlled procedure: fixed data split, fixed seeds, saved settings and weights.
**Definition.** Train on training data; choose hyper-parameters on validation; refit nothing on test; record runs.
**Example.** Each run appends to `experiments/registry.jsonl` with features, settings and metrics, including failures.
**In SILENCE AI.** Seeds in configs; MLP weights and configs in `models/`; TF-IDF model in `models/tfidf_pilot.pkl`.
**Mistakes.** Re-running until a good result appears and reporting only that run.
**Exercise.** Count the registry entries and identify one superseded run.
**Check.** Why are failed and superseded runs kept?
<details><summary>Answer</summary>To make selective reporting visible and allow audit of every decision.</details>
**Reading.** `MODEL_TRAINING_GUIDE.md` in this folder.

## 36. Hyper-parameter optimisation
**Idea.** Settings not learned from data (regularisation, depth) are chosen by validation performance.
**Definition.** Grid search over a small set; select by validation ROC-AUC; ties go to the simpler model.
**Example.** Logistic C ∈ {0.001, 0.01, 0.1, 1, 10}; gradient boosting learning rate ∈ {0.03, 0.1} × depth ∈ {2, 3}.
**In SILENCE AI.** `fit_l2_logit` (`temporal_risk/panel_models.py`); GBM loop in `run_panel_experiments.py`.
A fixed C = 1 sensitivity uses no validation labels at all.
**Mistakes.** Large searches with only four validation events — selection becomes noise (a stated limitation).
**Exercise.** Explain why a fixed-C sensitivity is useful with four validation events.
**Check.** In scikit-learn 1.10, what parameter replaces C in `LogisticRegression`?
<details><summary>Answer</summary>`alpha` = 1/C (the project's wrapper handles the conversion).</details>
**Reading.** Bergstra & Bengio (2012), "Random Search for Hyper-Parameter Optimization", *JMLR*.

## 37. Model evaluation
**Idea.** Use several metrics, because each answers a different question.
**Definition.** ROC-AUC (ranking), PR-AUC (ranking when positives are rare), Brier score (probability accuracy),
calibration (do 10% predictions come true 10% of the time?), recall at 10% false-positive rate (MATHEMATICS §10).
**Example.** Controls: ROC-AUC 0.851, PR-AUC 0.397, Brier 0.058 on 928 test bank-years (67 events).
**In SILENCE AI.** `metrics()` in `panel_models.py`; ROC/calibration figure in `results/figures/`.
**Mistakes.** Reporting ROC-AUC alone for rare events; comparing models on different samples.
**Exercise.** Read the model comparison table and rank models by PR-AUC instead of ROC-AUC.
**Check.** What PR-AUC does a random model achieve?
<details><summary>Answer</summary>About the base rate — here roughly 0.07.</details>
**Reading.** Saito & Rehmsmeier (2015), "The Precision-Recall Plot Is More Informative than the ROC Plot…", *PLOS ONE*.

## 38. Statistical significance of model comparisons
**Idea.** Two AUCs differ a little on any sample; the question is whether the difference exceeds sampling noise.
**Definition.** Paired bootstrap: resample banks (clusters) with replacement, recompute both AUCs on the same
resample, collect the differences; the CI is the 2.5–97.5 percentiles (MATHEMATICS §11).
**Example.** H4: ΔAUC +0.0023, 95% CI −0.0079 to +0.0122, p = 0.703.
**In SILENCE AI.** `clustered_bootstrap_auc_diff` (2,000 resamples).
**Mistakes.** Bootstrapping rows instead of banks; reporting the exploratory MLP comparison (p = 0.001) as confirmatory.
**Exercise.** Explain why the MLP comparison, though "significant", does not support H4.
**Check.** Why resample banks rather than bank-years?
<details><summary>Answer</summary>Years within a bank are correlated; resampling rows understates uncertainty.</details>
**Reading.** Efron & Tibshirani, *An Introduction to the Bootstrap*.

## 39. Model calibration
**Idea.** A model can rank well but give probabilities that are systematically too high or too low.
**Definition.** Reliability curve: bin predictions, plot mean prediction against observed frequency; Brier score
combines calibration and sharpness.
**Example.** The MLP trained with a positive-class weight over-predicts risk — its probabilities sit above the diagonal.
**In SILENCE AI.** Calibration panel of `panel_roc_calibration_y1_adverse.png`; logistic models are better calibrated.
**Mistakes.** Using weighted-loss outputs as real probabilities; recalibrating on test data.
**Exercise.** Describe how you would recalibrate on the validation split (Platt scaling or isotonic regression).
**Check.** Does calibration change ROC-AUC?
<details><summary>Answer</summary>No — a monotone recalibration keeps the ranking, so ROC-AUC is unchanged; Brier can improve.</details>
**Reading.** Niculescu-Mizil & Caruana (2005), "Predicting Good Probabilities with Supervised Learning" (ICML).

## 40. Explainable AI
**Idea.** Show why a result came out as it did, in terms a reviewer can check.
**Definition.** Intrinsic explanations (transparent models, additive scores), post-hoc explanations (SHAP, LIME),
evidence-based explanations (show the source text).
**Example.** SVB FY2022 CSI 54.1 = 13.0 (omission share) + 7.8 + 6.3 + 11.1 + 11.9 + 4.1 points.
**In SILENCE AI.** `explainability/evidence.py` (evidence cards, rule fired, alternatives, document links);
exact additive CSI contributions in the API and UI.
**Mistakes.** Presenting a statistical explanation as a causal one ("the bank hid X because…").
**Exercise.** Open an evidence card and list every piece of information a reviewer could verify independently.
**Check.** Why are alternative explanations shown with each flagged omission?
<details><summary>Answer</summary>Because an omission is an investigative signal; benign explanations (risk resolved, moved, merged) must be considered.</details>
**Reading.** Molnar, *Interpretable Machine Learning* (free online); Rudin (2019), *Nature Machine Intelligence*.

## 41. SHAP
**Idea.** Share a prediction among features fairly, using a game-theory rule (Shapley values).
**Definition.** A feature's Shapley value is its average marginal contribution over all orders of adding features;
contributions sum to prediction minus baseline.
**Example.** For a linear model with independent features, SHAP for feature j = βⱼ(xⱼ − mean xⱼ).
**In SILENCE AI.** Not needed for the CSI: it is a weighted sum, so the per-component points shown are already
an exact additive decomposition. SHAP could explain the GBM, which was not a confirmatory model.
**Mistakes.** Reading SHAP values as causal effects; ignoring correlated features.
**Exercise.** Show that for CSI = Σ wᵢ·100·Fᵢ(xᵢ), the contribution of component i is wᵢ·100·Fᵢ(xᵢ).
**Check.** When is SHAP expensive?
<details><summary>Answer</summary>For non-linear models with many features — exact Shapley values need exponentially many feature subsets; approximations are used.</details>
**Reading.** Lundberg & Lee (2017), "A Unified Approach to Interpreting Model Predictions" (NeurIPS).

# Part VII — Research practice

## 42. Research methodology
**Idea.** Decide what you will test, and how, before seeing the answer.
**Definition.** Pre-registration (frozen protocol), confirmatory vs exploratory analyses, primary outcome,
multiple-testing control, threats to validity (internal, external, construct, statistical-conclusion).
**Example.** H1, H4 and H5 were the confirmatory family with Holm correction; all three were null.
**In SILENCE AI.** `research/research_protocol.md` (frozen, with dated errata); `DECISIONS.md`
(PROTOCOL-CHANGE-1…16 with reasons).
**Mistakes.** Changing the definition after seeing results without saying so — the project records every change
and keeps superseded results.
**Exercise.** Pick one PROTOCOL-CHANGE entry and classify it as a correction or a design change.
**Check.** Why must later versions run after earlier results were seen be disclosed?
<details><summary>Answer</summary>Analysis choices made with knowledge of results can bias them; readers need to judge that risk.</details>
**Reading.** Nosek et al. (2018), "The preregistration revolution", *PNAS*.

## 43. Research ethics
**Idea.** Public data still affect real organisations and people; claims must be fair and supported.
**Definition.** No accusations of intent; alternative explanations; transparent AI assistance; respect for data
providers' terms; no personal data beyond what filings contain.
**Example.** The project calls a flag a "potential omission" and lists benign reasons alongside it.
**In SILENCE AI.** `docs/AI_ASSISTANCE_DISCLOSURE.md`, `docs/RESEARCH_INTEGRITY_AUDIT.md`, the language rules in
CLAUDE.md; the FDIC website that refused automated access was not worked around.
**Mistakes.** Headlines like "AI catches banks hiding risks".
**Exercise.** Rewrite "SVB concealed liquidity risk" as an evidence-based statement supported by this project.
**Check.** Why is SVB not used as evidence that the method works?
<details><summary>Answer</summary>It was chosen knowing it failed (hindsight selection), and its CSI was mid-ranked anyway.</details>
**Reading.** UK Research Integrity Office, *Code of Practice for Research*.

## 44. Reproducibility
**Idea.** Someone else, with the same inputs and code, should get the same outputs.
**Definition.** Lockfiles, seeds, pinned model revisions, data manifests with checksums, scripted pipelines,
experiment registries, archived superseded results.
**Example.** `uv.lock` fixes library versions; the embedding cache refuses vectors from another model revision.
**In SILENCE AI.** Makefile targets; `data/metadata/*manifest*`; `experiments/registry.jsonl`; `results/*_superseded/`;
run manifest `data/processed/run_manifest_detection.json`.
**Mistakes.** Hand-editing result tables; undocumented manual steps.
**Exercise.** Follow `INDEPENDENT_REBUILD_GUIDE.md` for one stage and compare checksums.
**Check.** What is the difference between reproducibility and replicability?
<details><summary>Answer</summary>Reproducibility: same data and code give the same result. Replicability: new data give a consistent result.</details>
**Reading.** National Academies (2019), *Reproducibility and Replicability in Science*.

# Part VIII — Software engineering

## 45. Backend development
**Idea.** A backend serves data and enforces rules; the browser only displays what it is given.
**Definition.** Routes (URL → function), input validation, error codes, middleware, caching.
**Example.** `/api/evidence/{unit_id}` returns 404 for an unknown unit and 503 if pipeline outputs are missing.
**In SILENCE AI.** `backend/app.py`: FastAPI; `TrustedHostMiddleware` (localhost only); Origin check on writes;
annotation writes disabled unless enabled with a token; file lock with revision numbers; mtime-keyed caches.
**Mistakes.** Returning placeholder data when real outputs are missing (the API never does).
**Exercise.** Call `/api/health` and one route that returns 503 after temporarily renaming its input (restore it!).
**Check.** Why 503 and not 500 when outputs are missing?
<details><summary>Answer</summary>The service is working but its data are unavailable until the pipeline runs; 500 means a server bug.</details>
**Reading.** FastAPI documentation ("Tutorial – User Guide"); OWASP API Security Top 10.

## 46. Frontend development
**Idea.** The frontend turns API data into pages, charts and forms — and must never execute text from filings.
**Definition.** HTML (structure), CSS (presentation), JavaScript (behaviour); DOM; `textContent` inserts text
safely, `innerHTML` parses markup (an injection risk).
**Example.** A filing sentence containing `<script>` is shown as literal characters.
**In SILENCE AI.** `frontend/app.js` (hash routes, SVG charts, `textContent` only); `annotate.js` (pagination, token
field); the portfolio site (`portfolio/`, generated by `scripts/build_portfolio.py`).
**Mistakes.** Building HTML strings from untrusted data; loading third-party scripts.
**Exercise.** Find every place `app.js` creates elements and confirm none uses `innerHTML` with API data.
**Check.** Why is the frontend "no-build" (no Node.js)?
<details><summary>Answer</summary>Node.js is not installed on the primary machine; vanilla JS served by FastAPI avoids a toolchain (BLOCKERS.md).</details>
**Reading.** MDN Web Docs: DOM, `textContent`, Content Security Policy.

## 47. Git and GitHub
**Idea.** Git records snapshots of the project so you can see, compare and restore every change.
**Definition.** Commit, branch, diff, log; `.gitignore`; remote repositories (GitHub) receive commits only on push.
**Example.** `git log --oneline` shows each milestone; `git show <commit>:<file>` recovers an earlier version.
**In SILENCE AI.** Local commits at milestones; raw/processed data and secrets are ignored; nothing is pushed
without the researcher's approval (CLAUDE.md rule 10).
**Mistakes.** Committing large data or keys; rewriting shared history.
**Exercise.** Use `git log -- research/research_protocol.md` to list every change to the protocol.
**Check.** Why commit `uv.lock` but not `data/raw/`?
<details><summary>Answer</summary>The lockfile is small and defines the environment; raw data are large and re-downloadable from recorded URLs with checksums.</details>
**Reading.** *Pro Git* (Chacon & Straub), free at git-scm.com.

## 48. Docker and deployment
**Idea.** A container packages code with its environment so it runs the same elsewhere.
**Definition.** Dockerfile (build recipe), image, container, docker-compose (several services).
**Example.** `deployment/Dockerfile` installs the locked environment and starts the API.
**In SILENCE AI.** Written but **not executed** (Docker absent); the app runs locally only; no public deployment
without approval.
**Mistakes.** Exposing an annotation endpoint publicly; baking secrets into images.
**Exercise.** Read the Dockerfile and list what would need checking before a public deployment.
**Check.** Why does the API restrict hosts to localhost?
<details><summary>Answer</summary>It is a local research tool; host restriction blocks DNS-rebinding and accidental exposure.</details>
**Reading.** Docker documentation, "Get started".

# Part IX — Putting it together

## 49. The complete SILENCE AI architecture
**Idea.** Every number on screen can be traced back through the pipeline to an SEC document.
**Definition.** Collect → parse → locate sections → embed and compare → classify (with peer context) → XBRL
omissions → CSI → panel outcomes and models → evidence API → UI and reports.
**Example.** SVB potential omission → evidence card → earlier 10-K link (SEC Archives URL) → SHA-256 in the manifest.
**In SILENCE AI.** `README.md` diagram; `CODE_WALKTHROUGH.md` in order; Makefile targets.
**Mistakes.** Explaining the system from the UI downwards; start from the data.
**Exercise.** Draw the data flow from an SEC URL to an evidence card, naming the script and file at each step.
**Check.** Where does the peer-context relabelling happen, and what does it store?
<details><summary>Answer</summary>In `classifier.py`'s peer context step; the pre-context label is kept as `label_sod_raw`.</details>
**Reading.** `FINAL_PROJECT_REPORT.md`; `docs/CSI_METHODOLOGY.md`.

## 50. Independent reproduction
**Idea.** Rebuilding the project yourself is the best evidence that you understand it.
**Definition.** Reproduce stage by stage, compare outputs with the recorded checksums and results, and log what you
did yourself.
**Example.** Re-run `make pilot-data` and `make features`; compare the label counts with the detection summary.
**In SILENCE AI.** `INDEPENDENT_REBUILD_GUIDE.md`; record your own work in `docs/RESEARCHER_ACTIVITY_LOG.md` and
`RESEARCHER_CONTRIBUTION_WORKBOOK.md`.
**Mistakes.** Copying commands without checking outputs; claiming work you did not do.
**Exercise.** Rebuild one table from `results/` with your own script and compare it with the generated version.
**Check.** What should you do if your rebuild gives a different number?
<details><summary>Answer</summary>Investigate and document the cause (data version, seed, library version); never silently replace the recorded result.</details>
**Reading.** This folder's `LEARNING_ROADMAP.md` for the order of study.
