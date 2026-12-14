/* SILENCE AI research platform — no-build vanilla JS single-page app.
   Security: all API data is inserted with textContent / DOM nodes, never innerHTML. */
"use strict";

const $main = document.getElementById("main");
const api = async (p) => {
  const r = await fetch(p);
  if (!r.ok) throw new Error(`${r.status} ${(await r.json().catch(() => ({}))).detail || r.statusText}`);
  return r.json();
};
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) e.setAttribute(k, v);
  }
  for (const k of kids.flat()) {
    if (k === null || k === undefined || k === false) continue;
    e.appendChild(k instanceof Node ? k : document.createTextNode(String(k)));
  }
  return e;
}
const fmt = (v, d = 3) => (v === null || v === undefined || Number.isNaN(v)) ? "—" : (typeof v === "number" ? v.toFixed(d) : String(v));
const pct = (v, d = 1) => (v === null || v === undefined) ? "—" : (100 * v).toFixed(d) + "%";
const pill = (label) => el("span", { class: `pill ${label}` }, label.replaceAll("_", " "));
function table(cols, rows, opts = {}) {
  const t = el("table", {}, el("thead", {}, el("tr", {}, cols.map(c => el("th", { class: c.num ? "num" : "" }, c.h)))));
  const tb = el("tbody");
  rows.forEach(r => tb.appendChild(el("tr", {}, cols.map(c => {
    const v = c.f ? c.f(r) : r[c.k];
    return el("td", { class: c.num ? "num" : "" }, v instanceof Node ? v : (c.num ? fmt(v, c.d ?? 3) : (v ?? "—")));
  }))));
  t.appendChild(tb);
  return opts.scroll === false ? t : el("div", { class: "scroll" }, t);
}
function lineChart(series, { w = 760, h = 260, yMax = 100, yLabel = "", highlight = null } = {}) {
  const ns = "http://www.w3.org/2000/svg";
  const s = document.createElementNS(ns, "svg");
  s.setAttribute("viewBox", `0 0 ${w} ${h}`); s.setAttribute("width", "100%"); s.setAttribute("role", "img");
  s.setAttribute("aria-label", yLabel + " line chart");
  const pad = { l: 44, r: 90, t: 12, b: 28 };
  const xs = [...new Set(series.flatMap(sr => sr.points.map(p => p[0])))].sort((a, b) => a - b);
  if (!xs.length) return el("p", { class: "muted" }, "No data available.");
  const x = v => pad.l + (xs.length === 1 ? 0 : (xs.indexOf(v) / (xs.length - 1)) * (w - pad.l - pad.r));
  const y = v => h - pad.b - (v / yMax) * (h - pad.t - pad.b);
  const add = (tag, a, txt) => { const n = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(a)) n.setAttribute(k, v); if (txt) n.textContent = txt; s.appendChild(n); return n; };
  for (let g = 0; g <= 4; g++) { const v = yMax * g / 4; add("line", { x1: pad.l, x2: w - pad.r, y1: y(v), y2: y(v), stroke: "#e3e8ee" }); add("text", { x: 6, y: y(v) + 4, "font-size": 10, fill: "#5d6b7b" }, v.toFixed(yMax < 2 ? 2 : 0)); }
  xs.forEach(v => add("text", { x: x(v) - 12, y: h - 8, "font-size": 10, fill: "#5d6b7b" }, String(v)));
  const pal = ["#1f5f9e", "#0f766e", "#7c3aed", "#b45309", "#475569", "#be185d", "#4d7c0f", "#0e7490", "#b42318"];
  series.forEach((sr, i) => {
    const pts = sr.points.filter(p => p[1] !== null && p[1] !== undefined);
    if (!pts.length) return;
    const hi = highlight && sr.name === highlight;
    const col = hi ? "#b42318" : (sr.color || pal[i % pal.length]);
    add("polyline", { points: pts.map(p => `${x(p[0])},${y(p[1])}`).join(" "), fill: "none", stroke: col, "stroke-width": hi ? 3 : 1.5, opacity: highlight && !hi ? 0.55 : 1 });
    pts.forEach(p => { const c = add("circle", { cx: x(p[0]), cy: y(p[1]), r: hi ? 3.5 : 2.5, fill: col }); const t = document.createElementNS(ns, "title"); t.textContent = `${sr.name} ${p[0]}: ${p[1].toFixed(1)}`; c.appendChild(t); });
    const last = pts[pts.length - 1];
    add("text", { x: x(last[0]) + 6, y: y(last[1]) + 4, "font-size": 10, fill: col, "font-weight": hi ? 700 : 400 }, sr.name);
  });
  return s;
}
function barChart(items, { w = 700, h = 22, max = null, label = "value", fmtv = v => v.toFixed(1) } = {}) {
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg");
  const H = items.length * (h + 6) + 10, m = max ?? Math.max(...items.map(i => Math.abs(i.v || 0)), 1e-9);
  s.setAttribute("viewBox", `0 0 ${w} ${H}`); s.setAttribute("width", "100%"); s.setAttribute("role", "img"); s.setAttribute("aria-label", label);
  items.forEach((it, i) => {
    const yy = 5 + i * (h + 6), bw = ((it.v || 0) / m) * (w - 260);
    const t = document.createElementNS(ns, "text"); t.setAttribute("x", 0); t.setAttribute("y", yy + 15); t.setAttribute("font-size", 12); t.textContent = it.k; s.appendChild(t);
    const r = document.createElementNS(ns, "rect"); r.setAttribute("x", 200); r.setAttribute("y", yy); r.setAttribute("height", h); r.setAttribute("width", Math.max(0, bw)); r.setAttribute("fill", it.color || "#1f5f9e"); s.appendChild(r);
    const v = document.createElementNS(ns, "text"); v.setAttribute("x", 206 + Math.max(0, bw)); v.setAttribute("y", yy + 15); v.setAttribute("font-size", 12); v.textContent = it.v === null ? "—" : fmtv(it.v); s.appendChild(v);
  });
  return s;
}
const BANKS = {}; // cik -> {name, ticker}
async function banks() {
  if (Object.keys(BANKS).length) return BANKS;
  const r = await api("/api/companies");
  r.items.forEach(b => BANKS[b.cik] = b);
  return BANKS;
}
function errorBox(e) { return el("div", { class: "callout neg" }, "Could not load data: ", String(e.message || e)); }

