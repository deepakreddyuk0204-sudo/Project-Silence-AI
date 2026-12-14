# Literature Review: Corporate Disclosure Omissions, Textual Change and Financial Risk

Version 1.0, 2026-12-12. Prepared with the project's AI coding assistant for the author (Deepak Reddy). Citation keys refer
to `research/references.bib` (all verified against Crossref, arXiv or ACL Anthology). Where a summary
rests on the AI assistant's general knowledge rather than a retrieved abstract, `literature_matrix.csv` marks it
`known`; the researcher should read those papers before relying on specific details. Search coverage
has documented gaps (`systematic_search_protocol.md`).

## 1. Why omissions matter: theoretical foundations

**Information asymmetry.** Akerlof [`akerlof1970`] showed that when buyers cannot observe quality,
markets can unravel through adverse selection. Corporate disclosure is the main mechanism through which
managers reduce asymmetry with investors; reviews of the empirical literature [`healy2001`,
`beyer2010`] document that disclosure affects liquidity, cost of capital [`lambert2007`] and the
information environment. If disclosure reduces asymmetry, then the *removal* of previously disclosed
information is, in principle, an increase in asymmetry — the starting intuition of SILENCE AI.

**Voluntary and discretionary disclosure theory.** Unravelling arguments [`grossman1981`,
`milgrom1981`] predict that silence is interpreted adversely, so managers disclose. Yet equilibrium
non-disclosure arises when disclosure is costly — for instance because it reveals proprietary
information [`verrecchia1983`] — or when investors are uncertain whether the manager is informed at
all [`dye1985`, `jung1988`; reviewed in `verrecchia2001`]. These models imply that an omission is a
*noisy* signal: it can reflect bad news, proprietary costs, or simply the absence of anything to
report. This is why SILENCE AI treats omission as an investigative signal and always lists innocent
explanations.

**Signalling and agency.** Disclosure choices can be read as signals [`spence1973`] and are made by
agents whose incentives may diverge from those of shareholders [`jensen1976`]. Survey evidence shows
managers manage disclosure around performance targets and sometimes delay bad news [`graham2005`];
capital-market evidence is consistent with withholding of bad news [`kothari2009`], while litigation
risk pushes towards pre-emptive disclosure of bad news [`skinner1994`]. The "incomplete revelation
hypothesis" [`bloomfield2002`] adds that information which is costly to extract is less completely
impounded in prices — automated detection of omissions lowers that extraction cost.

**Mandatory disclosure context.** Item 1A Risk Factors (Regulation S-K) has been mandatory in 10-Ks
since fiscal 2005, but its content is largely at management's discretion. Research on the economics of
disclosure regulation [`leuz2016`] emphasises that rule changes themselves change what firms report.
Lengthy, boilerplate risk factors persist partly because courts and regulators reward them
[`boilerplate2020`], and litigation risk drives more updating [`nelson2016`]. Both observations mean that
*removing* a risk factor is a deliberate act with legal consequences — but also that industry-wide
removals can be triggered by regulation or by events ending (e.g. LIBOR cessation).

## 2. Stopping disclosure: evidence on "silence"

The closest empirical analogue to SILENCE AI's numerical side is research on firms that *stop*
disclosing. Firms that stop quarterly earnings guidance tend to have poorer performance and experience
a deteriorating information environment [`chen2011`, `houston2010`]; after guidance stops, analysts'
research becomes more valuable [`guidancestop2023`]. Depoers & Jeanjean [`withholding2012`] directly
study the decision to stop disclosing previously disclosed quantitative items in annual reports —
conceptually very close to XBRL concept discontinuation — using manual coding of French reports.
Linguistic "non-answers" in conference calls provide a within-call measure of disclosure refusal
[`gow2021`]. In a different institutional setting, strategic non-disclosure of philanthropy can itself
be informative [`quietgiving2026`]. Together these studies show that silence is measurable and can carry
information, but they rely on voluntary channels (guidance, calls) or manual coding.

## 3. Comparing a firm's disclosures over time

Brown & Tucker [`brown2011`] measured year-over-year modification of MD&A text with vector-space
similarity and found that modifications track economic change but have become less informative. Cohen,
Malloy & Nguyen [`cohen2020`] showed that firms that substantively change their 10-K/10-Q language
subsequently underperform, and that markets are slow to notice ("Lazy Prices"). Peterson, Schmardebeck
& Wilks [`peterson2015`] used the similarity of accounting-policy text over time as a measure of
consistency. Dyer, Lang & Stice-Lawrence [`dyer2017`] documented with topic models how 10-Ks became
longer, stickier and more boilerplate, with risk-factor topics a major driver. These document-level
similarity measures establish *that* text changes matter, but they do not separate deletion from
rephrasing, relocation, or parsing artefacts — the gap SILENCE AI's unit-level taxonomy targets.

