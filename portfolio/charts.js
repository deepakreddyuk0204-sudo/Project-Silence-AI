/* Self-contained charts for the portfolio (data embedded by scripts/build_portfolio.py). */
"use strict";
(function () {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.getElementById("csi"), toggles = document.getElementById("toggles");
  const pal = { SIVB: "#b4441e", JPM: "#1f5f9e", BAC: "#0f766e", C: "#7c3aed", WFC: "#a16207", GS: "#475569", MS: "#be185d", USB: "#4d7c0f", PNC: "#c026d3" };
  const shown = new Set(["SIVB", "JPM", "PNC", "USB"]);
  const W = 900, H = 320, pad = { l: 40, r: 60, t: 14, b: 30 };
  const yrs = PILOT.years, x = i => pad.l + i * (W - pad.l - pad.r) / (yrs.length - 1), y = v => H - pad.b - v / 100 * (H - pad.t - pad.b);
  function add(tag, attrs, text) { const n = document.createElementNS(ns, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (text !== undefined) n.textContent = text; svg.appendChild(n); return n; }
  function draw() {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    [0, 25, 50, 75, 100].forEach(v => { add("line", { x1: pad.l, x2: W - pad.r, y1: y(v), y2: y(v), stroke: "#e6e9ee" }); add("text", { x: 8, y: y(v) + 4 }, String(v)); });
    yrs.forEach((yr, i) => add("text", { x: x(i) - 12, y: H - 8 }, String(yr)));
    const labels = [];
    Object.entries(PILOT.series).forEach(([bank, vals]) => {
      if (!shown.has(bank)) return;
      const pts = vals.map((v, i) => v === null ? null : [x(i), y(v), yrs[i], v]).filter(Boolean);
      add("polyline", { points: pts.map(p => p[0] + "," + p[1]).join(" "), fill: "none", stroke: pal[bank] || "#333", "stroke-width": bank === "SIVB" ? 3 : 1.8 });
      pts.forEach(p => { const c = add("circle", { cx: p[0], cy: p[1], r: 3, fill: pal[bank] || "#333" }); const t = document.createElementNS(ns, "title"); t.textContent = bank + " " + p[2] + ": " + p[3]; c.appendChild(t); });
      const last = pts[pts.length - 1]; labels.push({ bank, x: last[0] + 6, y: last[1] + 4 });
    });
    // nudge end labels apart so they never overlap (minimum 12 px between baselines)
    labels.sort((a, b) => a.y - b.y);
    for (let i = 1; i < labels.length; i++) if (labels[i].y - labels[i - 1].y < 12) labels[i].y = labels[i - 1].y + 12;
    labels.forEach(l => add("text", { x: l.x, y: l.y, fill: pal[l.bank], "font-weight": "600" }, l.bank));
  }
  Object.keys(PILOT.series).forEach(bank => {
    const b = document.createElement("button"); b.type = "button"; b.textContent = bank; b.setAttribute("aria-pressed", shown.has(bank));
    b.addEventListener("click", () => { shown.has(bank) ? shown.delete(bank) : shown.add(bank); b.setAttribute("aria-pressed", shown.has(bank)); draw(); });
    toggles.appendChild(b);
  });
  draw();
  const bars = document.getElementById("bars"), lo = 0.5, hi = 0.9;
  MODELS.forEach((m, i) => {
    const row = document.createElement("div"); row.className = "bar" + (i === 0 ? " base" : "");
    const name = document.createElement("span"); name.textContent = m.name;
    const track = document.createElement("div"); track.className = "track";
    const fill = document.createElement("div"); fill.className = "fill"; fill.style.width = Math.max(0, (m.auc - lo) / (hi - lo) * 100) + "%";
    track.appendChild(fill);
    const v = document.createElement("span"); v.className = "v"; v.textContent = m.auc.toFixed(3);
    row.append(name, track, v); bars.appendChild(row);
  });
  const axis = document.createElement("p"); axis.className = "note"; axis.textContent = "Bar scale starts at 0.5 (chance) and ends at 0.9."; bars.appendChild(axis);
})();