/* ---------------- pages ---------------- */
async function pageHome() {
  const [prov, met] = await Promise.all([api("/api/data/provenance"), api("/api/research/metrics")]);
  const y1 = met.panel_primary_y1 || {};
  const counts = met.pilot_label_counts || {};
  const units = Object.values(counts).reduce((a, b) => a + b, 0);
  return el("div", {},
    el("h1", {}, "What do companies stop saying?"),
    el("p", { class: "lead" }, "Most financial-intelligence systems analyse what corporations disclose. SILENCE AI investigates what they stop disclosing: it compares each year's Form 10-K Risk Factors and XBRL financial data with the previous year's, separates genuine absence from rephrasing, renaming, relocation, reporting-regime change and extraction failure, and tests whether unusual omissions carry information about later financial difficulty."),
    el("div", { class: "callout info" }, "Research question: can AI identify meaningful omissions in corporate financial disclosures, and do these omissions add predictive value for future financial risk beyond conventional financial indicators?"),
    el("h2", {}, "Dataset coverage (from the project's own manifests)"),
    el("div", { class: "grid" },
      el("div", { class: "card kpi" }, el("div", { class: "v" }, prov.pilot_filings), el("div", { class: "l" }, "Pilot 10-K filings (9 banks, FY2014–2025)")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, units.toLocaleString()), el("div", { class: "l" }, "Risk-factor units compared")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, prov.panel_entities_included), el("div", { class: "l" }, "Banks in XBRL panel")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, (y1.summary ? (y1.summary.n.train + y1.summary.n.val + y1.summary.n.test).toLocaleString() : "—")), el("div", { class: "l" }, "Panel firm-years with outcomes"))),
    el("h2", {}, "Current research status"),
    el("div", { class: "callout neg" }, "Confirmatory panel tests (pre-registered; v3, after two rounds of AI review): H1, H4 and H5 were NOT supported for the primary outcome. Firm-specific XBRL omissions showed no association with next-year net losses/failures and the Corporate Silence Index did not improve out-of-sample prediction (see Research laboratory for the exact figures). The secondary outcome (dividend cuts, split-adjusted) shows no effect either."),
    el("div", { class: "callout" }, "Detection accuracy (H2, H3, H6, H7) is NOT EVALUATED: it requires human annotation of the frozen 400-item sample, which has not yet been done. A semi-synthetic benchmark (labelled exploratory) shows the semantic detector is conservative: it rarely labels deleted text as an omission at its frozen thresholds."),
    el("h2", {}, "Methodology in one paragraph"),
    el("p", {}, "Official SEC EDGAR filings are downloaded with provenance (SHA-256), parsed into blocks, and the Risk Factors section is located (including Exhibit 13 annual reports). Every sentence of each earlier risk-factor unit is matched against every narrative sentence of the whole later filing using a frozen pretrained Sentence-Transformer and four lexical baselines. A transparent rule set assigns one of eight classes with an abstention band; peer banks' simultaneous removals mark industry-wide changes. XBRL concept sets per filing give numerical omissions, with renames detected by value continuity and peer-common drops computed leave-one-out. A Corporate Silence Index (0–100) combines training-period percentiles of the components."),
    el("h2", {}, "Contribution claim (see research/novelty_assessment.md)"),
    el("p", {}, "Text-change analysis of 10-Ks is established (e.g. Brown & Tucker 2011; Cohen, Malloy & Nguyen 2020). The candidate contributions here are the explicit omission taxonomy with abstention and extraction-failure handling, whole-filing relocation search, peer-common and rename adjustment for XBRL omissions, and an honest test of incremental predictive value — classified as incremental extensions / potentially novel combinations, with originality not yet externally verified."));
}

