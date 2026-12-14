"""Generate research/literature_matrix.csv and research/references.bib from VERIFIED records only.

Annotations (objective, data, method, findings, limitations, similarity/difference to SILENCE AI,
extension) were written by the AI assistant. ``summary_basis`` states what each summary rests on:
  abstract           — the abstract retrieved from OpenAlex / arXiv / ACL Anthology (stored in verification.csv)
  abstract+known     — abstract plus the AI assistant's general knowledge of a widely cited paper (full text not re-read)
  known              — the AI assistant's general knowledge of a classic paper; abstract not retrieved; full text not re-read
  full_text_partial  — first pages of the full text were read
  metadata           — title/venue only; content NOT reviewed (fields left as 'not reviewed')
The researcher should confirm every 'known' / 'abstract+known' summary against the paper before citing
specific findings.
"""
from __future__ import annotations

import csv
import re

import pandas as pd

from silence_ai.utilities.config import ROOT

NR = "not reviewed"
# id: (objective, data, method, findings, limitations, similarity, difference, extension, relevance, basis)
A = {
 "akerlof1970": ("Model markets with quality uncertainty", "theoretical", "economic model", "Asymmetric information can cause adverse selection and market breakdown", "stylised model", "Motivates why missing information matters to outsiders", "No empirical text analysis", "Frame omissions as increases in information asymmetry", "theory", "known"),
 "spence1973": ("Explain costly signalling under asymmetric information", "theoretical", "signalling model", "Costly signals can separate types", "stylised", "Disclosure choices as signals", "No disclosure data", "Treat disclosure continuity as a (weak) signal", "theory", "known"),
 "jensen1976": ("Theory of agency costs and ownership structure", "theoretical", "agency model", "Separation of ownership and control creates agency costs; monitoring/disclosure mitigates", "theory", "Managers decide what to disclose", "No measurement of disclosure", "Agency motives as one alternative explanation for omission", "theory", "known"),
 "grossman1981": ("Private disclosure of product quality", "theoretical", "game-theoretic model", "Unravelling: sellers disclose; silence is interpreted adversely", "assumes costless, verifiable disclosure", "Silence can be informative", "Theory only", "Test whether markets/outcomes treat silence adversely", "theory", "known"),
 "milgrom1981": ("Good/bad news representation theorems", "theoretical", "information economics", "Favourableness of news and unravelling results", "theory", "Non-disclosure inference", "Theory only", "-", "theory", "known"),
 "verrecchia1983": ("Discretionary disclosure with proprietary costs", "theoretical", "disclosure model", "With disclosure costs, managers withhold below a threshold; non-disclosure is partially informative", "theory", "Explains why omissions need not signal bad news", "Theory only", "Proprietary cost as alternative explanation", "theory", "known"),
 "dye1985": ("Disclosure of nonproprietary information", "theoretical", "disclosure model", "Uncertainty about whether managers are informed sustains non-disclosure", "theory", "Omission is a noisy signal", "Theory only", "-", "theory", "known"),
 "jung1988": ("Disclosure when market is unsure of manager's information endowment", "theoretical", "disclosure model", "Partial disclosure equilibria", "theory", "Same as Dye (1985)", "Theory only", "-", "theory", "known"),
 "verrecchia2001": ("Survey and taxonomy of disclosure theory", "theoretical", "review", "Association-, discretionary- and efficiency-based disclosure research", "review", "Theoretical framing", "No empirical method", "-", "theory", "known"),
 "healy2001": ("Review empirical disclosure literature", "literature", "review", "Disclosure reduces information asymmetry; many open questions on determinants and consequences", "review (2001)", "Foundational framing", "No omission measurement", "-", "theory", "abstract+known"),
 "beyer2010": ("Review the financial reporting environment literature", "literature", "review", "Synthesises voluntary, mandatory and analyst information", "review", "Framing", "-", "-", "theory", "known"),
 "leuz2016": ("Review economics of disclosure and reporting regulation", "literature", "review", "Evidence on consequences of disclosure regulation; calls for better identification", "review", "Mandatory disclosure context of Item 1A", "-", "Regulatory changes as confounders of omission", "theory", "known"),
 "lambert2007": ("Link accounting information to cost of capital", "theoretical", "CAPM-based model", "Information quality affects cost of capital directly and indirectly", "theory", "Why disclosure changes could matter economically", "-", "-", "theory", "known"),
 "skinner1994": ("Why firms pre-emptively disclose bad news", "US firms' earnings disclosures", "empirical event analysis", "Firms disclose bad earnings news early, consistent with litigation-cost incentives", "earnings news only", "Bad-news disclosure incentives", "Not about omission over time", "Litigation incentives as reason to keep risk text", "core", "known"),
 "kothari2009": ("Test whether managers withhold bad news", "US management forecasts and dividend announcements", "market reaction asymmetry", "Evidence consistent with managers delaying bad news relative to good news", "indirect inference via returns", "Withholding of bad news", "No document-level omission detection", "Detect what is withheld rather than infer from returns", "core", "known"),
 "graham2005": ("Survey CFOs on reporting and disclosure", "survey of 400+ executives", "survey + interviews", "Managers smooth earnings and manage disclosure to meet targets; some delay bad news", "self-reports", "Managerial disclosure motives", "-", "-", "supporting", "known"),
 "bloomfield2002": ("Incomplete revelation hypothesis", "conceptual", "theory/essay", "Information that is costly to extract is less completely reflected in prices", "conceptual", "Omissions and buried information are costly to detect", "-", "Automated detection lowers extraction cost", "theory", "known"),
 "chen2011": ("Consequences of stopping quarterly earnings guidance", "US firms that stop guidance", "empirical", "Stoppers have poorer performance; information environment deteriorates", "guidance only", "'Silence' = stopping a disclosure", "Earnings guidance, not 10-K content", "Generalise 'stopping' to any disclosed item", "core", "known"),
 "houston2010": ("Causes and consequences of stopping guidance", "US firms", "empirical", "Poor performance predicts stopping; analyst dispersion rises after", "guidance only", "Discontinued disclosure", "Not textual", "-", "core", "known"),
 "balakrishnan2014": ("Causal effect of voluntary disclosure on liquidity", "US firms; exogenous analyst-coverage shocks", "quasi-experiment", "Firms respond to information loss with more disclosure, improving liquidity", "specific shock", "Disclosure supply dynamics", "-", "-", "supporting", "abstract+known"),
 "withholding2012": ("Determinants of stopping disclosure of quantitative items in annual reports", "French listed firms' annual reports", "empirical, item-level disclosure tracking", "Identifies factors associated with stopping disclosure of previously disclosed items", "manually coded items; French setting", "Very close concept: stopping disclosure of previously reported items", "Manual items; no NLP; no prediction of distress", "Automate item tracking; test outcomes", "core", "abstract"),
 "guidancestop2023": ("Effect of guidance stoppage on value of analyst research", "US firms stopping guidance", "empirical, FE", "Market reaction to analyst revisions rises after stoppage", "guidance only", "Consequences of silence", "-", "-", "supporting", "abstract"),
 "quietgiving2026": ("Informativeness of strategic non-disclosure", "Chinese firms' undisclosed philanthropy", "empirical", "Non-disclosure can carry information (stock price synchronicity)", "China-specific", "Strategic non-disclosure", "Different domain", "-", "supporting", "abstract"),
 "gow2021": ("Measure disclosure choice via non-answers in conference calls", "US conference calls", "linguistic classification of answers", "~11% of analyst questions get non-answers; related to question characteristics and outcomes", "calls, not filings", "Measuring 'silence' with NLP", "Within-call refusals vs across-year omissions", "Combine call non-answers with filing omissions", "core", "abstract"),
 "masson2020": ("Introduce the task of detecting omitted risk factors in annual reports", "European (French) annual reports (DoRe corpus)", "FlauBERT+LSTM risk sentence extraction, clustering/LDA, comparison to sector-year risk distribution, synthetic omissions", "Proposes task, pipeline and synthetic-omission evaluation metric", "French reports; synthetic evaluation; omission defined relative to peers", "Closest NLP prior art: omission of risk factors detected with neural methods and peer comparison", "SILENCE AI compares each firm with its OWN prior filing over time, searches the whole filing for relocation, separates rephrasing/extraction failure/abstention, adds XBRL omissions and tests predictive value", "Combine within-firm temporal and cross-sectional peer omission signals", "core", "full_text_partial"),
 "li2008": ("Relate annual report readability to earnings", "US 10-Ks 1994-2004", "Fog index, length", "Firms with lower earnings have less readable reports; readable reports have more persistent earnings", "readability proxies criticised later", "Managerial obfuscation as a form of reduced disclosure", "Readability, not omission", "-", "supporting", "abstract+known"),
 "loughran2011": ("Build finance-specific sentiment dictionaries", "US 10-Ks 1994-2008", "dictionary construction, return regressions", "Generic negative word lists misclassify financial text; LM lists better", "dictionary methods", "Textual analysis of 10-Ks", "Sentiment, not omission", "Sentiment baseline for future work", "supporting", "known"),
 "loughran2014": ("Critique readability measures for financial disclosures", "US 10-Ks", "measurement study", "Fog index poorly suited; file size proposed as proxy", "-", "Measurement validity", "-", "-", "methods", "known"),
 "loughran2016": ("Survey textual analysis in accounting and finance", "literature", "review", "Methods and pitfalls of text analysis", "review", "Methodological framing", "-", "-", "supporting", "known"),
 "brown2011": ("Measure year-over-year MD&A modifications", "US 10-K MD&A 1997-2006", "vector-space similarity of consecutive MD&As", "Modification scores rise with economic change; price responses relate to modifications; informativeness declining", "document-level similarity; no omission taxonomy", "Core methodological ancestor: compare a firm's text with its prior year", "Document-level vs unit-level omission classification with relocation and abstention", "Unit-level and section-crossing change detection", "core", "abstract+known"),
 "cohen2020": ("Do changes in 10-K/10-Q language predict returns?", "US 10-K/10-Q 1995-2014", "similarity of consecutive filings", "Firms that change reports ('changers') subsequently underperform; markets are slow to react", "similarity measures are coarse; returns outcome", "Textual change as a predictive signal", "Change ≠ omission; SILENCE AI isolates removals and explains them", "Test omission-specific signals vs overall change", "core", "known"),
 "dyer2017": ("Trace evolution of 10-K text", "US 10-Ks 1996-2013", "LDA topic modelling", "10-Ks grew longer, more boilerplate, more redundant; risk-factor, fair value and internal control topics drove growth", "topic models need interpretation", "Longitudinal 10-K text", "Topics, not omissions", "-", "supporting", "abstract+known"),
 "gentzkow2019": ("Survey text-as-data methods in economics", "literature", "review", "Representations, models and pitfalls", "review", "Methods framing", "-", "-", "methods", "known"),
 "hoberg2016": ("Text-based industry classification", "US 10-K business descriptions", "cosine similarity networks", "Dynamic product-market peers from text", "-", "Text-based peers", "Peers here are fixed pilot banks / SIC panel", "Use TNIC peers for peer adjustment", "supporting", "abstract+known"),
 "lang2015": ("Large-sample textual analysis of international annual reports", "non-US annual reports", "textual properties", "Text characteristics relate to liquidity and analyst following", "-", "Annual report text quality", "-", "-", "supporting", "known"),
 "peterson2015": ("Accounting consistency measured from text", "US 10-K accounting policy notes", "textual similarity over time", "More consistent policy text associated with higher earnings quality and lower information processing costs", "-", "Temporal similarity of a firm's own disclosures", "Policy notes, not omissions", "-", "core", "known"),
 "hoberg2017fraud": ("Do fraudulent firms disclose abnormally?", "US 10-K MD&A of firms with AAERs", "text compared with industry peers", "Fraudulent firms' disclosures differ from peers (abnormal disclosure)", "fraud sample", "Peer-relative abnormal disclosure", "Fraud, not omission; SILENCE AI avoids accusation framing", "-", "core", "known"),
 "bodnaruk2015": ("Text-based financial constraint measure", "US 10-Ks", "word lists", "Constraint words predict liquidity events", "-", "10-K text predicts outcomes", "-", "-", "supporting", "known"),
 "lo2017": ("Earnings management and readability", "US 10-Ks", "regression", "Firms likely managing earnings have less readable reports", "-", "Obfuscation", "-", "-", "supporting", "known"),
 "kogan2009": ("Predict volatility from 10-K text", "US 10-Ks", "support vector regression", "Text improves volatility prediction", "-", "Predictive financial NLP", "-", "-", "methods", "known"),
 "bao2020fraud": ("Fraud detection with machine learning on raw financial data", "US firms", "ensemble learning (boosting)", "Raw accounting numbers with ML outperform ratio models", "-", "ML on financial data", "Fraud labels; numbers only", "-", "supporting", "known"),
 "brown2020topic": ("Topic content of 10-Ks to detect misreporting", "US 10-Ks", "LDA", "Topics add predictive power for misreporting", "-", "Text for detecting problems", "-", "-", "supporting", "known"),
 "bochkay2023": ("Survey textual analysis in accounting", "accounting journals", "review + framework", "Organises NLP methods; calls for modern methods", "review", "Methods framing", "-", "-", "methods", "abstract"),
 "repetitive2019": ("Repetitive disclosures in MD&A", "US 10-Ks", "text overlap with notes", "Repetition rises with CEO change, equity issuance, missed targets", "-", "Relocation/duplication across sections", "-", "Relocation detection across sections", "supporting", "abstract"),
 "campbell2014": ("Information content of mandatory risk factors", "US 10-Ks 2005-2008", "keyword counts, market tests", "Firms facing more risk disclose more; disclosures reflected in risk measures", "early years", "Item 1A informativeness", "-", "-", "core", "known"),
 "kravet2013": ("Textual risk disclosures and risk perceptions", "US 10-Ks", "changes in risk sentences", "Increases in risk disclosure associated with higher volatility and trading", "-", "Changes in risk text", "Increases rather than removals", "-", "core", "known"),
 "hope2016": ("Benefits of specific risk-factor disclosures", "US 10-Ks", "specificity via named entities", "More specific risk disclosures elicit stronger market/analyst responses", "-", "Risk factor quality", "-", "-", "supporting", "known"),
 "bao2014": ("Discover and quantify risk types in risk disclosures", "US 10-Ks", "sentence-level LDA", "Unsupervised discovery of risk types", "-", "Risk topic structure", "-", "Topic-level omissions", "methods", "known"),
 "beatty2019": ("Are risk factor disclosures still relevant after the crisis?", "US 10-Ks pre/post crisis", "market reactions; new, discontinued and continuing risk factors", "Informativeness declined post-crisis; differences across new/discontinued risk factors", "market-reaction outcomes", "Explicitly studies DISCONTINUED risk factors", "No omission taxonomy, relocation or XBRL", "Re-test discontinued risk factors with relocation-aware detection", "core", "abstract"),
 "nelson2016": ("Voluntary vs mandatory risk factor disclosure", "US filings", "empirical", "Litigation risk → more risk factors and more updating", "-", "Updating behaviour", "-", "-", "supporting", "abstract"),
 "heinle2017": ("Theory of risk disclosure", "theoretical", "model", "Risk disclosure affects cost of capital by reducing uncertainty about variance", "theory", "Why risk text matters", "-", "-", "theory", "known"),
 "boilerplate2020": ("Why lengthy boilerplate risk factors persist", "US court rulings and SEC comment letters", "empirical", "Judicial and regulatory assessments create incentives for boilerplate", "-", "Legal incentives against removing risk factors", "-", "Legal incentives as alternative explanation", "supporting", "abstract"),
 "rfreview2021": ("Review risk factor disclosure research", "literature", "review", "Synthesises RFD research and gaps", "review", "Framing", "-", "-", "supporting", "abstract"),
 "prominence2026": ("Does ordering/prominence of risk factors carry information?", "US 10-K Item 1A", "position-based measures", "Prominence of credit/goodwill risk factors relates to exposure and predicts adverse outcomes", "two risk types", "Item 1A structure predicts outcomes", "Ordering, not omission", "Combine prominence and omission", "core", "abstract"),
 "cyberrf2022": ("Informativeness of cybersecurity risk factor updates", "US firms after data breaches", "natural experiment", "Managers update risk factors after breaches; disclosures informative", "-", "Updating of risk factors", "-", "-", "supporting", "abstract"),
 "lyle2023": ("Effect of changes in risk factor disclosures on uncertainty about risk", "US 10-Ks 2006-2019", "risk-factor heading extraction, string similarity of adjoining years (additions/removals), VRP", "Additions and removals of risk factors lower the variance risk premium", "headline-level string matching; market outcome", "Very close: year-over-year REMOVALS of individual risk factors", "SILENCE AI matches content semantically across the whole filing, separates rephrasing/relocation/extraction failure, adds XBRL and distress outcomes", "Relocation-aware removal measure", "core", "abstract+author_blog_summary"),
 "hanley2019": ("Detect emerging risks in the financial sector from text", "bank 10-Ks", "semantic vector topics, dynamic", "Text-based risk exposures predict returns, failures and volatility; early warnings before 2008", "-", "Bank text predicts failures", "Emerging (added) risks rather than omissions", "Omission analogue of emerging-risk detection", "core", "abstract"),
 "gandhi2019": ("Annual report sentiment as bank distress proxy", "US bank 10-Ks", "LM sentiment, regressions", "Negative sentiment associated with delisting, dividend omission, losses", "sentiment only", "Bank text + distress outcomes (incl. dividends)", "Sentiment vs omission", "Sentiment as additional baseline", "core", "abstract"),
 "bankrisk2020": ("Do bank risk disclosures predict credit ratings?", "MENA banks 2006-2013", "panel regressions", "Risk disclosures predict ratings; governance moderates", "MENA", "Bank risk disclosure informativeness", "-", "-", "supporting", "abstract"),
 "rmdisc2017": ("Informativeness of bank risk management disclosures", "US banks", "empirical", "Risk management disclosures relate to stock performance", "-", "US bank disclosures", "-", "-", "supporting", "abstract"),
 "distressrf2026": (NR, NR, NR, NR, NR, "Title: textual risk disclosures for distress prediction", NR, NR, "core", "metadata"),
 "llmrisk2025": (NR, NR, NR, NR, NR, "Title: LLMs on textual risk disclosures for distress", NR, NR, "core", "metadata"),
 "altman1968": ("Predict bankruptcy with ratios", "US manufacturing firms", "multiple discriminant analysis (Z-score)", "Ratios discriminate bankrupt firms", "small sample, non-financial firms", "Conventional ratio baseline", "Non-banks", "-", "supporting", "known"),
 "ohlson1980": ("Probabilistic bankruptcy prediction", "US firms 1970-76", "logit (O-score)", "Size, leverage, performance, liquidity predict failure", "-", "Logit ratio baseline", "-", "-", "supporting", "known"),
 "shumway2001": ("Hazard model for bankruptcy", "US firms", "discrete-time hazard", "Hazard models outperform static models; market variables matter", "-", "Panel/hazard framing", "-", "Survival analysis for failures", "supporting", "known"),
 "campbell2008": ("Distress risk and returns", "US firms", "dynamic logit", "Distressed stocks earn low returns", "-", "Distress modelling", "-", "-", "supporting", "known"),
 "tam1992": ("Neural networks for bank failure prediction", "Texas banks", "neural networks vs discriminant/logit", "Neural networks competitive for bank failure prediction", "small sample, 1980s", "ML for bank failure", "-", "-", "supporting", "abstract+known"),
 "cole2012": ("Causes of US commercial bank failures 2009-2010", "US commercial banks (Call Reports)", "logit with CAMELS proxies", "Traditional CAMELS factors and real-estate exposure explain failures", "-", "Bank failure determinants (controls)", "No text", "Use regulatory data for subsidiaries", "supporting", "known"),
 "mai2019": ("Deep learning bankruptcy prediction with textual disclosures", "US firms' 10-K text + accounting data", "deep learning (CNN, embeddings)", "Text adds predictive power", "-", "Text + numbers for distress (H7-like)", "Text content, not omissions", "-", "core", "abstract+known"),
 "bankfailreview2024": ("Review bank failure prediction models", "literature", "review", "Organises definitions, predictors and methods; post-2008 growth", "review", "Outcome definitions for banks", "-", "-", "supporting", "abstract"),
 "mayew2015": ("MD&A disclosure and going-concern ability", "US firms", "tone of MD&A", "MD&A language predicts going-concern opinions and bankruptcy", "-", "Narrative disclosure predicts distress", "-", "-", "core", "known"),
 "sentdistress2022": (NR, NR, NR, NR, NR, "Title: textual sentiment for distress prediction", NR, NR, "supporting", "metadata"),
 "araci2019": ("Financial sentiment with pretrained language model", "Financial PhraseBank etc.", "further-pretrained BERT (FinBERT)", "Improves financial sentiment classification", "sentiment task", "Financial NLP model candidate", "Not used for omission", "Sentiment baseline", "methods", "abstract"),
 "huang2023": ("FinBERT for information extraction from financial text", "10-Ks, calls, analyst reports", "domain-pretrained BERT", "Outperforms dictionaries and generic models on financial tasks", "-", "Domain model candidate", "-", "Use as alternative encoder", "methods", "abstract+known"),
 "reimers2019": ("Efficient sentence embeddings", "NLI/STS data", "siamese/triplet BERT (SBERT)", "Fast semantic similarity with good STS performance", "-", "Core model family used (frozen)", "-", "-", "methods", "known"),
 "devlin2019": ("Bidirectional transformer pretraining", "BooksCorpus, Wikipedia", "masked language modelling", "State-of-the-art transfer learning", "-", "Background", "-", "-", "methods", "known"),
 "vaswani2017": ("Attention-only sequence model", "translation benchmarks", "Transformer", "Attention architecture outperforms RNNs", "-", "Background", "-", "-", "methods", "abstract"),
 "wang2020minilm": ("Compress transformers by distillation", "general corpora", "deep self-attention distillation", "Small models retain much performance", "-", "Backbone of the embedding model used", "-", "-", "methods", "abstract"),
 "gao2021": ("Contrastive sentence embeddings", "Wikipedia, NLI", "SimCSE", "Strong unsupervised/supervised STS", "-", "Alternative encoder", "-", "Domain-adapted contrastive training on filings", "methods", "known"),
 "robertson2009": ("Probabilistic relevance framework and BM25", "IR theory", "review", "BM25 derivation and variants", "-", "Lexical baseline", "-", "-", "methods", "known"),
 "williams2018": ("MultiNLI corpus", "multi-genre sentence pairs", "dataset", "Broad-coverage NLI benchmark", "-", "NLI basis for future omission check", "-", "-", "methods", "known"),
 "he2021": ("DeBERTa architecture", "benchmarks", "disentangled attention", "Improved NLU performance", "-", "NLI cross-encoder backbone candidate", "-", "-", "methods", "abstract"),
 "laban2022": ("NLI-based inconsistency detection in summarisation", "summarisation benchmarks", "sentence-level NLI aggregation (SummaC)", "Sentence-level NLI aggregation detects inconsistencies well", "-", "NLI for checking whether content is supported — analogous to retention", "Summaries vs filings", "NLI-based retention check", "methods", "known"),
 "omissionlm2026": ("Measure omission-induced misleadingness of LMs", "QA passages", "generator/reader/NLI judge", "Defines 'pragmatic reticence' and measures it", "LM outputs, not filings", "Measuring omissions with NLI", "Different object (model answers)", "-", "supporting", "abstract"),
 "lundberg2017": ("Unified feature attribution (SHAP)", "theory + experiments", "Shapley values", "Unifies attribution methods", "-", "Explainability framing", "Linear additive CSI makes SHAP exact-equivalent", "-", "methods", "abstract"),
 "cohen1960": ("Agreement coefficient for nominal scales", "-", "statistic", "Cohen's kappa", "-", "Inter-annotator agreement", "-", "-", "methods", "known"),
 "delong1988": ("Compare correlated ROC curves", "-", "nonparametric test", "DeLong test for AUC differences", "-", "AUC comparison (we use clustered bootstrap)", "-", "-", "methods", "known"),
 "xbrlwave2012": ("Effects of first-wave mandatory XBRL", "428 firms, 1,536 filings", "event study", "XBRL increased information efficiency", "early XBRL", "XBRL as disclosure technology", "-", "-", "supporting", "abstract"),
 "huang2018xbrl": ("Strategic use of XBRL extension elements", "US XBRL filings", "empirical", "Extension use relates to complexity/strategic motives", "-", "XBRL reporting choices", "Extensions vs dropped standard concepts", "Track extension substitution as relocation", "supporting", "metadata"),
 "seebeck2025": ("XBRL extension elements and impression management", "3.68m XBRL tag names", "sentiment of tag names", "Evidence on opportunistic extension naming", "-", "XBRL tagging choices", "-", "-", "supporting", "abstract"),
 "svbbank2026": ("Market reactions to SVB and Signature failures", "US bank holding companies", "event study", "Negative abnormal returns, stronger for similar balance sheets", "-", "Case-study context", "Market reaction vs disclosure", "-", "supporting", "abstract"),
 "hanley2010": ("Information content of IPO prospectuses", "US IPO prospectuses", "text decomposed into standard vs informative content", "Informative content improves pricing accuracy", "-", "Standard vs informative text", "-", "-", "supporting", "known"),
 "hoberg2015": ("Text-based financial constraints", "US 10-K MD&A", "text similarity to constrained firms", "Measure predicts investment cuts", "-", "Text predicts outcomes", "-", "-", "supporting", "known"),
 "peermdna2020": ("Peer MD&A and investment", "US 10-Ks", "empirical", "Firms adjust investment to peer MD&A tone", "-", "Peer disclosure relevance", "-", "-", "supporting", "abstract"),
 "ertugrul2017": ("Readability, tone ambiguity and borrowing costs", "US 10-Ks and loans", "empirical", "Less readable/more ambiguous 10-Ks → stricter loans, crash risk; information hoarding", "-", "Information hoarding", "-", "-", "supporting", "abstract"),
}

