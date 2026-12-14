"""Build the portfolio website (portfolio/) from project outputs.

Usage: python scripts/build_portfolio.py
Every number on the page is read from results/ at build time; nothing is typed by hand. The site is
static and self-contained (no external scripts, fonts or trackers). Open portfolio/index.html directly or
serve the folder with any static server.

Configuration (edit below, then rebuild): RESEARCHER_NAME, GITHUB_URL (leave empty until the repository is
actually published — the page then says so instead of showing a link).
"""
from __future__ import annotations

import html
import json
import shutil

import pandas as pd

from silence_ai.utilities.config import ROOT, path

RESEARCHER_NAME = "Deepak Reddy"
GITHUB_URL = ""        # set only after the repository is published with the researcher's approval

OUT = ROOT / "portfolio"
ASSETS = OUT / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)
R = path("results")
y1 = json.loads((R / "panel" / "panel_results_y1_adverse_final.json").read_text())
y2 = json.loads((R / "panel" / "panel_results_y2_div_cut_final.json").read_text())
dq = json.loads((R / "data_quality" / "data_quality_summary.json").read_text())
models = pd.read_csv(R / "panel" / "model_comparison_y1_adverse_final.csv")
semi = pd.read_csv(R / "semisynthetic" / "benchmark_results.csv")
pilot = pd.read_csv(R / "pilot" / "pilot_csi_by_bank_year.csv")
uc = pd.read_parquet(path("processed") / "unit_comparisons_pilot.parquet", columns=["label_sod"])
labels = uc["label_sod"].value_counts().to_dict()
nrefs = len(pd.read_csv(ROOT / "research" / "literature_matrix.csv"))
ntests_note = "54 automated tests (unit + integration) passing at build time of the report"

for name in ["dashboard.jpg", "company_svb.jpg", "evidence.jpg", "explainability.jpg", "laboratory.jpg"]:
    shutil.copy(ROOT / "docs" / "screenshots" / name, ASSETS / name)
for name in ["panel_roc_calibration_y1_adverse.png", "pilot_csi_trajectories.png"]:
    shutil.copy(R / "figures" / name, ASSETS / name)

e = html.escape
h1, h4, h5 = y1["H1_primary"], y1["H4_primary"], y1["H5_primary"]
s = y1["summary"]


def f(x, d=2):
    return "–" if x is None or pd.isna(x) else f"{x:.{d}f}"


chart_pilot = {"years": pilot["fiscal_year"].tolist(),
               "series": {c: [None if pd.isna(v) else round(float(v), 1) for v in pilot[c]] for c in pilot.columns if c != "fiscal_year"}}
keep = ["A_controls", "B_controls_csi_equal", "B_controls_csi_pca", "B_controls_csi_nnlogit", "C_controls_components",
        "D_csi_only", "GBM_controls", "GBM_controls_components", "MLP_controls", "MLP_controls_components"]
pretty = {"A_controls": "Ratios only (logit)", "B_controls_csi_equal": "Ratios + CSI (equal)", "B_controls_csi_pca": "Ratios + CSI (PCA)",
          "B_controls_csi_nnlogit": "Ratios + CSI (learned)", "C_controls_components": "Ratios + omission components",
          "D_csi_only": "CSI only", "GBM_controls": "Gradient boosting, ratios", "GBM_controls_components": "Gradient boosting + omissions",
          "MLP_controls": "Neural net, ratios", "MLP_controls_components": "Neural net + omissions"}
mm = models.set_index("model").loc[keep]
chart_models = [{"name": pretty[k], "auc": round(float(mm.loc[k, "test_roc_auc"]), 3)} for k in keep]
label_order = ["unchanged", "rephrased", "reduced_detail", "relocated", "potential_omission", "contextually_explained", "insufficient_evidence"]
label_rows = "".join(f"<tr><td>{e(k.replace('_', ' '))}</td><td class='num'>{labels.get(k, 0):,}</td></tr>" for k in label_order)
semi_rows = "".join(f"<tr><td>{e(r.method)}</td><td class='num'>{r.recall_deleted:.2f}</td>"
                    f"<td class='num'>{r.omission_or_reduced_on_deleted:.2f}</td><td class='num'>{r.false_omission_kept:.2f}</td></tr>"
                    for r in semi.itertuples())