async function pageDashboard() {
  const B = await banks();
  const data = await Promise.all(Object.keys(B).map(c => api(`/api/companies/${c}/silence-index`).then(d => [c, d]).catch(() => [c, null])));
  const years = [...new Set(data.flatMap(([c, d]) => d ? d.csi_text.map(r => r.fiscal_year) : []))].sort();
  const series = data.filter(([c, d]) => d).map(([c, d]) => ({ name: B[c].ticker, points: d.csi_text.map(r => [r.fiscal_year, r.csi]) }));
  const heat = el("table", { class: "heat" }, el("thead", {}, el("tr", {}, el("th", {}, "Bank"), years.map(y => el("th", { class: "num" }, y)))));
  const tb = el("tbody");
  data.forEach(([c, d]) => {
    const m = Object.fromEntries((d ? d.csi_text : []).map(r => [r.fiscal_year, r.csi]));
    tb.appendChild(el("tr", {}, el("td", {}, B[c].ticker), years.map(y => {
      const v = m[y]; const td = el("td", { class: "cell" }, v === undefined || v === null ? "—" : v.toFixed(0));
      if (v !== undefined && v !== null) td.style.background = `rgba(180,35,24,${(v / 100) * 0.55})`;
      return td;
    })));
  });
  heat.appendChild(tb);
  const met = await api("/api/research/metrics");
  const lc = met.pilot_label_counts || {};
  return el("div", {},
    el("h1", {}, "Research dashboard"),
    el("p", { class: "lead" }, "Corporate Silence Index (text + XBRL, equal weights) for the nine pilot registrants. 50 ≈ typical of FY2015–2019 pilot filings; higher = more unusual omission behaviour. Not a probability of distress."),
    el("div", { class: "card" }, lineChart(series, { yMax: 100, yLabel: "CSI", highlight: "SIVB" }),
      el("p", { class: "muted" }, "SVB (red) is shown for a retrospective case study; it was selected knowing it failed in March 2023. Its CSI was mid-ranked among peers in FY2021–FY2022.")),
    el("h2", {}, "CSI heat map"), el("div", { class: "scroll" }, heat),
    el("h2", {}, "Omission classifications across all pilot comparisons (detector output, not ground truth)"),
    el("div", { class: "card" }, barChart(Object.entries(lc).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({ k: k.replaceAll("_", " "), v, color: k === "potential_omission" ? "#b42318" : "#1f5f9e" })), { fmtv: v => v.toLocaleString(), label: "label counts" })),
    el("h2", {}, "Limitations"),
    el("ul", {}, el("li", {}, "Nine large banks; pilot selected with hindsight; descriptive only."),
      el("li", {}, "Detector labels not yet validated by human annotation."),
      el("li", {}, "CSI weights are equal (not optimised); two components are highly redundant (Spearman 0.91).")));
}