Within Item 1A specifically, risk-factor disclosures are informative about firm risk
[`campbell2014`]; increases in risk disclosure raise investors' risk perceptions [`kravet2013`]; more
specific disclosures draw stronger reactions [`hope2016`]; updates follow exogenous shocks such as data
breaches [`cyberrf2022`]; and ordering/prominence predicts adverse outcomes [`prominence2026`].
Most relevant here, **Beatty, Cheng & Zhang** [`beatty2019`] distinguish new, discontinued and
continuing risk factors, and **Lyle, Riedl & Siano** [`lyle2023`] identify individual risk-factor
headings and use string similarity across adjoining years to measure additions and *removals*,
finding that both lower the variance risk premium. Topic models have also been used to discover risk
types within risk disclosures [`bao2014`], and theory explains why risk disclosure affects the cost of
capital [`heinle2017`]. A review of the field is [`rfreview2021`].

## 4. Detecting omissions with NLP

Masson & Montariol [`masson2020`] defined the task of **detecting omitted risk factors** in annual
reports. Working with European (French) annual reports, they extracted risk sentences with a fine-tuned
FlauBERT encoder and a document-level LSTM, clustered risk types, compared a report's risk distribution
with that of same-sector, same-year reports, and evaluated with *synthetic* omissions. This is the
closest NLP prior art found. SILENCE AI differs in comparing each firm with its own prior filing,
searching the entire later filing (so relocated content is not mislabelled), adding explicit
extraction-failure and abstention classes, extending to XBRL numerical concepts, and testing
predictive value. Outside finance, natural language inference has been used to check whether one text
supports another [`laban2022`, built on corpora such as `williams2018`], and recent work measures
omission-induced misleadingness of language-model answers [`omissionlm2026`]; these suggest an NLI-based
retention check as future work.

Semantic similarity methods underpinning SILENCE AI are established: Transformers [`vaswani2017`],
BERT [`devlin2019`], Sentence-BERT for efficient sentence embeddings [`reimers2019`], small distilled
encoders such as MiniLM [`wang2020minilm`], and contrastive alternatives [`gao2021`]. Lexical baselines
include BM25 [`robertson2009`] and TF-IDF. Financial-domain models exist [`araci2019`, `huang2023`].
Surveys of textual analysis in accounting and finance [`loughran2016`, `bochkay2023`,
`gentzkow2019`] stress measurement validity — a reason SILENCE AI reports lexical and semantic results
side by side and does not claim superiority without human labels.

## 5. Text and financial distress, particularly for banks

Distress prediction began with accounting ratios — discriminant analysis [`altman1968`], logit models
[`ohlson1980`], hazard models with market variables [`shumway2001`] and dynamic distress models
[`campbell2008`]. For banks, early-warning models use CAMELS-type ratios [`cole2012`]; neural networks
have long been tested [`tam1992`]; recent work is reviewed in [`bankfailreview2024`]. Text adds
information: MD&A language predicts going-concern problems [`mayew2015`]; deep learning on 10-K text
improves bankruptcy prediction [`mai2019`]; readability and tone ambiguity relate to borrowing costs and
information hoarding [`ertugrul2017`, `li2008`, `lo2017`]. In banking specifically, text-based
emerging-risk measures predicted bank failures before 2008 [`hanley2019`], and negative annual-report
sentiment is associated with delisting, lower dividend payment and losses among US banks
[`gandhi2019`]. Bank risk disclosures relate to credit ratings and stock performance
[`bankrisk2020`, `rmdisc2017`]. The 2023 failures of SVB and Signature produced contagion that was
stronger for banks with similar balance sheets [`svbbank2026`].

## 6. XBRL and numerical disclosure

Mandatory XBRL tagging changed the information environment [`xbrlwave2012`]. Firms' use of custom
extension elements has been studied as a strategic choice [`huang2018xbrl`] and as possible impression
management [`seebeck2025`]. No study found in this search treats the *discontinuation of standard
taxonomy concepts* by a filer — adjusted for renames and industry-wide taxonomy changes — as a
disclosure-omission measure; this is where SILENCE AI's numerical module is most distinctive (subject to
the search's coverage gaps).

## 7. Synthesis and gap

1. **Removal of risk factors is not new as a measured construct** (Beatty et al. 2019; Lyle et al. 2023)
   and **omitted-risk detection with NLP has been proposed** (Masson & Montariol 2020).
2. Existing measures conflate several things SILENCE AI separates: true absence vs rephrasing,
   relocation to another section, renamed metrics, regulatory/taxonomy waves and extraction failures.
3. Numerical (XBRL) omission with rename and peer-common adjustment is not covered by the studies found.
4. Evidence on whether omissions predict *bank* distress beyond ratios is thin; text-based bank
   distress work focuses on sentiment or emerging risks.
5. Few studies pre-register and report negative results for such signals.

See `research_gap.md` and `novelty_assessment.md`.