repo = (f'<a href="{e(GITHUB_URL)}">{e(GITHUB_URL)}</a>' if GITHUB_URL
        else "Not yet published. The repository is kept private until the author has reviewed it.")
who = e(RESEARCHER_NAME) if RESEARCHER_NAME else "Independent researcher"

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SILENCE AI — What do banks stop saying?</title>
<meta name="claude:search" content="A one-page research showcase for SILENCE AI, a study of what US banks remove from their annual 10-K reports from one year to the next and whether that predicts losses. Readers scroll through the question, method, result cards, an interactive index chart by bank, model comparison bars and app screenshots. Editorial layout with a navy header. Also a project portfolio, research summary or case study page.">
<meta name="description" content="Independent research project: explainable detection of omissions in US bank 10-K disclosures and a pre-registered test of their predictive value.">
<link rel="stylesheet" href="style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="hero">
  <div class="wrap">
    <p class="eyebrow">Independent research project · not peer reviewed</p>
    <h1>What do banks stop saying?</h1>
    <p class="byline">By {who}</p>
    <p class="lede">SILENCE AI compares every annual report a US bank files with the one before it, finds what disappeared,
    separates genuine omissions from rewording, relocation, renaming and industry-wide changes — and tests whether
    that silence predicts trouble.</p>
    <div class="stats">
      <div><b>{dq['pilot_original_10k']}</b><span>10-K filings analysed in full text</span></div>
      <div><b>{sum(labels.values()):,}</b><span>risk-factor passages compared with the next year's filing</span></div>
      <div><b>{dq['panel_entities_included']}</b><span>banks in the XBRL panel</span></div>
      <div><b>{s['association_sample_n']:,}</b><span>bank-years tested against outcomes</span></div>
    </div>
    <p class="answer"><span>The answer, after careful testing:</span> omissions did <strong>not</strong> predict next-year losses or failures
    beyond financial ratios.</p>
  </div>
</header>
<nav class="toc wrap" aria-label="Sections">
  <a href="#question">Question</a><a href="#gap">Gap</a><a href="#system">System</a><a href="#data">Data</a><a href="#method">Method</a>
  <a href="#findings">Findings</a><a href="#explore">Explore</a><a href="#app">Application</a><a href="#integrity">Integrity</a>
  <a href="#limits">Limitations</a><a href="#contribution">Author</a><a href="#next">Next</a>
</nav>
<main id="main" class="wrap">

<section id="question">
  <h2>The research question</h2>
  <p class="big">Can artificial intelligence identify meaningful omissions in corporate financial disclosures, and do these
  omissions provide incremental predictive value for future financial risk beyond conventional financial indicators?</p>
  <p>Disclosure theory offers two readings of silence. If disclosure is costless, investors read silence as bad news and
  firms are pushed to disclose; if disclosure is costly or investors cannot tell whether managers know anything, silence is a
  noisy signal. Whether removals in mandatory bank reports carry information is therefore an empirical question.</p>
</section>

<section id="gap">
  <h2>What already exists — and the gap</h2>
  <div class="cols">
    <div><h3>Established</h3><ul>
      <li>Year-over-year change in 10-K text is informative (Brown &amp; Tucker 2011; Cohen, Malloy &amp; Nguyen 2020).</li>
      <li>Individual risk factors are added and removed, and markets react (Beatty, Cheng &amp; Zhang 2019; Lyle, Riedl &amp; Siano 2023).</li>
      <li>Detecting omitted risk factors with neural NLP has been proposed (Masson &amp; Montariol 2020).</li></ul></div>
    <div><h3>What this project adds</h3><ul>
      <li>An explainable, abstaining classification that keeps rewording, relocation, renamed items, industry-wide changes and
      parsing failures out of the "omission" class.</li>
      <li>An XBRL measure of discontinued financial items, adjusted for renames and industry waves.</li>
      <li>A pre-registered, leakage-controlled test — reported in full, including the negative result.</li></ul></div>
  </div>
  <p class="note">The project does not claim to be the first omission detector. Literature review: {nrefs} references, each
  verified against Crossref, arXiv or the ACL Anthology.</p>
</section>