async function pageCompany(cikArg) {
  const B = await banks();
  const cik = cikArg || "719739";
  const sel = el("select", { "aria-label": "Company", onchange: e => { location.hash = `#/company/${e.target.value}`; } },
    Object.values(B).map(b => { const o = el("option", { value: b.cik }, `${b.ticker} — ${b.name}`); if (String(b.cik) === String(cik)) o.selected = true; return o; }));
  const [si, fil] = await Promise.all([api(`/api/companies/${cik}/silence-index`), api(`/api/companies/${cik}/filings`)]);
  const yearSel = el("select", { "aria-label": "Fiscal year" }, si.csi_text.map(r => el("option", { value: r.fiscal_year }, r.fiscal_year)));
  yearSel.value = si.csi_text.length ? si.csi_text[si.csi_text.length - 1].fiscal_year : "";
  const labSel = el("select", { "aria-label": "Label filter" }, ["", "potential_omission", "contextually_explained", "insufficient_evidence", "reduced_detail", "relocated", "rephrased", "unchanged"].map(l => el("option", { value: l }, l || "all labels")));
  const omBox = el("div");
  async function loadOm() {
    omBox.replaceChildren(el("p", { class: "muted" }, "Loading…"));
    const q = new URLSearchParams({ fiscal_year: yearSel.value, limit: 500 }); if (labSel.value) q.set("label", labSel.value);
    const r = await api(`/api/companies/${cik}/omissions?${q}`);
    omBox.replaceChildren(el("p", { class: "muted" }, `${r.total} units of FY${yearSel.value - 1} compared with FY${yearSel.value}. `, Object.entries(r.label_counts).map(([k, v]) => `${k}: ${v}`).join(" · ")),
      table([{ h: "Class", f: r => pill(r.label_sod) }, { h: "Conf.", k: "confidence_sod", num: true, d: 2 }, { h: "Retained", f: r => pct(r.frac_ret_cos, 0) }, { h: "Mean sim.", k: "mean_cos", num: true, d: 2 },
        { h: "Keyword baseline", k: "label_keyword" }, { h: "Earlier text", f: r => (r.text || "").slice(0, 220) + ((r.text || "").length > 220 ? "…" : "") },
        { h: "", f: r => el("a", { href: `#/evidence/${encodeURIComponent(r.unit_id)}` }, "evidence →") }], r.items));
  }
  yearSel.addEventListener("change", loadOm); labSel.addEventListener("change", loadOm);
  const view = el("div", {},
    el("h1", {}, "Company intelligence"), el("div", { class: "controls" }, sel),
    el("div", { class: "card" }, el("h3", {}, `${B[cik].name}: CSI-text by fiscal year`), lineChart([{ name: B[cik].ticker, points: si.csi_text.map(r => [r.fiscal_year, r.csi]) }], { yMax: 100, yLabel: "CSI" }),
      el("p", { class: "muted" }, "CSI-numeric (XBRL panel) for the same registrant: ", si.csi_numeric.map(r => `${r.fiscal_year}: ${fmt(r.csi_eq, 0)}`).join(" · ") || "not available")),
    el("h2", {}, "Disclosure changes and timeline of omissions"), el("div", { class: "controls" }, el("label", {}, "Later fiscal year ", yearSel), labSel), omBox,
    el("h2", {}, "Filings (official SEC sources)"),
    table([{ h: "FY", k: "fiscal_year" }, { h: "Filed", k: "filing_date" }, { h: "Documents", k: "doc_types" }, { h: "Risk Factors found", f: r => r.risk_found ? "yes" : "no" },
      { h: "Risk chars", k: "risk_chars", num: true, d: 0 }, { h: "Units", k: "risk_n_units", num: true, d: 0 }, { h: "Section end marker", k: "risk_end_text" },
      { h: "EDGAR index", f: r => r.index_url ? el("a", { href: r.index_url, target: "_blank", rel: "noopener" }, r.accession) : r.accession }], fil.items));
  await loadOm();
  return view;
}

async function pageCompare() {
  const yearSel = el("select", { "aria-label": "Fiscal year" }, [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025].map(y => el("option", { value: y }, y)));
  yearSel.value = 2022;
  const box = el("div");
  async function load() {
    const r = await api(`/api/companies/19617/peer-comparison?fiscal_year=${yearSel.value}`);
    box.replaceChildren(
      el("div", { class: "card" }, barChart(r.items.map(i => ({ k: i.bank, v: i.csi, color: i.bank === "SIVB" ? "#b42318" : "#1f5f9e" })), { max: 100, label: "CSI by bank" })),
      table([{ h: "Bank", k: "bank" }, { h: "CSI", k: "csi", num: true, d: 1 }, { h: "Omission share", f: r => pct(r.omission_share, 2) }, { h: "Semantic discontinuity", k: "semantic_discontinuity", num: true },
        { h: "Detail reduction", f: r => pct(r.detail_reduction, 1) }, { h: "Persistence", k: "persistence", num: true, d: 4 }, { h: "XBRL idiosyncratic drops", f: r => pct(r.xbrl_idiosyncratic_drop_rate, 1) },
        { h: "Potential omissions", k: "n_potential_omission", num: true, d: 0 }, { h: "Peer-explained", k: "n_contextually_explained", num: true, d: 0 }, { h: "Relocated", k: "n_relocated", num: true, d: 0 }], r.items));
  }
  yearSel.addEventListener("change", load);
  await load();
  return el("div", {}, el("h1", {}, "Corporate comparison"), el("p", { class: "lead" }, "Peer comparison of disclosure behaviour among the nine pilot registrants for the same fiscal year."),
    el("div", { class: "controls" }, el("label", {}, "Fiscal year ", yearSel)), box);
}