v = pd.read_csv(ROOT / "research/search_logs/verification.csv", dtype=str).fillna("")
man = pd.read_csv(ROOT / "research/screening/manual_verifications.csv", dtype=str).fillna("")
v = pd.concat([v[~v["id"].isin(man["id"])], man], ignore_index=True)
v.loc[v["status"] == "TITLE_MISMATCH", "status"] = "VERIFIED_CORRECTED_TITLE"
ok = v[v["status"].isin(["VERIFIED", "VERIFIED_CORRECTED_TITLE"])].copy()

# Guard against "verified" records that are a different work with the same title (e.g. a digest
# summary): for ids of the form <surname><year>..., the surname must appear among the authors.
import unicodedata

DESCRIPTIVE = {"withholding", "quietgiving", "guidancestop", "prominence", "repetitive", "boilerplate", "rfreview",
               "cyberrf", "bankrisk", "rmdisc", "distressrf", "llmrisk", "bankfailreview", "sentdistress", "omissionlm",
               "xbrlwave", "svbbank", "peermdna"}
for r in ok.itertuples():
    m = re.match(r"^([a-z]+)\d{4}", r.id)
    if m and m.group(1) not in DESCRIPTIVE:
        auth = unicodedata.normalize("NFKD", r.authors).encode("ascii", "ignore").decode().lower()
        if m.group(1) not in auth:
            raise SystemExit(f"First-author check failed for {r.id}: {r.authors} ({r.venue})")