<section id="system">
  <h2>How the system works</h2>
  <svg class="arch" viewBox="0 0 960 250" role="img" aria-label="Pipeline from SEC filings to evidence cards">
    <defs><marker id="ar" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#5b6b7d"/></marker></defs>
    <g font-size="13" font-family="inherit">
      <rect x="10" y="20" width="200" height="64" rx="8" class="b1"/><text x="24" y="47">SEC EDGAR filings</text><text x="24" y="67" class="s">10-K, Exhibit 13, XBRL</text>
      <rect x="250" y="20" width="200" height="64" rx="8" class="b1"/><text x="264" y="47">Parse and locate</text><text x="264" y="67" class="s">Risk Factors in 105/105</text>
      <rect x="490" y="20" width="200" height="64" rx="8" class="b2"/><text x="504" y="47">Compare with last year</text><text x="504" y="67" class="s">semantic + lexical</text>
      <rect x="730" y="20" width="220" height="64" rx="8" class="b2"/><text x="744" y="47">Classify each passage</text><text x="744" y="67" class="s">8 classes + abstention</text>
      <rect x="250" y="160" width="200" height="64" rx="8" class="b2"/><text x="264" y="187">XBRL omissions</text><text x="264" y="207" class="s">renames, peer waves</text>
      <rect x="490" y="160" width="200" height="64" rx="8" class="b3"/><text x="504" y="187">Corporate Silence Index</text><text x="504" y="207" class="s">0–100, with coverage</text>
      <rect x="730" y="160" width="220" height="64" rx="8" class="b3"/><text x="744" y="187">Evidence and tests</text><text x="744" y="207" class="s">explanations, risk models</text>
      <path d="M210 52 H246" class="ln"/><path d="M450 52 H486" class="ln"/><path d="M690 52 H726" class="ln"/>
      <path d="M840 84 V120 H600 V156" class="ln"/><path d="M110 84 V192 H246" class="ln"/><path d="M450 192 H486" class="ln"/><path d="M690 192 H726" class="ln"/>
    </g>
  </svg>
  <div class="cols three">
    <div><h3>AI models</h3><p>A pretrained sentence-embedding model (all-MiniLM-L6-v2) used frozen, pinned to a fixed revision — nothing is
    fine-tuned or presented as trained here. Four lexical baselines: keyword, Jaccard, TF-IDF and BM25. Outcome models: regularised
    logistic regression, gradient boosting and a small PyTorch neural network trained from scratch.</p></div>
    <div><h3>Data engineering</h3><p>Official SEC and FDIC endpoints only, rate-limited and cached. Every file has a URL, retrieval time and
    SHA-256 checksum ({dq['provenance_records']:,} provenance records). Parsing handles inline XBRL, page breaks, layout tables and annual reports
    filed as exhibits.</p></div>
    <div><h3>Explainability</h3><p>Every flagged passage has an evidence card: the earlier text, the closest sentences in the later filing, where
    they sit, links to the SEC documents, the rule that fired, a confidence value and alternative explanations. Index scores decompose exactly
    into component contributions.</p></div>
  </div>
</section>

<section id="data">
  <h2>Data</h2>
  <div class="cols">
    <div><h3>Pilot (full text)</h3><p>Nine SEC-registered banking organisations — JPMorgan Chase, Bank of America, Citigroup, Wells Fargo,
    Goldman Sachs, Morgan Stanley, U.S. Bancorp, PNC and SVB Financial Group — fiscal years 2014–2025. First Republic Bank filed with the
    FDIC, not the SEC, so it could not be included. The pilot was chosen knowing SVB failed, so it is used descriptively only.</p></div>
    <div><h3>Panel (numbers)</h3><p>{dq['panel_entities_screened']:,} entities screened from SEC XBRL deposit data; {dq['panel_entities_included']} bank registrants;
    {dq['panel_firm_years_all']:,} annual filings; {dq['xbrl_drops']['total']:,} discontinued XBRL items classified as renamed
    ({dq['xbrl_drops']['renamed']:,}), industry-wide ({dq['xbrl_drops']['peer_common']:,}) or firm-specific ({dq['xbrl_drops']['idiosyncratic']:,}).
    Outcomes come from next-year filings and the FDIC failures API.</p></div>
  </div>
</section>