async function pageEvidence(uid) {
  const inp = el("input", { size: 46, placeholder: "unit id, e.g. 719739_0000719739-22-000014:0:512", value: uid || "" });
  const go = el("button", { onclick: () => { location.hash = `#/evidence/${encodeURIComponent(inp.value.trim())}`; } }, "Show evidence");
  const head = [el("h1", {}, "Evidence explorer"), el("p", { class: "lead" }, "Every classification is traceable to the original SEC documents. Open a unit from Company intelligence, or paste its id."), el("div", { class: "controls" }, inp, go)];
  if (!uid) return el("div", {}, ...head);
  let ev;
  try { ev = await api(`/api/evidence/${encodeURIComponent(uid)}`); } catch (e) { return el("div", {}, ...head, errorBox(e)); }
  return el("div", {}, ...head,
    el("div", { class: "card" },
      el("h3", {}, `${(BANKS[ev.cik] || {}).name || ev.cik}: FY${ev.earlier_fiscal_year} → FY${ev.later_fiscal_year}`), el("p", {}, pill(ev.classification), "  confidence ", fmt(ev.confidence, 2)),
      el("p", {}, el("b", {}, "Reason: "), ev.reason), el("p", { class: "muted" }, ev.comparison_method),
      el("h3", {}, "Earlier disclosure"), el("div", { class: "quote" }, ev.earlier_text),
      el("p", { class: "muted" }, "Category: ", ev.risk_category || "—", " · Source: ", el("a", { href: ev.earlier_document_url, target: "_blank", rel: "noopener" }, "earlier 10-K document"))),
    el("h2", {}, "Sentence-level evidence in the later filing (weakest match first)"),
    table([{ h: "Earlier sentence", k: "earlier_sentence" }, { h: "Closest sentence anywhere in later filing", k: "best_later_sentence" }, { h: "Semantic", k: "semantic_similarity", num: true, d: 2 },
      { h: "Jaccard", k: "lexical_jaccard", num: true, d: 2 }, { h: "Location", k: "later_location" }, { h: "Doc", f: r => r.later_document_url ? el("a", { href: r.later_document_url, target: "_blank", rel: "noopener" }, "open") : "—" }], ev.sentence_evidence),
    el("h2", {}, "Baselines and peer context"),
    el("p", {}, Object.entries(ev.baseline_labels).map(([k, v]) => `${k}: ${v}`).join(" · ")),
    el("p", {}, `Peer banks with similar text: ${ev.peer_context.peer_banks_with_similar_text}; share of them that dropped it: ${ev.peer_context.share_of_those_peers_that_dropped_it ?? "—"}`),
    el("h2", {}, "Alternative explanations"), el("ul", {}, ev.alternative_explanations.map(a => el("li", {}, a))),
    el("div", { class: "callout" }, ev.limitations), el("p", { class: "muted" }, "Annotation status: ", ev.annotation_status, " · Model: ", JSON.stringify(ev.model_version)));
}