rows = []
for r in ok.itertuples():
    a = A.get(r.id)
    if a is None:
        continue
    rows.append({"id": r.id, "title": re.sub(r"<[^>]+>", "", r.title).strip(), "authors": r.authors, "year": str(r.year).split(".")[0],
                 "venue": r.venue.replace("&amp;", "&"), "doi": r.doi, "url": r.url or (f"https://doi.org/{r.doi}" if r.doi else ""),
                 "verified_via": r.how, "verification_status": r.status, "found_by": r.source, "theme": r.theme,
                 "relevance": a[8], "summary_basis": a[9], "research_objective": a[0], "dataset": a[1], "methodology": a[2],
                 "findings": a[3], "limitations": a[4], "similarity_to_silence_ai": a[5], "differences_from_silence_ai": a[6],
                 "extension_opportunities": a[7]})
M = pd.DataFrame(rows).sort_values(["relevance", "year"])
M.to_csv(ROOT / "research/literature_matrix.csv", index=False, quoting=csv.QUOTE_MINIMAL)
missing = sorted(set(ok["id"]) - set(A))
print(f"matrix rows: {len(M)}; verified without annotation: {missing}")
print(M["relevance"].value_counts().to_dict(), M["summary_basis"].value_counts().to_dict())


def bib_escape(s: str) -> str:
    return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")