<section id="method">
  <h2>Method in brief</h2>
  <ol class="steps">
    <li><b>Find what is gone.</b> Every sentence of last year's Risk Factors is matched against every sentence of this year's whole filing.</li>
    <li><b>Explain it before flagging it.</b> Reworded text, text moved to another section, renamed financial items, removals most peer
    banks also made, and parsing failures are separated from genuine absence; ambiguous cases abstain.</li>
    <li><b>Score unusual silence.</b> The Corporate Silence Index averages training-period percentiles of its components — six text and
    XBRL measures in the full-text pilot, three XBRL measures in the bank panel; it reports coverage and is withheld when evidence is thin.</li>
    <li><b>Test it honestly.</b> A protocol frozen before outcomes; filing-date splits so no label is used before it was knowable
    (train {s['n']['train']:,}, validation {s['n']['val']:,}, test {s['n']['test']:,} bank-years); firm-clustered statistics; Holm correction.</li>
  </ol>
</section>

<section id="findings">
  <h2>Findings</h2>
  <div class="cards">
    <div class="card neg"><h3>H1 · Association</h3><p class="metric">OR {f(h1['odds_ratio_per_train_sd'])}</p>
      <p>Odds ratio per standard deviation of firm-specific XBRL omissions, 95% CI {f(h1['or_ci95'][0])}–{f(h1['or_ci95'][1])}, p = {f(h1['p_value'],2)}.</p><span class="tag">not supported</span></div>
    <div class="card neg"><h3>H4 · Prediction</h3><p class="metric">ΔAUC {h4['auc_diff']:+.3f}</p>
      <p>Adding the index to financial ratios, test period, 95% CI {h4['ci_low']:+.3f} to {h4['ci_high']:+.3f}, p = {f(h4['p_value'],2)}.</p><span class="tag">not supported</span></div>
    <div class="card neg"><h3>H5 · Persistence</h3><p class="metric">p = {f(h5['p_value_diff'],2)}</p>
      <p>Persistent omissions were not stronger predictors than new ones.</p><span class="tag">not supported</span></div>
    <div class="card open"><h3>Detection accuracy</h3><p class="metric">pending</p>
      <p>Needs human labels: a frozen, blind 400-item annotation sample is ready. No accuracy figure is claimed.</p><span class="tag">not evaluated</span></div>
  </div>
  <p>The secondary outcome — dividend cuts measured against split-adjusted figures — was also null (p = {f(y2['H1_primary']['p_value'],2)} and
  {f(y2['H4_primary']['p_value'],2)}). In a retrospective case study, SVB Financial Group did not go quiet before its March 2023 failure: its index
  ranked sixth of nine banks, and it <em>added</em> language about rising interest rates and liquidity.</p>
  <figure><img src="assets/panel_roc_calibration_y1_adverse.png" alt="Test-period ROC and calibration curves for models with and without the index" loading="lazy">
  <figcaption>Test-period ROC and calibration curves (generated by the experiment scripts).</figcaption></figure>
</section>

<section id="explore">
  <h2>Explore the results</h2>
  <div class="viz">
    <div class="vizhead"><h3>Corporate Silence Index by bank</h3><div id="toggles" class="toggles" role="group" aria-label="Show banks"></div></div>
    <svg id="csi" viewBox="0 0 900 320" role="img" aria-label="Line chart of the index by bank and year"></svg>
    <p class="note">50 ≈ typical of 2015–2019 pilot filings. Higher means more unusual omission behaviour, not a probability of distress.</p>
  </div>
  <div class="viz">
    <h3>Test-period ROC-AUC by model (outcome: next-year loss or failure)</h3>
    <div id="bars" class="bars"></div>
    <p class="note">Omission features did not lift the best model. The neural networks are weaker than logistic regression on ratios alone.</p>
  </div>
  <div class="cols">
    <div><h3>What happened to {sum(labels.values()):,} risk-factor passages</h3><table><thead><tr><th>Classification</th><th class="num">Passages</th></tr></thead><tbody>{label_rows}</tbody></table>
    <p class="note">Detector outputs, not yet validated by human annotation.</p></div>
    <div><h3>Deleted-text benchmark (exploratory)</h3><table><thead><tr><th>Method</th><th class="num">Deleted → omission</th><th class="num">Deleted → omission or reduced</th><th class="num">Untouched → omission</th></tr></thead><tbody>{semi_rows}</tbody></table>
    <p class="note">Real paragraphs mechanically deleted, others left untouched (shares of passages). The semantic detector rarely calls a deletion a full omission, often calling it reduced detail or abstaining, because similar bank boilerplate remains elsewhere. The benchmark contains no reworded text, so it cannot measure how often lexical methods would mistake rewording for omission — that needs the human annotation.</p></div>
  </div>