async function pageLab() {
  const m = await api("/api/research/metrics");
  const y1 = m.panel_primary_y1, y2 = m.panel_secondary_y2;
  const hyp = (name, res, txt) => el("div", { class: "card" }, el("h3", {}, name), el("p", {}, txt), el("p", {}, el("span", { class: "pill notsig" }, res)));
  const ann = m.annotation_evaluation || { status: "not evaluated" };
  return el("div", {},
    el("h1", {}, "Research laboratory"),
    el("p", { class: "lead" }, "All numbers below are read from result files written by the experiment scripts (experiments/registry.jsonl). These are the v3 results after two rounds of independent review; superseded results are kept in results/*_superseded/. Negative and inconclusive results are shown as they are."),
    el("h2", {}, "Confirmatory hypotheses (P2 XBRL bank panel, outcome Y1: next-year net loss or failure)"),
    y1 ? el("div", { class: "grid" },
      hyp("H1 association", "not supported", `Odds ratio per training SD of idiosyncratic XBRL drop rate = ${fmt(y1.H1_primary.odds_ratio_per_train_sd, 2)} (95% CI ${fmt(y1.H1_primary.or_ci95[0], 2)}–${fmt(y1.H1_primary.or_ci95[1], 2)}), p = ${fmt(y1.H1_primary.p_value, 3)}; n = ${y1.H1_primary.n}.`),
      hyp("H4 incremental prediction", "not supported", `Test ΔAUC (controls + CSI vs controls) = ${fmt(y1.H4_primary.auc_diff, 3)} (95% CI ${fmt(y1.H4_primary.ci_low, 3)} to ${fmt(y1.H4_primary.ci_high, 3)}), p = ${fmt(y1.H4_primary.p_value, 3)}; Holm-adjusted ${fmt(y1.holm_adjusted_p.H4, 3)}.`),
      hyp("H5 persistence", "not supported (difference)", `Persistent idiosyncratic drop β = ${fmt(y1.H5_primary.coef_persistent, 3)} (p = ${fmt(y1.H5_primary.p_persistent, 3)}); new drop β = ${fmt(y1.H5_primary.coef_new_idiosyncratic, 3)}; difference p = ${fmt(y1.H5_primary.p_value_diff, 3)}.`))
      : el("p", { class: "muted" }, "Not evaluated."),
    el("h3", {}, "Model comparison — test period (10-Ks filed 2023-01-01 onward, FY ≤ 2024)"),
    table([{ h: "Model", k: "model" }, { h: "Family", k: "family" }, { h: "Val AUC", k: "val_roc_auc", num: true }, { h: "Test n+", k: "test_n_pos", num: true, d: 0 },
      { h: "Test ROC-AUC", k: "test_roc_auc", num: true }, { h: "Test PR-AUC", k: "test_pr_auc", num: true }, { h: "Test Brier", k: "test_brier", num: true, d: 4 }, { h: "Recall@FPR10%", k: "test_recall_at_fpr10", num: true }], m.panel_model_comparison_y1 || []),
    el("figure", {}, el("img", { src: "/figures/panel_roc_calibration_y1_adverse.png", alt: "ROC and calibration curves on the test period" }), el("figcaption", {}, "Test-period ROC and calibration (generated by scripts/run_panel_experiments.py).")),
    el("h3", {}, "Secondary outcome Y2 (dividend cut)"),
    y2 ? el("p", {}, `Secondary outcome with split-adjusted labels (v3): H1: OR/SD ${fmt(y2.H1_primary.odds_ratio_per_train_sd, 2)} (p = ${fmt(y2.H1_primary.p_value, 3)}); H4: ΔAUC ${fmt(y2.H4_primary.auc_diff, 3)} (CI ${fmt(y2.H4_primary.ci_low, 3)} to ${fmt(y2.H4_primary.ci_high, 3)}, p = ${fmt(y2.H4_primary.p_value, 3)}).`) : el("p", { class: "muted" }, "Not evaluated."),
    el("h2", {}, "Detection accuracy against human labels (H2, H3, H6, H7)"),
    el("div", { class: "callout" }, ann.status === "evaluated" ? JSON.stringify(ann.binary) : "Not evaluated — no human annotations yet (400-item frozen sample awaiting the researcher)."),
    el("h2", {}, "Semi-synthetic benchmark (exploratory; deleted/moved real paragraphs)"),
    table([{ h: "Method", k: "method" }, { h: "Strict recall on deleted", f: r => pct(r.recall_deleted) }, { h: "Omission or reduced on deleted", f: r => pct(r.omission_or_reduced_on_deleted) },
      { h: "False omission (relocated)", f: r => pct(r.false_omission_relocated) }, { h: "False omission (kept)", f: r => pct(r.false_omission_kept) }, { h: "Relocation detected", f: r => r.relocation_detected === null || r.relocation_detected === undefined ? "—" : pct(r.relocation_detected) }], m.semisynthetic_benchmark || [], { scroll: false }),
    el("p", { class: "muted" }, "Interpretation: lexical methods catch mechanically deleted text far better than the semantic detector at its frozen thresholds; the benchmark does not test robustness to real rephrasing, where lexical methods are expected to over-flag. Threshold sensitivity:"),
    table([{ h: "omission threshold", k: "omission_semantic", num: true, d: 2 }, { h: "partial frac", k: "unit_partial_frac", num: true, d: 1 }, { h: "Synthetic recall", f: r => pct(r.synthetic_recall_deleted) },
      { h: "Real pilot units flagged", k: "real_pilot_units_flagged", num: true, d: 0 }], m.sod_threshold_sensitivity || [], { scroll: false }),
    el("figure", {}, el("img", { src: "/figures/panel_csi_by_year.png", alt: "CSI-numeric distribution by year (v2)" }), el("figcaption", {}, "CSI-numeric distribution by year in the bank panel.")));
}

