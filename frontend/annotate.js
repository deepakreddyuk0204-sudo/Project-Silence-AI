"use strict";
const LABELS = ["unchanged", "rephrased", "renamed", "relocated", "reduced_detail", "legitimately_discontinued", "regulatory_or_standard_change", "potential_omission", "extraction_failure", "insufficient_evidence"];
let items = [], i = 0;
const $ = id => document.getElementById(id);
function el(tag, attrs = {}, ...kids) { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) { if (k.startsWith("on")) e.addEventListener(k.slice(2), v); else e.setAttribute(k, v); } kids.flat().forEach(k => e.appendChild(k instanceof Node ? k : document.createTextNode(String(k ?? "")))); return e; }
async function load() {
  // page through the whole split (held-out has 300 items); "already annotated" is per annotator
  items = []; let offset = 0, total = 1;
  const who = $("annot").value.trim();
  while (offset < total) {
    const q = new URLSearchParams({ split: $("split").value, limit: 100, offset });
    if (/^[A-Za-z0-9_-]{1,20}$/.test(who)) q.set("annotator_id", who);
    const j = await (await fetch(`/api/annotations/items?${q}`)).json();
    total = j.total; items = items.concat(j.items); offset += j.items.length;
    if (!j.items.length) break;
  }
  i = 0; show();
}
function show() {
  const it = items[i]; if (!it) { $("item").replaceChildren(el("p", {}, "No items.")); return; }
  $("pos").textContent = `${i + 1} / ${items.length}` + (it.already_annotated ? " (already annotated)" : "");
  const lab = el("select", { id: "lab" }, el("option", { value: "" }, "— choose label —"), LABELS.map(l => el("option", { value: l }, l)));
  const conf = el("select", { id: "conf" }, ["1 guess", "2 fairly sure", "3 certain"].map((t, k) => el("option", { value: k + 1 }, t)));
  const loc = el("input", { id: "loc", size: 60, placeholder: "where found (or 'not found')", maxlength: 300 });
  const alt = el("textarea", { id: "alt", rows: 2, cols: 70, placeholder: "alternative explanation", maxlength: 1000 });
  const notes = el("textarea", { id: "notes", rows: 2, cols: 70, placeholder: "notes", maxlength: 2000 });
  const msg = el("p", { class: "muted" });
  const save = el("button", { onclick: async () => {
    const body = { item_id: it.item_id, human_label: lab.value, human_confidence: Number(conf.value), evidence_location: loc.value, alternative_explanation: alt.value, annotator_id: $("annot").value.trim(), notes: notes.value };
    const r = await fetch("/api/annotations", { method: "POST", headers: { "Content-Type": "application/json", "X-Annotation-Token": $("tok").value }, body: JSON.stringify(body) });
    const j = await r.json(); msg.textContent = r.ok ? `Saved ${it.item_id}.` : `Not saved: ${JSON.stringify(j.detail)}`;
    if (r.ok) { it.already_annotated = true; if (i < items.length - 1) { i++; show(); } }
  } }, "Save label");
  const cand = k => el("div", { class: "quote" }, it[k] || "—");
  $("item").replaceChildren(el("div", { class: "card" },
    el("h3", {}, `${it.item_id} · ${it.company} · FY${it.earlier_fiscal_year} → FY${it.later_fiscal_year} · ${it.unit_type}`),
    el("p", { class: "muted" }, `Category: ${it.risk_category || "—"} · Headline: ${(it.risk_headline || "—").slice(0, 160)}`),
    el("h3", {}, "Earlier disclosure"), el("div", { class: "quote" }, it.earlier_text),
    el("h3", {}, "Closest sentences in the later filing — by meaning"), cand("closest_semantic_1"), cand("closest_semantic_2"), cand("closest_semantic_3"),
    el("h3", {}, "Closest sentences in the later filing — by word overlap"), cand("closest_lexical_1"), cand("closest_lexical_2"), cand("closest_lexical_3"),
    el("p", {}, el("a", { href: it.earlier_filing_url, target: "_blank", rel: "noopener" }, "earlier filing"), " · ",
      el("a", { href: it.later_filing_primary_url, target: "_blank", rel: "noopener" }, "later 10-K"), it.later_filing_ex13_url ? " · " : "",
      it.later_filing_ex13_url ? el("a", { href: it.later_filing_ex13_url, target: "_blank", rel: "noopener" }, "later Exhibit 13") : ""),
    el("div", { class: "controls" }, lab, conf), loc, el("br"), alt, el("br"), notes, el("br"), save, msg));
}
$("prev").onclick = () => { if (i > 0) { i--; show(); } };
$("next").onclick = () => { if (i < items.length - 1) { i++; show(); } };
$("split").onchange = load;
$("annot").onchange = load;
load();