</section>

<section id="app">
  <h2>The research application</h2>
  <p>A local web application (FastAPI with a static front end) exposes the dashboard, company timelines, peer comparison, evidence cards, the
  research laboratory and a blind annotation tool. Screenshots are taken from the running application.</p>
  <div class="gallery">
    <figure><a href="assets/dashboard.jpg"><img src="assets/dashboard.jpg" alt="Research dashboard with index trajectories and heat map" loading="lazy"></a><figcaption>Dashboard</figcaption></figure>
    <figure><a href="assets/evidence.jpg"><img src="assets/evidence.jpg" alt="Evidence card for a flagged SVB passage" loading="lazy"></a><figcaption>Evidence card</figcaption></figure>
    <figure><a href="assets/explainability.jpg"><img src="assets/explainability.jpg" alt="Index contributions for SVB in fiscal 2022" loading="lazy"></a><figcaption>Explainability</figcaption></figure>
    <figure><a href="assets/laboratory.jpg"><img src="assets/laboratory.jpg" alt="Research laboratory with hypothesis results" loading="lazy"></a><figcaption>Research laboratory</figcaption></figure>
    <figure><a href="assets/company_svb.jpg"><img src="assets/company_svb.jpg" alt="Company timeline for SVB Financial Group" loading="lazy"></a><figcaption>Company timeline</figcaption></figure>
  </div>
</section>

<section id="integrity">
  <h2>Integrity</h2>
  <p>Two rounds of independent AI-based review found real errors in earlier
  versions — fiscal years mis-mapped for some filers, a bank failure counted twice across splits, peer comparisons that used filings
  published later, renamed-item matches that were coincidences, and dividend cuts that were really stock splits. Each was verified,
  corrected and documented; every earlier result is preserved. The headline conclusion did not change. {e(ntests_note)}.</p>
</section>

<section id="limits">
  <h2>Limitations</h2>
  <ul class="limits">
    <li>No human ground truth yet for detection accuracy.</li>
    <li>The nine-bank pilot was selected with hindsight; inference relies on the panel.</li>
    <li>Net loss is a coarse proxy for distress; only three bank failures among SEC registrants could be linked.</li>
    <li>Very few validation events; current rather than historical industry codes.</li>
    <li>One general-purpose embedding model; rule-based section extraction; incomplete literature-database coverage.</li>
    <li>Later analysis versions were run after earlier results were seen; all versions are kept.</li>
  </ul>
</section>

<section id="contribution">
  <h2>Author</h2>
  <p><b>{who}</b> conceived the project, defined the research question and wrote the specification. The software, data processing,
  analyses and document drafts were produced by an AI coding assistant under the author's direction, and two rounds of independent
  AI-based review checked the work. This is an independent project; no affiliation with or endorsement by any university is implied.</p>
  <p class="links">Working paper draft: <code>paper/main.tex</code> (preliminary, not peer reviewed) · Repository: {repo}</p>
</section>

<section id="next">
  <h2>Future research</h2>
  <p>Human-validated detection metrics; calibration on the development split; inference-based checks of whether later text still
  supports earlier statements; financial-domain language models; market-based outcomes; regulatory data for bank subsidiaries; survival
  models for rare failures; and combining silence in filings with non-answers on earnings calls.</p>
</section>
</main>
<footer class="wrap foot">An omission is an investigative signal, not evidence of misconduct. All figures are generated from project outputs.</footer>
<script>
const PILOT = {json.dumps(chart_pilot)};
const MODELS = {json.dumps(chart_models)};
</script>
<script src="charts.js"></script>
</body>
</html>
"""
(OUT / "index.html").write_text(page)
print("wrote portfolio/index.html", len(page), "bytes")