async function pageExplain(cikArg, fyArg) {
  const B = await banks();
  const cik = cikArg || "719739", fy = fyArg || "2022";
  const sel = el("select", { "aria-label": "Company" }, Object.values(B).map(b => { const o = el("option", { value: b.cik }, b.ticker); if (String(b.cik) === String(cik)) o.selected = true; return o; }));
  const ysel = el("select", { "aria-label": "Fiscal year" }, [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025].map(y => el("option", { value: y }, y))); ysel.value = fy;
  const go = el("button", { onclick: () => { location.hash = `#/explain/${sel.value}/${ysel.value}`; } }, "Explain");
  let ex;
  try { ex = await api(`/api/companies/${cik}/evidence?fiscal_year=${fy}`); } catch (e) { return el("div", {}, el("h1", {}, "Model explainability"), el("div", { class: "controls" }, sel, ysel, go), errorBox(e)); }
  return el("div", {}, el("h1", {}, "Model explainability"), el("p", { class: "lead" }, "Additive decomposition of an individual CSI score. Each component's contribution (in index points) is exact; the explanation is statistical, not causal."),
    el("div", { class: "controls" }, sel, ysel, go),
    el("div", { class: "grid" }, el("div", { class: "card kpi" }, el("div", { class: "v" }, fmt(ex.csi, 1)), el("div", { class: "l" }, `CSI ${B[cik].ticker} FY${fy}`)),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, fmt(ex.peer_median_csi_same_year, 1)), el("div", { class: "l" }, "Peer median same year")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, `${ex.rank_among_pilot_banks ?? "—"} / ${ex.n_pilot_banks_same_year}`), el("div", { class: "l" }, "Rank (1 = highest)")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, pct(ex.csi_coverage, 0)), el("div", { class: "l" }, "Coverage (confidence)"))),
    el("h2", {}, "Contributions to the index"),
    el("div", { class: "card" }, barChart(ex.components.map(c => ({ k: c.component, v: c.contribution_points })), { label: "contributions", fmtv: v => v.toFixed(1) + " pts" })),
    table([{ h: "Component", k: "component" }, { h: "Raw value", k: "raw_value", num: true, d: 5 }, { h: "Training percentile", k: "training_percentile", num: true, d: 2 }, { h: "Weight", k: "weight", num: true, d: 3 }, { h: "Points", k: "contribution_points", num: true, d: 2 }], ex.components, { scroll: false }),
    el("h2", {}, "Flagged units"), ex.flagged_units.length ? table([{ h: "Class", f: r => pill(r.label_sod) }, { h: "Confidence", k: "confidence_sod", num: true, d: 2 }, { h: "", f: r => el("a", { href: `#/evidence/${encodeURIComponent(r.unit_id)}` }, "evidence →") }], ex.flagged_units, { scroll: false }) : el("p", { class: "muted" }, "None."),
    el("h2", {}, "XBRL numerical changes"), el("p", {}, `Renamed: ${ex.xbrl_drops.renamed} · peer-common: ${ex.xbrl_drops.peer_common} · idiosyncratic: ${ex.xbrl_drops.idiosyncratic}`),
    el("p", { class: "muted" }, ex.xbrl_drops.idiosyncratic_concepts.join(", ")),
    el("div", { class: "callout info" }, ex.interpretation));
}

function pageMethodology() {
  const steps = ["SEC EDGAR (10-K + Exhibit 13, XBRL facts)", "Parse HTML → blocks; locate Risk Factors", "Corporate memory: units + sentences + embeddings", "Semantic Omission Detector + lexical baselines", "Peer context (text) · rename & peer-common (XBRL)", "Corporate Silence Index (training percentiles)", "Temporal risk models (chronological splits)", "Explainability: evidence cards, contributions"];
  const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg");
  s.setAttribute("viewBox", "0 0 760 120"); s.setAttribute("width", "100%"); s.setAttribute("role", "img"); s.setAttribute("aria-label", "pipeline diagram");
  steps.forEach((t, i) => {
    const x = 6 + (i % 4) * 188, y = 6 + Math.floor(i / 4) * 58;
    const r = document.createElementNS(ns, "rect"); Object.entries({ x, y, width: 176, height: 46, rx: 6, fill: "#eaf1f9", stroke: "#1f5f9e" }).forEach(([k, v]) => r.setAttribute(k, v)); s.appendChild(r);
    const tx = document.createElementNS(ns, "text"); tx.setAttribute("x", x + 8); tx.setAttribute("y", y + 27); tx.setAttribute("font-size", 10.5); tx.textContent = `${i + 1}. ${t}`.slice(0, 40); s.appendChild(tx);
  });
  return el("div", {}, el("h1", {}, "Methodology"), el("div", { class: "card" }, s),
    el("h2", {}, "Corporate Silence Index"),
    el("div", { class: "quote" }, "CSI(i,t) = 100 × Σ_k w_k · x_k(i,t),   w_k ≥ 0, Σ w_k = 1\nx_k(i,t) = F̂_k(raw_k(i,t)),  F̂_k = empirical CDF of component k over training firm-years (FY2015–2019)\nMissing components: weights renormalised; coverage = Σ available nominal weights; CSI withheld if coverage < 0.5"),
    el("h2", {}, "Unit classification rules (frozen thresholds)"),
    el("ul", {}, el("li", {}, "retained share r = char-weighted share of the unit's sentences whose best cosine match anywhere in the later filing ≥ 0.80"),
      el("li", {}, "r ≥ 0.80 → relocated if ≥50% of retained sentences have no retained match inside the later Risk Factors; else unchanged (≥80% near-verbatim, Jaccard ≥ 0.90) or rephrased"),
      el("li", {}, "0.30 ≤ r < 0.80 → reduced detail"), el("li", {}, "r < 0.30 and mean best cosine < 0.62 → potential omission; 0.62–0.68 → insufficient evidence (abstain)"),
      el("li", {}, "potential omission also dropped by ≥ 50% of ≥ 2 peer banks with similar text (cos ≥ 0.60) represented by their latest comparison filed in the prior 365 days → contextually explained (an industry-wide change, not proof of a legitimate reason)"),
      el("li", {}, "either filing failing extraction checks → extraction failure (never an omission)")),
    el("h2", {}, "Hypotheses and design"),
    el("p", {}, "H1–H7 as in research/research_protocol.md (frozen 2026-12-12 before outcomes were computed). Chronological splits: train FY2015–2019, validation FY2020–2021, test FY2022–2024; all transforms fitted on training years; firm-clustered inference; Holm correction across H1, H4, H5."),
    el("h2", {}, "Limitations"), el("ul", {}, ["9-bank pilot with hindsight selection", "net loss is a coarse distress proxy; SEC-registered bank failures are very rare (3 linked)", "current SIC classification", "no human ground truth yet", "single frozen embedding model; English US filings only"].map(t => el("li", {}, t))));
}