def bib_authors(a: str) -> str:
    return " and ".join(x.strip() for x in a.split(";") if x.strip())


entries = []
for r in M.itertuples():
    typ = "inproceedings" if ("proceedings" in r.venue.lower() or "conference" in r.venue.lower() or "workshop" in r.venue.lower()) else (
        "misc" if r.venue in ("arXiv", "") or "SSRN" in r.venue else "article")
    o = ok[ok["id"] == r.id].iloc[0]
    f = [f"  title = {{{bib_escape(r.title)}}}", f"  author = {{{bib_authors(r.authors)}}}", f"  year = {{{r.year}}}"]
    if typ == "article":
        f.append(f"  journal = {{{bib_escape(r.venue)}}}")
    elif typ == "inproceedings":
        f.append(f"  booktitle = {{{bib_escape(r.venue)}}}")
    else:
        f.append(f"  howpublished = {{{bib_escape(r.venue or 'preprint')}}}")
    for k in ("volume", "issue", "pages"):
        val = getattr(o, k, "") if hasattr(o, k) else o.get(k, "")
        if val:
            f.append(f"  {'number' if k == 'issue' else k} = {{{val}}}")
    if r.doi:
        f.append(f"  doi = {{{r.doi}}}")
    if r.url:
        f.append(f"  url = {{{r.url}}}")
    f.append(f"  note = {{Verified via {bib_escape(r.verified_via)}}}")
    entries.append(f"@{typ}{{{r.id},\n" + ",\n".join(f) + "\n}")
bib = "% SILENCE AI references — generated by scripts/build_literature_outputs.py from VERIFIED records only.\n\n" + "\n\n".join(entries) + "\n"
(ROOT / "research/references.bib").write_text(bib)
(ROOT / "paper/references.bib").write_text(bib)
print(f"bib entries: {len(entries)}")