async function pageProvenance() {
  const p = await api("/api/data/provenance");
  return el("div", {}, el("h1", {}, "Data provenance"),
    el("div", { class: "grid" }, el("div", { class: "card kpi" }, el("div", { class: "v" }, p.provenance_records.toLocaleString()), el("div", { class: "l" }, "Provenance records (URL + SHA-256)")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, p.pilot_documents), el("div", { class: "l" }, "Pilot documents")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, (p.pilot_documents_bytes / 1e6).toFixed(0) + " MB"), el("div", { class: "l" }, "Pilot bytes incl. XBRL facts")),
      el("div", { class: "card kpi" }, el("div", { class: "v" }, `${p.panel_entities_included} / ${p.panel_entities_screened}`), el("div", { class: "l" }, "Panel entities included / screened"))),
    el("h2", {}, "Official sources"), el("ul", {}, p.sources.map(s => el("li", {}, el("a", { href: s.url, target: "_blank", rel: "noopener" }, s.name)))),
    el("p", { class: "muted" }, "First Republic Bank is not included: it filed periodic reports with the FDIC, not the SEC. FDIC's website refuses automated access; only the official BankFind API is used."),
    el("h2", {}, "Pilot filings"), table([{ h: "Company", k: "company" }, { h: "Form", k: "form" }, { h: "FY", k: "fiscal_year" }, { h: "Filed", k: "filing_date" }, { h: "Status", k: "status" },
      { h: "Accession", f: r => r.index_url ? el("a", { href: r.index_url, target: "_blank", rel: "noopener" }, r.accession) : r.accession }], p.filings));
}

function pageDocs() {
  const docs = [["research/research_protocol.md", "Frozen research protocol"], ["research/novelty_assessment.md", "Novelty assessment"], ["research/literature_review.md", "Literature review"],
    ["research/research_gap.md", "Research gap"], ["paper/main.tex", "Working paper (LaTeX)"], ["docs/CSI_METHODOLOGY.md", "CSI methodology"], ["docs/ANNOTATION_GUIDE.md", "Annotation guide"],
    ["docs/AI_ASSISTANCE_DISCLOSURE.md", "AI assistance disclosure"], ["docs/KNOWN_LIMITATIONS.md", "Known limitations"], ["learning/SILENCE_AI_COMPLETE_HANDBOOK.md", "Learning handbook"], ["CITATION.cff", "Citation information"]];
  return el("div", {}, el("h1", {}, "Research documentation"), el("p", { class: "lead" }, "Documents live in the repository (paths below). Citation: see CITATION.cff — this is an unpublished, non-peer-reviewed independent project."),
    table([{ h: "Document", k: 1 }, { h: "Repository path", k: 0 }], docs, { scroll: false }),
    el("div", { class: "callout info" }, "AI assistance: the software, analyses and document drafts were produced by an AI coding assistant under the author's direction (see docs/AI_ASSISTANCE_DISCLOSURE.md). The author's own verified activities are recorded in docs/RESEARCHER_ACTIVITY_LOG.md."));
}

/* ---------------- router ---------------- */
const routes = { home: pageHome, dashboard: pageDashboard, company: pageCompany, compare: pageCompare, evidence: pageEvidence, lab: pageLab, explain: pageExplain, methodology: pageMethodology, provenance: pageProvenance, docs: pageDocs };
async function render() {
  const [, name = "home", ...args] = (location.hash || "#/home").split("/");
  document.querySelectorAll(".sidenav a").forEach(a => a.classList.toggle("active", a.getAttribute("href") === `#/${name}`));
  $main.replaceChildren(el("p", { class: "muted" }, "Loading…"));
  try {
    await banks();
    const view = await (routes[name] || pageHome)(...args.map(decodeURIComponent));
    $main.replaceChildren(view);
  } catch (e) { $main.replaceChildren(errorBox(e)); }
  $main.focus();
}
window.addEventListener("hashchange", render);
render();
