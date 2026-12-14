/* research.js — the research dashboard.
 * Every number comes from the Python engine through /api/*; this file only lays it out. */
"use strict";

const { s, h, fmt } = C;
const $ = id => document.getElementById(id);

const S = {
  state: null, board: null, cat: {}, sel: null, selDetail: null,
  view: "results", run: null, runData: null, runGamma: null, polling: false,
  cfg: { x: "max_dd", y: null, extra: [], filters: [], gamma: null, onlyStarred: false, rankBy: null },
};
try { Object.assign(S.cfg, JSON.parse(localStorage.getItem("research.cfg") || "{}")); } catch (e) { /* private mode */ }
const saveCfg = () => { try { localStorage.setItem("research.cfg", JSON.stringify(S.cfg)); } catch (e) { /* ignore */ } };

/* ═══════════════════════ api ═══════════════════════ */
async function api(path, body) {
  const r = await fetch(path, body === undefined ? { cache: "no-store" } :
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
function toast(msg) {
  const t = $("toast");
  t.textContent = msg;
  t.classList.add("on");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => t.classList.remove("on"), 2600);
}

/* ═══════════════════════ shared bits ═══════════════════════ */
const CLASS_VAR = k => `var(--c-${k})`;
function tickerClass(t, assets) { return (assets && assets.ticker_class[t]) || "factor"; }
function classOrder(assets) { return (assets ? assets.classes.map(c => c.key) : []); }

/* Composition bar: segments grouped by class, largest first inside a class. */
function compBar(weights, assets, big = false) {
  const order = classOrder(assets);
  const items = Object.entries(weights).filter(([, w]) => w >= 0.002)
    .sort((a, b) => (order.indexOf(tickerClass(a[0], assets)) - order.indexOf(tickerClass(b[0], assets))) || b[1] - a[1]);
  const bar = h("div", { class: "comp" + (big ? " big" : "") });
  for (const [t, w] of items) {
    const seg = h("div", { style: { flex: `${w} 0 0`, background: CLASS_VAR(tickerClass(t, assets)) } });
    seg.addEventListener("pointermove", e => C.tip(e, [h("div", { class: "t-title", text: t }),
      C.tipRow((assets.classes.find(c => c.key === tickerClass(t, assets)) || {}).label || "", fmt.pct(w))]));
    seg.addEventListener("pointerleave", C.untip);
    bar.appendChild(seg);
  }
  return bar;
}
function classLegend(assets, present) {
  return h("div", { class: "legend" }, assets.classes.filter(c => !present || present.has(c.key))
    .map(c => h("span", {}, [h("i", { style: { background: CLASS_VAR(c.key) } }), c.label])));
}
function allocList(weights, assets) {
  const items = Object.entries(weights).sort((a, b) => b[1] - a[1]);
  const max = Math.max(...items.map(x => x[1]), 0.01);
  return h("div", { class: "alloc" }, items.flatMap(([t, w]) => [
    h("span", { class: "t", text: t }),
    h("div", {}, h("div", { class: "bar", style: { width: (w / max * 100) + "%", background: CLASS_VAR(tickerClass(t, assets)) } })),
    h("span", { class: "v", text: fmt.pct(w, 1) }),
  ]));
}
const meta = key => S.cat[key] || { key, label: key, unit: "pct", direction: "max" };
const fmtM = (key, v) => C.fmtUnit(meta(key).unit, v);
const better = key => meta(key).direction === "min" ? "← better" : "better →";
const midGamma = () => { const g = (S.state && S.state.protocol.gammas) || [3]; return g[Math.floor(g.length / 2)]; };
const gtag = g => "g" + String(+g);

/* ═══════════════════════ polling ═══════════════════════ */
let lastVersion = null, lastRunsFp = null;
async function poll() {
  try {
    const st = await api("/api/state");
    $("live").classList.remove("off");
    S.state = st;
    const fp = JSON.stringify(st.runs.map(r => [r.name, r.state, r.iterations, r.proposals, r.status]));
    renderHeader();
    if (st.version !== lastVersion) {
      lastVersion = st.version;
      renderTiles();
      await loadBoard();
    }
    if (fp !== lastRunsFp) {
      lastRunsFp = fp;
      renderRunList();
      if (S.view === "runs") await loadRun(false);
    } else if (S.view === "runs" && S.runData && S.runData.state === "running") {
      await loadRun(false);
    }
  } catch (e) {
    $("live").classList.add("off");
    $("meta").textContent = "app unreachable: " + e.message;
  }
}

function renderHeader() {
  const st = S.state;
  const job = st.job || {};
  let txt = `data ${st.data.window[0]} → ${st.data.window[1]} · ${st.data.months} months`;
  if (job.state === "running") txt = `verifying ${job.done || 0}/${job.total || "?"} · ` + txt;
  $("meta").textContent = txt;
}

/* ═══════════════════════ RESULTS ═══════════════════════ */
function renderTiles() {
  const st = S.state, c = st.counts, p = st.protocol, job = st.job || {};
  const tile = (label, value, note, cls) => h("div", { class: "tile " + (cls || "") }, [
    h("div", { class: "label", text: label }), h("div", { class: "value", text: value }),
    note ? (note instanceof Node ? note : h("div", { class: "note", text: note })) : null]);
  const prog = job.state === "running"
    ? h("div", {}, [h("div", { class: "note", text: `verifying: ${job.done || 0} of ${job.total}` }),
      h("div", { class: "progress" }, h("div", { style: { width: (100 * (job.done || 0) / Math.max(1, job.total)) + "%" } }))])
    : (c.pending ? h("div", { class: "note", text: "awaiting verification" }) : h("div", { class: "note", text: "all verified" }));
  $("tiles").replaceChildren(
    tile("Verified portfolios", fmt.int(c.verified), `of ${fmt.int(c.discovered)} discovered`, "accent"),
    tile("Pending", fmt.int(c.pending), prog),
    tile("Sources", fmt.int(st.runs.length) + " runs", "plus library and baselines"),
    tile("Data", `${st.data.months} months`, `${st.data.window[0]} → ${st.data.window[1]} · ${st.data.tickers.length} asset`),
    tile("Protocol", `${fmt.int(p.n_sim)} sims`, `${p.n_histories} resampled histories · γ ${p.gammas.join(", ")} · fixed seed`),
    tile("Current portfolio", st.current || "none", st.current ? "reference for the deltas" : "pick it in the app panel"),
  );
  const old = st.older_verifications || [];
  const box = $("stale-box");
  if (old.length || c.stale) {
    box.classList.remove("hidden");
    box.textContent = `There are ${old.length} earlier measurement sets (different data or protocol: ` +
      old.map(o => `${o.window ? o.window.join("→") : "?"}, ${o.n} portfolios`).join("; ") +
      `). They stay in the ledger but are never mixed with these: only numbers measured on the current data are shown here.` +
      (c.stale ? ` ${c.stale} portfolios still need re-verification.` : "");
  } else box.classList.add("hidden");
}

async function loadBoard() {
  if (!S.state) return;
  if (!S.cfg.gamma) S.cfg.gamma = midGamma();
  if (!S.cfg.y) S.cfg.y = "rs_mean_" + gtag(S.cfg.gamma);
  const objectives = [S.cfg.x, S.cfg.y, ...S.cfg.extra].filter((k, i, a) => k && a.indexOf(k) === i)
    .map(k => [k, (S.cat[k] || {}).direction || (k.includes("dd") || k === "ter" || k === "turnover" ? "min" : "max")]);
  try {
    S.board = await api("/api/board", {
      objectives, filters: S.cfg.filters.map(f => [f.key, f.op, f.value]),
      rank_by: S.cfg.rankBy, equiv_gamma: S.cfg.gamma, only_starred: S.cfg.onlyStarred,
    });
  } catch (e) { toast("Error: " + e.message); return; }
  S.cat = Object.fromEntries(S.board.catalog.map(m => [m.key, m]));
  if (!S.sel) {
    const rec = S.board.rows.find(r => r.recommended) || S.board.rows[0];
    S.sel = rec ? rec.id : null;
  }
  renderControls();
  renderFrontier();
  renderTable();
  renderDetail();
}

function metricSelect(id, value, onChange, { withWeights = false } = {}) {
  const sel = $(id) || h("select");
  sel.replaceChildren();
  const groups = {};
  for (const m of S.board.catalog) {
    if (!withWeights && m.group === "Weights") continue;
    (groups[m.group] = groups[m.group] || []).push(m);
  }
  for (const [g, ms] of Object.entries(groups)) {
    const og = h("optgroup", { label: g });
    for (const m of ms) og.appendChild(h("option", { value: m.key, text: m.label, selected: m.key === value ? "" : null }));
    sel.appendChild(og);
  }
  sel.value = value;
  sel.onchange = () => onChange(sel.value);
  return sel;
}

function renderControls() {
  metricSelect("ax-x", S.cfg.x, v => { S.cfg.x = v; saveCfg(); loadBoard(); });
  metricSelect("ax-y", S.cfg.y, v => { S.cfg.y = v; saveCfg(); loadBoard(); });

  const ex = $("extra-obj");
  ex.replaceChildren(...S.cfg.extra.map(k => h("span", { class: "chip on" }, [meta(k).label + " " + (meta(k).direction === "min" ? "↓" : "↑"),
    h("span", { class: "x", text: "×", onclick: () => { S.cfg.extra = S.cfg.extra.filter(x => x !== k); saveCfg(); loadBoard(); } })])));
  const add = metricSelect(null, "", v => { if (v && !S.cfg.extra.includes(v)) { S.cfg.extra.push(v); saveCfg(); loadBoard(); } });
  add.insertBefore(h("option", { value: "", text: "+ objective", selected: "" }), add.firstChild);
  add.value = "";
  ex.appendChild(add);

  const fl = $("filters");
  fl.replaceChildren(...S.cfg.filters.map((f, i) => h("span", { class: "chip on" }, [
    `${meta(f.key).label} ${f.op === "<=" ? "≤" : "≥"} ${fmtM(f.key, f.value)}`,
    h("span", { class: "x", text: "×", onclick: () => { S.cfg.filters.splice(i, 1); saveCfg(); loadBoard(); } })])));
  const fk = metricSelect(null, "w_GOLD", () => {}, { withWeights: true });
  const op = h("select", {}, [h("option", { value: "<=", text: "≤" }), h("option", { value: ">=", text: "≥" })]);
  const val = h("input", { type: "number", step: "any", style: { width: "74px" }, placeholder: "%" });
  const addBtn = h("button", { class: "btn ghost", text: "+ filter", onclick: () => {
    const v = parseFloat(val.value);
    if (!isFinite(v)) { val.focus(); return; }
    const unit = meta(fk.value).unit;
    S.cfg.filters.push({ key: fk.value, op: op.value, value: unit === "pct" ? v / 100 : v });
    saveCfg(); loadBoard();
  } });
  fl.append(fk, op, val, addBtn);

  $("gammas").replaceChildren(...S.state.protocol.gammas.map(g => h("button", {
    class: "chip" + (+g === +S.cfg.gamma ? " on" : ""), text: "γ = " + g,
    onclick: () => { S.cfg.gamma = g; saveCfg(); loadBoard(); } })));
  const os = $("only-starred");
  os.classList.toggle("on", !!S.cfg.onlyStarred);
  os.onclick = () => { S.cfg.onlyStarred = !S.cfg.onlyStarred; saveCfg(); loadBoard(); };
}

function rowTip(r, keys) {
  const m = r.metrics;
  return [h("div", { class: "t-title", text: r.label }), compBar(r.weights, S.board.assets),
    h("div", { style: { height: "6px" } }),
    ...keys.filter((k, i, a) => a.indexOf(k) === i).map(k => C.tipRow(meta(k).label, fmtM(k, m[k]))),
    h("div", { class: "sub", style: { marginTop: "4px" },
      text: [r.frontier && "frontier", r.equivalent && "equivalent to the best", r.recommended && "recommended",
        r.current && "current"].filter(Boolean).join(" · ") })];
}

function renderFrontier() {
  const el = $("frontier"), B = S.board, X = S.cfg.x, Y = S.cfg.y;
  const rows = B.rows.filter(r => r.metrics[X] !== null && r.metrics[Y] !== null &&
    r.metrics[X] !== undefined && r.metrics[Y] !== undefined);
  const nObj = 2 + S.cfg.extra.filter(k => k !== X && k !== Y).length;
  $("frontier-sub").textContent = `${B.n_frontier} on the frontier · ${B.n_pass} of ${B.rows.length} pass the filters` +
    (nObj > 2 ? ` · frontier over ${nObj} objectives` : "");
  $("frontier-legend").replaceChildren(
    h("span", {}, [h("i", { class: "dot", style: { background: "var(--accent)" } }), "on the frontier"]),
    h("span", {}, [h("i", { class: "dot", style: { background: "var(--dot)" } }), "dominated"]),
    h("span", {}, [h("i", { class: "dot", style: { background: "var(--dot-dim)" } }), "filtered out"]),
    h("span", {}, [h("i", { class: "ring" }), "current"]),
    ...(nObj > 2 ? [h("span", { class: "sub", text: "with more than 2 objectives some frontier points look interior in this view" })] : []),
  );
  if (!rows.length) { el.replaceChildren(h("div", { class: "empty", text: "No verified portfolio has these metrics." })); return; }
  const f = C.frame(el, { height: 460, margin: { l: 58, b: 44, t: 18, r: 24 } });
  const ex = C.extent(rows.map(r => r.metrics[X])), ey = C.extent(rows.map(r => r.metrics[Y]));
  const x = C.linear(ex[0], ex[1], 0, f.w), y = C.linear(ey[0], ey[1], f.h, 0);
  C.axes(f, x, y, { xFmt: v => fmtM(X, v), yFmt: v => fmtM(Y, v),
    xTitle: `${meta(X).label}  ${better(X)}`, yTitle: `${meta(Y).label}  ${meta(Y).direction === "min" ? "↓ better" : "↑ better"}` });
  const pts = rows.map(r => ({ r, px: x(r.metrics[X]), py: y(r.metrics[Y]) }));

  const layer = s("g", {}, f.g);
  // frontier connector (only meaningful in 2D)
  const fr = pts.filter(p => p.r.frontier).sort((a, b) => a.px - b.px);
  if (nObj === 2 && fr.length > 1)
    s("path", { d: C.path(fr.map(p => [p.px, p.py])), fill: "none", stroke: "var(--accent)", "stroke-width": 1.5,
      "stroke-opacity": 0.45, "stroke-linejoin": "round" }, layer);
  const order = p => p.r.frontier ? 3 : p.r.passes ? 2 : 1;
  for (const p of [...pts].sort((a, b) => order(a) - order(b))) {
    const r = p.r;
    const fill = r.frontier ? "var(--accent)" : r.passes ? "var(--dot)" : "var(--dot-dim)";
    s("circle", { cx: p.px, cy: p.py, r: r.frontier ? 5 : r.passes ? 3.5 : 2.5, fill,
      stroke: "var(--surface)", "stroke-width": r.frontier ? 2 : 1 }, layer);
    if (r.starred) s("circle", { cx: p.px, cy: p.py, r: 8, fill: "none", stroke: "var(--accent)", "stroke-width": 1,
      "stroke-dasharray": "2 2" }, layer);
  }
  const ann = (p, text, ring) => {
    if (ring) s("circle", { cx: p.px, cy: p.py, r: 7.5, fill: "none", stroke: "var(--ink)", "stroke-width": 2 }, layer);
    const right = p.px < f.w - 110;
    s("text", { x: p.px + (right ? 12 : -12), y: p.py - 9, "text-anchor": right ? "start" : "end",
      class: "lbl-strong", text }, layer);
  };
  const cur = pts.find(p => p.r.current);
  const rec = pts.find(p => p.r.recommended);
  if (cur) ann(cur, "current", true);
  if (rec && rec !== cur) ann(rec, "recommended γ=" + S.board.equiv_gamma, false);
  const sel = pts.find(p => p.r.id === S.sel);
  if (sel) s("circle", { cx: sel.px, cy: sel.py, r: 10, fill: "none", stroke: "var(--accent)", "stroke-width": 2 }, layer);

  C.nearestLayer(f, pts, {
    onHover: (p, e) => C.tip(e, rowTip(p.r, [X, Y, B.equiv_metric, "ret_p50", "max_dd"])),
    onLeave: C.untip,
    onClick: p => selectPortfolio(p.r.id),
  });
}

function renderTable() {
  const B = S.board, t = $("lb");
  const keys = [B.rank_by, S.cfg.x, S.cfg.y, ...S.cfg.extra, B.equiv_metric, "ret_p50", "ret_p5", "max_dd",
    "p50_shrunk", "eff_n_types", "turnover"].filter((k, i, a) => k && a.indexOf(k) === i && S.cat[k]);
  $("lb-sub").textContent = `sorted by ${meta(B.rank_by).label} · click a header to re-sort · ` +
    `equivalents: mean score γ=${B.equiv_gamma} within ${fmt.pct(B.tolerance, 2)} of the best`;
  const head = h("tr", {}, [h("th", { text: "#" }), h("th", { class: "l", text: "" }), h("th", { class: "l", text: "" }),
    h("th", { class: "l", text: "Composition" }), h("th", { class: "l", text: "Portfolio" }),
    ...keys.map(k => h("th", { class: k === B.rank_by ? "on" : "", title: meta(k).help || "",
      text: meta(k).label + (k === B.rank_by ? (B.rank_dir === "max" ? " ↓" : " ↑") : ""),
      onclick: () => { S.cfg.rankBy = k; saveCfg(); loadBoard(); } })),
    h("th", { class: "l", text: "Sources" })]);
  const body = h("tbody");
  for (const r of B.rows.slice(0, 400)) {
    const tr = h("tr", { class: (r.id === S.sel ? "sel " : "") + (r.passes ? "" : "out"), onclick: () => selectPortfolio(r.id) }, [
      h("td", { text: r.rank || "" }),
      h("td", { class: "l" }, h("span", { class: "star" + (r.starred ? " on" : ""), text: "★", title: "starred",
        onclick: e => { e.stopPropagation(); doAction({ type: "star", id: r.id, value: !r.starred }); } })),
      h("td", { class: "l" }, [r.frontier && h("span", { class: "flag f", title: "on the frontier" }),
        r.equivalent && h("span", { class: "flag e", title: "equivalent to the best" }),
        r.recommended && h("span", { class: "flag r", title: "recommended" }),
        r.current && h("span", { class: "badge cur", text: "current", style: { padding: "0 6px" } })]),
      h("td", { class: "l" }, compBar(r.weights, B.assets)),
      h("td", { class: "l lab", title: r.label, text: r.label }),
      ...keys.map(k => h("td", { text: fmtM(k, r.metrics[k]) })),
      h("td", { class: "l sub", text: [...new Set(r.sources.map(x => x.kind))].join(", ") + (r.sources.length > 1 ? ` (${r.sources.length})` : "") }),
    ]);
    body.appendChild(tr);
  }
  t.replaceChildren(h("thead", {}, head), body);
}

async function selectPortfolio(id) {
  S.sel = id;
  renderFrontier();
  renderTable();
  await renderDetail();
}

async function renderDetail() {
  const el = $("detail");
  const r = S.board && S.board.rows.find(x => x.id === S.sel);
  if (!r) { el.replaceChildren(h("div", { class: "empty", text: "Click a point or a row for details." })); return; }
  let d = null;
  try { d = await api("/api/portfolio?id=" + encodeURIComponent(r.id)); } catch (e) { /* show what we have */ }
  if (S.sel !== r.id) return;
  const A = S.board.assets, m = r.metrics, g = gtag(S.board.equiv_gamma);
  const cur = S.board.rows.find(x => x.current);
  const present = new Set(Object.keys(r.weights).map(t => tickerClass(t, A)));
  const kvKeys = ["rs_mean_" + g, "rs_p10_" + g, "score_" + g, "ret_p50", "ret_p5", "max_dd", "p50_shrunk",
    "rs_p50_p10", "eff_n_types", "n_assets", "ter", "turnover"].filter(k => S.cat[k] && m[k] !== undefined);
  const kv = h("div", { class: "kv" }, [h("span", { class: "k sub", text: "" }), h("span", { class: "v sub", text: "this" }),
    h("span", { class: "d", text: cur && !r.current ? "vs current" : "" })]);
  for (const k of kvKeys) {
    const v = m[k];
    let dtxt = "", dcls = "d";
    if (cur && !r.current && cur.metrics[k] !== null && v !== null && k !== "turnover") {
      const diff = v - cur.metrics[k];
      const good = meta(k).direction === "min" ? diff < 0 : diff > 0;
      dtxt = meta(k).unit === "pct" ? fmt.pp(diff) : (diff >= 0 ? "+" : "−") + fmt.num(Math.abs(diff), 2);
      if (Math.abs(diff) > 1e-9) dcls += good ? " up" : " down";
    }
    kv.append(h("span", { class: "k", text: meta(k).label, title: meta(k).help || "" }),
      h("span", { class: "v", text: fmtM(k, v) }), h("span", { class: dcls, text: dtxt }));
  }
  const srcs = h("ul", { class: "sources" }, r.sources.map(x => h("li", {}, [
    h("span", { class: "kind", text: { research: "search", bands: "bands", library: "library", baseline: "baseline", manual: "manual" }[x.kind] || x.kind }),
    h("span", {}, [x.kind === "research" || x.kind === "bands"
      ? h("a", { href: "#", text: x.run, onclick: e => { e.preventDefault(); openRun(x.kind, x.run); } }) : x.run,
      x.detail && x.kind !== "library" ? " · " + x.detail : (x.kind === "library" ? " · " + x.detail : "")]),
    h("span", { class: "when", text: fmt.when(x.found) })])));
  const history = d && d.history && d.history.length > 1 ? h("div", { class: "section", style: { marginTop: "14px" } }, [
    h("div", { class: "eyebrow", text: "Measurements on other data or protocols" }),
    ...d.history.filter(x => !x.current).map(x => h("div", { class: "sub" },
      `${x.window ? x.window.join(" → ") : "?"}: mean score γ=${S.board.equiv_gamma} ${fmt.pct(x.metrics["rs_mean_" + g], 2)}, median ${fmt.pct(x.metrics.ret_p50, 2)}, drawdown ${fmt.pct(x.metrics.max_dd, 1)}`))]) : null;

  const nameInput = h("input", { type: "text", placeholder: "name in library", style: { flex: "1", minWidth: "120px" } });
  const note = h("textarea", { rows: 2, placeholder: "note…", style: { width: "100%", marginTop: "10px", resize: "vertical" } });
  note.value = r.note || "";
  note.addEventListener("change", () => doAction({ type: "note", id: r.id, value: note.value }, "Note saved"));

  el.replaceChildren(...[
    h("div", { class: "eyebrow", text: (r.rank ? `#${r.rank} · ` : "") + r.id }),
    h("div", { class: "name", text: r.label }),
    h("div", { class: "badges" }, [r.frontier && h("span", { class: "badge frontier", text: "frontier" }),
      r.recommended && h("span", { class: "badge rec", text: "recommended γ=" + S.board.equiv_gamma }),
      r.equivalent && h("span", { class: "badge eq", text: "equivalent to the best" }),
      r.current && h("span", { class: "badge cur", text: "current" }),
      !r.passes && h("span", { class: "badge", text: "filtered out" }),
      h("span", { class: "badge", text: "verified " + fmt.when(m.verified_at) })]),
    compBar(r.weights, A, true), classLegend(A, present),
    h("div", { style: { height: "8px" } }), allocList(r.weights, A),
    kv, history,
    h("div", { class: "section", style: { marginTop: "14px" } }, [h("div", { class: "eyebrow", text: "Where it came from" }), srcs]),
    note,
    h("div", { class: "actions" }, [
      h("button", { class: "btn ghost", text: r.starred ? "★ Starred" : "☆ Star",
        onclick: () => doAction({ type: "star", id: r.id, value: !r.starred }) }),
      nameInput,
      h("button", { class: "btn", text: "Save to library", onclick: () => {
        if (!nameInput.value.trim()) { nameInput.focus(); return; }
        doAction({ type: "save_library", id: r.id, name: nameInput.value.trim() }, `Saved to library as “${nameInput.value.trim()}”`);
      } })]),
  ].filter(Boolean));
}

async function doAction(body, okMsg) {
  try {
    await api("/api/action", body);
    if (okMsg) toast(okMsg);
    lastVersion = null;
    await poll();
  } catch (e) { toast("Error: " + e.message); }
}

/* ═══════════════════════ RUNS ═══════════════════════ */
const STATE_LABEL = { running: "running", finished: "finished", interrupted: "interrupted" };
function renderRunList() {
  const el = $("runlist");
  const runs = (S.state && S.state.runs) || [];
  if (!S.run && runs.length) S.run = { kind: runs[0].kind, name: runs[0].name };
  el.replaceChildren(h("div", { class: "eyebrow", text: "Recorded runs" }), ...runs.map(r => {
    const on = S.run && S.run.kind === r.kind && S.run.name === r.name;
    const what = r.kind === "research" ? `${fmt.int(r.iterations)} iterations` : `${r.proposals} proposals · ${r.bands || "?"} bands`;
    return h("div", { class: "run" + (on ? " on" : ""), onclick: () => openRun(r.kind, r.name) }, [
      h("div", { class: "rn" }, [r.name, h("span", { class: "pill " + r.state, text: STATE_LABEL[r.state] || r.state })]),
      h("div", { class: "rm", text: `${r.kind === "research" ? "Robust search" : "Return bands"} · ${what}` }),
      h("div", { class: "rm", text: `${r.window ? r.window.join(" → ") : ""} · ${fmt.ago(r.activity)}` }),
    ]);
  }));
}

function openRun(kind, name) {
  S.run = { kind, name };
  S.runData = null;
  setView("runs");
  renderRunList();
  loadRun(true);
}

async function loadRun(scrollTop) {
  if (!S.run) return;
  const { kind, name } = S.run;
  let d;
  try { d = await api(`/api/run?kind=${kind}&name=${encodeURIComponent(name)}`); }
  catch (e) { $("run").replaceChildren(h("div", { class: "empty", text: "Error: " + e.message })); return; }
  if (!S.run || S.run.name !== name) return;
  S.runData = d;
  if (S.runGamma === null || !(d.gammas || []).includes(S.runGamma)) S.runGamma = d.gammas ? d.gammas[Math.floor(d.gammas.length / 2)] : null;
  const y = window.scrollY;
  if (kind === "research") renderResearchRun(d); else renderBandRun(d);
  if (scrollTop) window.scrollTo(0, 0); else window.scrollTo(0, y);
}

function card(title, explain, body, sub) {
  return h("div", { class: "card" }, [h("div", { class: "card-head" }, [h("h3", { text: title }), sub ? h("span", { class: "sub", text: sub }) : null]),
    explain ? h("p", { class: "explain", text: explain }) : null, ...[].concat(body)]);
}
function chartDiv(draw) {
  const el = h("div", { class: "chart" });
  requestAnimationFrame(() => draw(el));
  el._draw = draw;
  return el;
}

function runHeader(d, kindLabel) {
  const st = d.status || {};
  const stopBtn = d.state === "running" ? h("button", { class: "btn danger", text: "Stop (Ctrl-C)", onclick: () => {
    if (confirm(`Stop ${d.name}? It will write its final report before exiting.`))
      doAction({ type: "stop_run", kind: d.kind, name: d.name }, "Stop request sent");
  } }) : null;
  return h("div", {}, [
    h("div", { class: "eyebrow", text: kindLabel }),
    h("div", { style: { display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap" } },
      [h("h1", { text: d.name }), h("span", { class: "pill " + d.state, text: STATE_LABEL[d.state] || d.state }), stopBtn]),
    h("p", { class: "lede", text: [st.status && `Status: ${st.status}.`, st.started && `Started ${fmt.when(st.started)}`,
      st.ended && `finished ${fmt.when(st.ended)}`, d.state === "running" && st.deadline && `deadline ${fmt.when(st.deadline)}`]
      .filter(Boolean).join(" · ") || "Run recorded before the status heartbeat existed: the data comes from its files." }),
  ]);
}

function tiles(items) {
  return h("div", { class: "tiles" }, items.map(([l, v, n, cls]) => h("div", { class: "tile " + (cls || "") },
    [h("div", { class: "label", text: l }), h("div", { class: "value", text: v }), n ? h("div", { class: "note", text: n }) : null])));
}

function pipeline(stages) {
  return h("div", { class: "card" }, [h("div", { class: "eyebrow", text: "What the algorithm does, step by step" }),
    h("div", { class: "pipeline" }, stages.map((st, i) => h("div", { class: "stage" }, [
      h("div", { class: "n", text: String(i + 1) }), h("div", { class: "st", text: st[0] }),
      h("div", { class: "sd" }, st[1]), h("div", { class: "arrow" })])))]);
}
/* "a **b** c" -> nodes with <b> for the bold parts */
function rich(str) { return str.split(/\*\*(.+?)\*\*/g).map((p, i) => i % 2 ? h("b", { text: p }) : p); }

function renderResearchRun(d) {
  const c = d.config, a = d.args || {}, it = d.iterations, st = d.status || {};
  const n = d.n || 0, G = d.gammas;
  const se = it ? it.se[it.se.length - 1] : null;
  const tol = a.converge_tol || st.converge_tol || 0.005;
  const minIt = a.min_iters || st.min_iters || 60;
  const evals = n * c.search.population * c.search.generations;
  const med = it ? [...it.elapsed].sort((x, y) => x - y)[Math.floor(it.elapsed.length / 2)] : null;
  const capsTxt = (() => {
    const caps = {};
    c.tickers.forEach((t, i) => { const k = fmt.pct(c.hi[i], 0); (caps[k] = caps[k] || []).push(t); });
    const ent = Object.entries(caps).sort((x, y) => y[1].length - x[1].length);
    return ent.map(([k, ts], i) => i === 0 ? `all ≤ **${k}**` : `${ts.join(", ")} ≤ **${k}**`).join(" · ");
  })();
  const views = Object.entries(c.views || {}).map(([k, v]) => `${k} Sharpe ${v}`).join(", ");

  const parts = [
    runHeader(d, "Robust search · resampled efficiency"),
    tiles([
      ["Iterations", fmt.int(n), `at least ${minIt} before it may stop`],
      ["Convergence", se !== null ? "±" + fmt.num(se * 100, 2) + " pp" : "–", `threshold ±${fmt.num(tol * 100, 2)} pp on the bagged weights`, se !== null && se < tol ? "accent" : ""],
      ["Portfolios evaluated", fmt.int(evals), `${fmt.int(c.search.population)} × ${c.search.generations} generations per iteration`],
      ["Time per iteration", med ? fmt.dur(med) : "–", `${a.workers_resolved || st.workers || "?"} parallel processes`],
      ["Duration", d.first && d.last ? fmt.dur(d.last - d.first) : "–", d.first ? "from first to last result" : ""],
    ]),
    d.data_changed ? h("div", { class: "warnbox", text: "The data has changed since this run (for example the EUR correction or extended series). The data charts below use the current data over its window; the portfolios it found are re-measured on the current data on the Results page." }) : null,
    h("div", { class: "section" }, pipeline([
      ["Data", rich(`**${c.tickers.length} assets**, monthly EUR returns net of TER, window **${c.window[0]} → ${c.window[1]}**`)],
      ["Constraints", rich(capsTxt + (c.spec.dd_limit ? ` · drawdown ≤ **${fmt.pct(c.spec.dd_limit, 0)}**` : ""))],
      ["Worlds", rich(`**${c.worlds.join(" · ")}**` + (views ? ` · views: ${views}` : "") + ` · neutral Sharpe ${c.sharpe}, rf ${fmt.pct(c.rf, 1)}`)],
      ["Objective", rich(`CRRA certainty equivalent, γ ∈ **{${G.join(", ")}}**, in the **${c.spec.aggregate === "min" ? "worst" : "average"}** world · ${c.spec.horizon_years} years, ${c.spec.block}-month blocks`)],
      ["Each iteration", rich(`resampled history (**${c.history_block}**-month blocks) → evolutionary **${fmt.int(c.search.population)} × ${c.search.generations}** at ${fmt.int(c.spec.n_sim)} sims → **${c.search.n_finalists}** finalists per γ re-measured at **${fmt.int(c.search.n_sim_final)}** sims with a fresh seed`)],
      ["Aggregation", rich(`average of the optima (**bagging**) · stop when every weight is known within **±${fmt.num(tol * 100, 1)} pp** or time runs out`)],
    ])),
  ];

  if (d.coverage) parts.push(h("div", { class: "section" }, card("Time window",
    "Each bar is the available history of one asset. The search can only use the months all of them share: the asset that starts last sets the start, the one that ends first sets the end. Below, the macro regime of every 12-month block the simulation can draw.",
    chartDiv(el => drawCoverage(el, d.coverage, d.worlds)))));

  if (it) {
    const gchips = h("div", { class: "chips" }, G.map(g => h("button", { class: "chip" + (+g === +S.runGamma ? " on" : ""), text: "γ = " + g,
      onclick: () => { S.runGamma = g; renderResearchRun(d); } })));
    parts.push(h("div", { class: "section" }, card("Universe and bounds",
      "For each asset: the allowed weight range (the bar) and the cap. The grey dots are the optimum of each single iteration: how spread out they are says how little the data knows about that asset. The orange dot is the mean (the bagged portfolio), the ring the optimum on the real history alone.",
      [gchips, chartDiv(el => drawUniverse(el, d))])));
  }
  if (d.worlds) parts.push(h("div", { class: "section grid2" }, [
    card("What each world expects",
      "Expected annual return per asset. 'hist' is the historical mean; 'shrunk' gives every asset the same Sharpe, so only risk matters; 'views' applies your own views (e.g. gold).",
      chartDiv(el => drawMeans(el, d.worlds, d.assets))),
    card("How much each regime weighs",
      `Share of 12-month blocks in each regime: in the history, and in the 'regime' world that rebalances them at ${fmt.pct(d.worlds.regime ? d.worlds.regime.mix : 0.5, 0)}.`,
      chartDiv(el => drawRegimes(el, d.worlds))),
  ]));
  if (it) {
    parts.push(h("div", { class: "section" }, card("Convergence",
      "The maximum standard error of the bagged weights after each iteration: exactly the quantity the bot uses to decide when to stop. It falls roughly as 1/√n.",
      chartDiv(el => drawConvergence(el, it.se, tol, minIt)), `${fmt.int(n)} iterations`)));
    parts.push(h("div", { class: "section" }, card("Score of each iteration",
      "Each point is the best robust score found on one alternative history. The spread is parameter uncertainty; the line is the running mean. The circled point is the real history.",
      [legendGammas(G), chartDiv(el => drawScores(el, it, G))])));
    parts.push(h("div", { class: "section" }, card("How the bagged portfolio forms",
      `The γ=${S.runGamma} portfolio as the mean of the first n optima: it moves with every iteration at first, then settles. Colours by asset class.`,
      [classLegend(d.assets), chartDiv(el => drawBagged(el, d))])));
    parts.push(h("div", { class: "section" }, card("Inside one iteration: the evolutionary algorithm",
      d.traces && d.traces.length
        ? `Best score per generation over the last ${d.traces.length} iterations (the most recent in orange). The point on the right is the same winner re-measured with more simulations and a fresh seed: the gap is how much the search had fitted its own random draws.`
        : "This run predates per-generation logging: newer runs show here how the evolutionary algorithm converges within each iteration.",
      d.traces && d.traces.length ? chartDiv(el => drawTraces(el, d.traces, G)) : null)));
  }
  if (d.ledger && d.ledger.length) parts.push(h("div", { class: "section" }, card("Portfolios recorded from this run",
    "They are in the results ledger and measured under the common protocol: click to see them on the frontier.",
    ledgerList(d.ledger, d.assets))));
  parts.push(h("div", { class: "section" }, card("Log", null, h("pre", { class: "log", text: (d.log || []).join("\n") || "no log" }))));
  $("run").replaceChildren(...parts.filter(Boolean));
}

function legendGammas(G) {
  return h("div", { class: "legend" }, G.map((g, i) => h("span", {}, [h("i", { class: "dot", style: { background: gColor(i, G.length) } }), "γ = " + g])));
}
function gColor(i, n) { return n === 1 ? "var(--g2)" : `var(--g${1 + Math.round(i * 2 / (n - 1))})`; }

function ledgerList(items, assets) {
  return h("div", { class: "tablewrap" }, h("table", { class: "lb" }, [
    h("thead", {}, h("tr", {}, [h("th", { class: "l", text: "Composition" }), h("th", { class: "l", text: "What" }),
      h("th", { text: "Mean score γ=" + midGamma() }), h("th", { text: "Median" }), h("th", { text: "Drawdown" })])),
    h("tbody", {}, items.map(x => h("tr", { onclick: () => { setView("results"); selectPortfolio(x.id); } }, [
      h("td", { class: "l" }, compBar(x.weights, assets)), h("td", { class: "l", text: x.detail }),
      h("td", { text: x.metrics ? fmt.pct(x.metrics["rs_mean_" + gtag(midGamma())], 2) : "pending" }),
      h("td", { text: x.metrics ? fmt.pct(x.metrics.ret_p50, 2) : "" }),
      h("td", { text: x.metrics ? fmt.pct(x.metrics.max_dd, 1) : "" })]))),
  ]));
}

/* ── run charts ── */
const ym = s_ => { const [y, m] = s_.split("-").map(Number); return y + (m - 1) / 12; };
const REGIME_SHORT = ["stocks ↑ bonds ↑", "stocks ↑ bonds ↓", "stocks ↓ bonds ↑", "stocks ↓ bonds ↓"];

function drawCoverage(el, cov, worlds) {
  const assets = [...cov.assets].sort((a, b) => ym(a.first) - ym(b.first));
  const rowH = 20, hasReg = worlds && worlds.regime;
  const H = assets.length * rowH + 40 + (hasReg ? 46 : 0);
  const f = C.frame(el, { height: H, margin: { l: 64, r: 104, t: 22, b: 26 } });
  const x0 = Math.floor(Math.min(...assets.map(a => ym(a.first)))), x1 = Math.ceil(Math.max(...assets.map(a => ym(a.last))) + 0.1);
  const x = C.linear(x0, x1, 0, f.w);
  const top = 0, gH = assets.length * rowH;
  const ws = ym(cov.start), we = ym(cov.end) + 1 / 12;
  s("rect", { x: x(ws), y: top - 14, width: x(we) - x(ws), height: gH + 18, fill: "var(--accent-wash)", rx: 4 }, f.g);
  s("text", { x: (x(ws) + x(we)) / 2, y: top - 4, "text-anchor": "middle", class: "lbl-strong",
    text: `common window ${cov.start} → ${cov.end}` }, f.g);
  for (const t of x.ticks(10)) {
    s("line", { x1: x(t), x2: x(t), y1: gH, y2: gH + 4, class: "base" }, f.g);
    s("text", { x: x(t), y: gH + 15, "text-anchor": "middle", text: String(t) }, f.g);
  }
  assets.forEach((a, i) => {
    const y = top + i * rowH + rowH / 2;
    const lim = cov.limits_start.includes(a.ticker) || cov.limits_end.includes(a.ticker);
    s("text", { x: -8, y: y + 4, "text-anchor": "end", class: lim ? "lbl-strong" : "lbl", text: a.ticker }, f.g);
    const bar = s("rect", { x: x(ym(a.first)), y: y - 4, width: Math.max(2, x(ym(a.last) + 1 / 12) - x(ym(a.first))), height: 8, rx: 4,
      fill: lim ? "var(--accent)" : "var(--dot)" }, f.g);
    bar.addEventListener("pointermove", e => C.tip(e, [h("div", { class: "t-title", text: a.ticker }),
      C.tipRow("from", a.first), C.tipRow("to", a.last), C.tipRow("months", fmt.int(a.months)),
      lim ? h("div", { class: "sub", text: cov.limits_start.includes(a.ticker) ? "sets the window start" : "sets the window end" }) : null]));
    bar.addEventListener("pointerleave", C.untip);
    if (cov.limits_start.includes(a.ticker))
      s("text", { x: x(ym(a.first)) - 6, y: y + 4, "text-anchor": "end", class: "lbl", text: "sets the start →" }, f.g);
    if (cov.limits_end.includes(a.ticker))
      s("text", { x: x(ym(a.last) + 1 / 12) + 6, y: y + 4, class: "lbl", text: "← sets the end" }, f.g);
  });
  if (hasReg) {
    const R = worlds.regime, y0 = gH + 26;
    s("text", { x: -8, y: y0 + 11, "text-anchor": "end", class: "lbl", text: "regime" }, f.g);
    const step = 1 / 12;
    R.labels.forEach((lab, i) => {
      const t0 = ws + i * step;
      s("rect", { x: x(t0), y: y0, width: Math.max(0.6, x(t0 + step) - x(t0) + 0.3), height: 14, fill: `var(--r${lab})` }, f.g);
    });
    const hit = s("rect", { x: x(ws), y: y0, width: x(ws + R.labels.length / 12) - x(ws), height: 14, fill: "transparent" }, f.g);
    hit.addEventListener("pointermove", e => {
      const b = hit.getBoundingClientRect();
      const i = Math.min(R.labels.length - 1, Math.max(0, Math.floor((e.clientX - b.left) / b.width * R.labels.length)));
      const t0 = ws + i / 12, yy = Math.floor(t0), mm = Math.round((t0 - yy) * 12) + 1;
      C.tip(e, [h("div", { class: "t-title", text: `block from ${yy}-${String(mm).padStart(2, "0")}` }),
        h("div", {}, [h("i", { class: "t-key", style: { background: `var(--r${R.labels[i]})`, height: "8px", width: "8px" } }), R.names[R.labels[i]]])]);
    });
    hit.addEventListener("pointerleave", C.untip);
    const lg = h("div", { class: "legend" }, R.names.map((nm, k) => h("span", {}, [h("i", { style: { background: `var(--r${k})` } }),
      `${REGIME_SHORT[k]} · ${R.counts[k]} blocks`])));
    el.appendChild(lg);
  }
}

function drawUniverse(el, d) {
  const T = d.tickers, gi = d.gammas.indexOf(S.runGamma), W = d.iterations.weights, A = d.assets;
  const hi = d.config.hi, lo = d.config.lo;
  const bag = d.final.bagged[gi], point = d.final.point ? d.final.point[gi] : null;
  const order = T.map((t, i) => i).sort((a, b) => bag[b] - bag[a]);
  const rowH = 26;
  const f = C.frame(el, { height: T.length * rowH + 36, margin: { l: 64, r: 70, t: 6, b: 30 } });
  const xmax = Math.max(...hi, ...bag) * 1.04;
  const x = C.linear(0, xmax, 0, f.w);
  C.axes(f, x, C.linear(0, 1, f.h, 0), { yTicks: [], xFmt: v => fmt.pct(v, 0), xGrid: true, xTitle: "portfolio weight" });
  let seed = 7;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  order.forEach((ai, r) => {
    const y = r * rowH + rowH / 2;
    s("circle", { cx: -56, cy: y, r: 4, fill: CLASS_VAR(tickerClass(T[ai], A)) }, f.g);
    s("text", { x: -46, y: y + 4, class: "lbl", text: T[ai] }, f.g);
    s("rect", { x: x(lo[ai]), y: y - 5, width: Math.max(1, x(hi[ai]) - x(lo[ai])), height: 10, rx: 5, fill: "var(--grid)" }, f.g);
    s("line", { x1: x(hi[ai]), x2: x(hi[ai]), y1: y - 8, y2: y + 8, stroke: "var(--ink-2)", "stroke-width": 1.5 }, f.g);
    const dots = s("g", { opacity: 0.32 }, f.g);
    for (let k = 0; k < W.length; k++) {
      const v = W[k][gi][ai];
      if (v < 0.003) continue;
      s("circle", { cx: x(v), cy: y + (rnd() - 0.5) * 9, r: 1.5, fill: "var(--ink-2)" }, dots);
    }
    if (point) s("circle", { cx: x(point[ai]), cy: y, r: 5, fill: "none", stroke: "var(--ink)", "stroke-width": 1.5 }, f.g);
    s("circle", { cx: x(bag[ai]), cy: y, r: 5, fill: "var(--accent)", stroke: "var(--surface)", "stroke-width": 2 }, f.g);
    s("text", { x: f.w + 10, y: y + 4, class: "lbl-strong", text: fmt.pct(bag[ai], 1) }, f.g);
    const atCap = W.filter(w => w[gi][ai] >= hi[ai] - 0.005).length / W.length;
    const hit = s("rect", { x: -64, y: y - rowH / 2, width: f.w + 134, height: rowH, fill: "transparent" }, f.g);
    hit.addEventListener("pointermove", e => C.tip(e, [h("div", { class: "t-title", text: T[ai] }),
      C.tipRow("bagged", fmt.pct(bag[ai], 1)), C.tipRow("± spread", fmt.pct(d.final.sd[gi][ai], 1)),
      point ? C.tipRow("real-history optimum", fmt.pct(point[ai], 1)) : null,
      C.tipRow("allowed", `${fmt.pct(lo[ai], 0)} – ${fmt.pct(hi[ai], 0)}`),
      C.tipRow("iterations at cap", fmt.pct(atCap, 0)),
      C.tipRow("iterations at zero", fmt.pct(W.filter(w => w[gi][ai] < 0.005).length / W.length, 0))]));
    hit.addEventListener("pointerleave", C.untip);
  });
}

function drawMeans(el, wd, A) {
  const T = wd.tickers, rowH = 22;
  const series = [["hist", wd.hist_mean, "var(--ink)"], ["shrunk", wd.shrunk_mean, "var(--dot)"], ["views", wd.views_mean, "var(--accent)"]]
    .filter(x => x[1]);
  const order = T.map((t, i) => i).sort((a, b) => wd.hist_mean[b] - wd.hist_mean[a]);
  el.appendChild(h("div", { class: "legend" }, series.map(([n, , c]) => h("span", {}, [h("i", { class: "dot", style: { background: c } }), n]))));
  const box = h("div");
  el.appendChild(box);
  const f = C.frame(box, { height: T.length * rowH + 34, margin: { l: 56, r: 16, t: 4, b: 30 } });
  const all = series.flatMap(x => x[1]);
  const ex = C.extent([0, ...all], 0.04);
  const x = C.linear(ex[0], ex[1], 0, f.w);
  C.axes(f, x, C.linear(0, 1, f.h, 0), { yTicks: [], xFmt: v => fmt.pct(v, 0), xGrid: true, xTitle: "expected annual return" });
  s("line", { x1: x(0), x2: x(0), y1: 0, y2: f.h, class: "base" }, f.g);
  order.forEach((ai, r) => {
    const y = r * rowH + rowH / 2;
    s("text", { x: -8, y: y + 4, "text-anchor": "end", class: "lbl", text: T[ai] }, f.g);
    const vals = series.map(x_ => x_[1][ai]);
    s("line", { x1: x(Math.min(...vals)), x2: x(Math.max(...vals)), y1: y, y2: y, stroke: "var(--baseline)", "stroke-width": 2 }, f.g);
    for (const [n, v, c] of series) s("circle", { cx: x(v[ai]), cy: y, r: n === "hist" ? 4.5 : 4, fill: c, stroke: "var(--surface)", "stroke-width": 2 }, f.g);
    const hit = s("rect", { x: -56, y: y - rowH / 2, width: f.w + 72, height: rowH, fill: "transparent" }, f.g);
    hit.addEventListener("pointermove", e => C.tip(e, [h("div", { class: "t-title", text: T[ai] }),
      ...series.map(([n, v, c]) => C.tipRow(n, fmt.pct(v[ai], 1), c)), C.tipRow("volatility", fmt.pct(wd.vol[ai], 1))]));
    hit.addEventListener("pointerleave", C.untip);
  });
}

function drawRegimes(el, wd) {
  const R = wd.regime;
  if (!R) { el.appendChild(h("div", { class: "empty", text: "'regime' world not used." })); return; }
  const rowH = 46;
  const f = C.frame(el, { height: 4 * rowH + 30, margin: { l: 128, r: 54, t: 6, b: 26 } });
  const xmax = Math.max(...R.mass_hist, ...R.mass_world) * 1.1;
  const x = C.linear(0, xmax, 0, f.w);
  C.axes(f, x, C.linear(0, 1, f.h, 0), { yTicks: [], xFmt: v => fmt.pct(v, 0), xGrid: true });
  for (let k = 0; k < 4; k++) {
    const y = k * rowH + 8;
    s("text", { x: -10, y: y + 9, "text-anchor": "end", class: "lbl-strong", text: REGIME_SHORT[k] }, f.g);
    s("text", { x: -10, y: y + 23, "text-anchor": "end", class: "lbl", text: `${R.counts[k]} blocks` }, f.g);
    const bars = [["history", R.mass_hist[k], 0.38], ["regime world", R.mass_world[k], 1]];
    bars.forEach(([lab, v, op], j) => {
      const yy = y + j * 15;
      s("rect", { x: 0, y: yy, width: Math.max(1, x(v)), height: 12, rx: 3, fill: `var(--r${k})`, "fill-opacity": op }, f.g);
      s("text", { x: x(v) + 6, y: yy + 10, class: "lbl", text: `${fmt.pct(v, 0)} ${j === 0 ? "history" : "world"}` }, f.g);
    });
  }
}

function drawConvergence(el, se, tol, minIt) {
  const pts = se.map((v, i) => [i + 1, v]).filter(p => p[1] !== null && p[1] > 0);
  if (!pts.length) return;
  const f = C.frame(el, { height: 260, margin: { l: 60, r: 70, t: 14, b: 36 } });
  const x = C.linear(1, se.length, 0, f.w);
  const ys = pts.map(p => p[1]);
  const y = C.log(Math.min(...ys, tol) * 0.8, Math.max(...ys) * 1.2, f.h, 0);
  C.axes(f, x, y, { yFmt: v => "±" + fmt.num(v * 100, v * 100 < 1 ? 1 : 0) + " pp", xTitle: "iterations", nX: 8 });
  s("line", { x1: 0, x2: f.w, y1: y(tol), y2: y(tol), stroke: "var(--accent)", "stroke-width": 1.5 }, f.g);
  s("text", { x: f.w + 6, y: y(tol) + 4, class: "lbl-strong", text: "threshold" }, f.g);
  if (minIt <= se.length) {
    s("line", { x1: x(minIt), x2: x(minIt), y1: 0, y2: f.h, stroke: "var(--baseline)", "stroke-width": 1 }, f.g);
    s("text", { x: x(minIt) + 5, y: 10, class: "lbl", text: `minimum ${minIt}` }, f.g);
  }
  s("path", { d: C.path(pts.map(p => [x(p[0]), y(p[1])])), fill: "none", stroke: "var(--ink)", "stroke-width": 2, "stroke-linejoin": "round" }, f.g);
  const last = pts[pts.length - 1];
  s("circle", { cx: x(last[0]), cy: y(last[1]), r: 4, fill: "var(--ink)", stroke: "var(--surface)", "stroke-width": 2 }, f.g);
  s("text", { x: x(last[0]) + 8, y: y(last[1]) - 8, class: "lbl-strong", text: "±" + fmt.num(last[1] * 100, 2) + " pp" }, f.g);
  const dot = s("circle", { r: 4, fill: "var(--accent)", visibility: "hidden" }, f.g);
  C.crosshair(f, pts.map(p => p[0]), x, {
    onMove: (i, e) => {
      dot.setAttribute("cx", x(pts[i][0])); dot.setAttribute("cy", y(pts[i][1])); dot.setAttribute("visibility", "visible");
      C.tip(e, [h("div", { class: "t-title", text: `after ${pts[i][0]} iterations` }), C.tipRow("max standard error", "±" + fmt.num(pts[i][1] * 100, 2) + " pp")]);
    },
    onLeave: () => { dot.setAttribute("visibility", "hidden"); C.untip(); },
  });
}

function drawScores(el, it, G) {
  const n = it.score.length;
  const f = C.frame(el, { height: 300, margin: { l: 60, r: 70, t: 12, b: 36 } });
  const all = it.score.flat();
  const ey = C.extent(all, 0.05);
  const x = C.linear(1, Math.max(2, n), 0, f.w), y = C.linear(ey[0], ey[1], f.h, 0);
  C.axes(f, x, y, { yFmt: v => fmt.pct(v, 1), xTitle: "iteration (completion order)", yTitle: "robust score (CE in the worst world)", nX: 8 });
  const pts = [];
  G.forEach((g, gi) => {
    const col = gColor(gi, G.length);
    const grp = s("g", {}, f.g);
    let acc = 0;
    const mean = [];
    it.score.forEach((sc, k) => {
      acc += sc[gi]; mean.push([x(k + 1), y(acc / (k + 1))]);
      const p = { px: x(k + 1), py: y(sc[gi]), k, gi };
      pts.push(p);
      s("circle", { cx: p.px, cy: p.py, r: 2.2, fill: col, "fill-opacity": 0.55 }, grp);
    });
    s("path", { d: C.path(mean), fill: "none", stroke: col, "stroke-width": 2 }, f.g);
    const last = mean[mean.length - 1];
    s("text", { x: f.w + 6, y: last[1] + 4, class: "lbl-strong", text: `γ=${g} ${fmt.pct(acc / n, 2)}` }, f.g);
    const b0 = it.b.indexOf(0);
    if (b0 >= 0) s("circle", { cx: x(b0 + 1), cy: y(it.score[b0][gi]), r: 6, fill: "none", stroke: "var(--ink)", "stroke-width": 1.5 }, f.g);
  });
  C.nearestLayer(f, pts, {
    onHover: (p, e) => C.tip(e, [h("div", { class: "t-title", text: `iteration b=${it.b[p.k]}${it.b[p.k] === 0 ? " (real history)" : ""} · γ=${G[p.gi]}` }),
      C.tipRow("robust score", fmt.pct(it.score[p.k][p.gi], 2)),
      ...Object.entries(it.ce).map(([w, v]) => C.tipRow("CE " + w, fmt.pct(v[p.k][p.gi], 2))),
      C.tipRow("time", fmt.dur(it.elapsed[p.k]))]),
    onLeave: C.untip, maxDist: 20,
  });
}

function drawBagged(el, d) {
  const T = d.tickers, gi = d.gammas.indexOf(S.runGamma), A = d.assets;
  const cps = d.bagged.checkpoints, Wb = d.bagged.weights.map(w => w[gi]);
  const fin = Wb[Wb.length - 1];
  const ord = classOrder(A);
  const order = T.map((t, i) => i).sort((a, b) => (ord.indexOf(tickerClass(T[a], A)) - ord.indexOf(tickerClass(T[b], A))) || fin[b] - fin[a]);
  const f = C.frame(el, { height: 320, margin: { l: 48, r: 92, t: 10, b: 36 } });
  const x = cps.length > 1 ? C.log(cps[0], cps[cps.length - 1], 0, f.w) : C.linear(0, 1, 0, f.w);
  const y = C.linear(0, 1, f.h, 0);
  C.axes(f, x, y, { yFmt: v => fmt.pct(v, 0), xFmt: v => fmt.int(v), xTitle: "iterations in the mean (log scale)", nY: 5 });
  const base = cps.map(() => 0);
  for (const ai of order) {
    const top = cps.map((c, k) => base[k] + Wb[k][ai]);
    const pts = [...cps.map((c, k) => [x(c), y(top[k])]), ...cps.map((c, k) => [x(c), y(base[k])]).reverse()];
    s("path", { d: C.path(pts) + "Z", fill: CLASS_VAR(tickerClass(T[ai], A)), "fill-opacity": 0.85,
      stroke: "var(--surface)", "stroke-width": 1 }, f.g);
    const mid = (base[base.length - 1] + top[top.length - 1]) / 2;
    if (fin[ai] >= 0.04) s("text", { x: f.w + 6, y: y(mid) + 4, class: "lbl", text: `${T[ai]} ${fmt.pct(fin[ai], 0)}` }, f.g);
    cps.forEach((c, k) => { base[k] = top[k]; });
  }
  C.crosshair(f, cps, x, {
    onMove: (k, e) => C.tip(e, [h("div", { class: "t-title", text: `mean of the first ${cps[k]} optima` }),
      ...order.filter(ai => Wb[k][ai] >= 0.01).sort((a, b) => Wb[k][b] - Wb[k][a])
        .map(ai => C.tipRow(T[ai], fmt.pct(Wb[k][ai], 1), CLASS_VAR(tickerClass(T[ai], A))))]),
    onLeave: C.untip,
  });
}

function drawTraces(el, traces, G) {
  const wrap = h("div", { class: "grid2", style: { gridTemplateColumns: `repeat(${Math.min(3, G.length)}, minmax(0,1fr))` } });
  el.appendChild(wrap);
  G.forEach((g, gi) => {
    const cell = h("div", {}, [h("div", { class: "sub", text: "γ = " + g })]);
    const box = h("div", { class: "chart" });
    cell.appendChild(box);
    wrap.appendChild(cell);
    requestAnimationFrame(() => {
      const nGen = Math.max(...traces.map(t => t.trace.length));
      const vals = traces.flatMap(t => [...t.trace.map(r => r.best[gi]), t.final[gi]]);
      const f = C.frame(box, { height: 220, margin: { l: 50, r: 12, t: 10, b: 36 } });
      const ey = C.extent(vals, 0.08);
      const x = C.linear(0, nGen, 0, f.w), y = C.linear(ey[0], ey[1], f.h, 0);
      const xt = [...Array(nGen).keys()].filter(k => k % Math.ceil(nGen / 6) === 0);
      C.axes(f, x, y, { yFmt: v => fmt.pct(v, 1), xTicks: [...xt, nGen], xFmt: v => v === nGen ? "final" : String(v + 1), xTitle: "generation" });
      traces.forEach((t, k) => {
        const latest = k === traces.length - 1;
        const col = latest ? "var(--accent)" : "var(--dot)";
        const pts = t.trace.map(r => [x(r.gen), y(r.best[gi])]);
        s("path", { d: C.path(pts), fill: "none", stroke: col, "stroke-width": latest ? 2 : 1, "stroke-opacity": latest ? 1 : 0.7 }, f.g);
        const lastP = pts[pts.length - 1];
        s("line", { x1: lastP[0], y1: lastP[1], x2: x(nGen), y2: y(t.final[gi]), stroke: col, "stroke-width": 1, "stroke-dasharray": "3 3" }, f.g);
        s("circle", { cx: x(nGen), cy: y(t.final[gi]), r: latest ? 4.5 : 3, fill: col, stroke: "var(--surface)", "stroke-width": 1.5 }, f.g);
      });
      const pts = traces.flatMap((t, k) => t.trace.map(r => ({ px: x(r.gen), py: y(r.best[gi]), t, r, k }))
        .concat([{ px: x(nGen), py: y(t.final[gi]), t, final: true, k }]));
      C.nearestLayer(f, pts, {
        onHover: (p, e) => C.tip(e, [h("div", { class: "t-title", text: `iteration b=${p.t.b}` }),
          p.final ? C.tipRow("re-measured (fresh seed)", fmt.pct(p.t.final[gi], 2))
            : C.tipRow(`best score after gen. ${p.r.gen + 1}`, fmt.pct(p.r.best[gi], 2)),
          p.final ? C.tipRow("last generation", fmt.pct(p.t.trace[p.t.trace.length - 1].best[gi], 2)) : C.tipRow("new candidates", fmt.int(p.r.n))]),
        onLeave: C.untip, maxDist: 18,
      });
    });
  });
}

/* ── band runs ── */
function renderBandRun(d) {
  const c = d.config || {}, P = d.proposals || [];
  const bands = (c.bands || []).map(b => [b[0], b[1]]);
  const parts = [
    runHeader(d, "Return bands · minimum risk"),
    tiles([
      ["Proposals", fmt.int(P.length), `up to ${c.per_band || "?"} per band`],
      ["Bands", fmt.int(bands.length), bands.length ? `${fmt.pct(bands[0][0], 1)} → ${fmt.pct(bands[bands.length - 1][1], 1)}` : ""],
      ["Risk minimised", c.risk === "p5" ? "worst 5%" : "drawdown p98", "on the real history"],
      ["Minimum distance", c.min_turnover ? fmt.pct(c.min_turnover, 0) : "–", "between proposals in the same band"],
      ["Simulations", c.n_sim_final ? fmt.int(c.n_sim_final) : "–", "per portfolio, final measurement"],
    ]),
    h("div", { class: "section" }, pipeline([
      ["Data", rich(`**${(c.tickers || []).length} assets** · window **${(c.window || ["?", "?"]).join(" → ")}**`)],
      ["Constraints", rich((c.tickers || []).map((t, i) => c.hi[i] < 0.3 ? `${t} ≤ **${fmt.pct(c.hi[i], 0)}**` : null).filter(Boolean).join(" · ") || "caps from search.csv")],
      ["Bands", rich(`**median** ${c.horizon || 10}-year return split into **${bands.length}** bands`)],
      ["Search per band", rich(`evolutionary search that **minimises risk** while staying in the band; each proposal is at least **${fmt.pct(c.min_turnover || 0.3, 0)}** away from the previous ones`)],
      ["Level correction", rich("bands are shifted by the offset between the search draw and the final measurement (**common random numbers**)")],
      ["Final measurement", rich(`fresh seed, **month-by-month** drawdown, neutral-means world and **${c.resampled || 100}** resampled histories`)],
    ])),
  ];
  if (d.coverage) parts.push(h("div", { class: "section" }, card("Time window", null, chartDiv(el => drawCoverage(el, d.coverage, null)))));
  if (P.length) {
    parts.push(h("div", { class: "section" }, card("Proposals: return versus risk",
      "Each point is a proposal. The stripes are the median-return bands; in orange the least risky proposal of each band, labelled with its band.",
      [classLegend(d.assets), chartDiv(el => drawBands(el, P, bands, d.assets))])));
    parts.push(h("div", { class: "section" }, card("All proposals", null, h("div", { class: "tablewrap" }, h("table", { class: "lb" }, [
      h("thead", {}, h("tr", {}, ["Band", "#", "Composition", "Median", "Worst 5%", "Drawdown", "Neutral means", "Eff. classes"]
        .map((t, i) => h("th", { class: i < 3 ? "l" : "", text: t })))),
      h("tbody", {}, P.map(p => {
        const led = (d.ledger || []).find(x => x.detail.includes(`#${p.rank}`) && x.detail.includes(fmt.pct(p.band[0], 1).replace("%", "")));
        return h("tr", { onclick: () => { if (led) { setView("results"); selectPortfolio(led.id); } } }, [
          h("td", { class: "l", text: `${fmt.pct(p.band[0], 1)}–${fmt.pct(p.band[1], 1)}` }), h("td", { class: "l", text: String(p.rank) }),
          h("td", { class: "l" }, compBar(p.weights, d.assets)), h("td", { text: fmt.pct(p.ret_p50, 2) }),
          h("td", { text: fmt.pct(p.ret_p5, 1) }), h("td", { text: fmt.pct(p.max_dd, 1) }),
          h("td", { text: fmt.pct(p.shrunk_p50, 1) }), h("td", { text: fmt.num(p.eff_n_types, 2) })]);
      })),
    ])))));
  }
  parts.push(h("div", { class: "section" }, card("Log", null, h("pre", { class: "log", text: (d.log || []).join("\n") || "no log" }))));
  $("run").replaceChildren(...parts);
}

function drawBands(el, P, bands, A) {
  const f = C.frame(el, { height: 380, margin: { l: 60, r: 20, t: 12, b: 40 } });
  const ex = C.extent(P.map(p => p.max_dd), 0.08);
  const lo = Math.min(...bands.map(b => b[0]), ...P.map(p => p.ret_p50)), hi = Math.max(...bands.map(b => b[1]), ...P.map(p => p.ret_p50));
  const x = C.linear(ex[0], ex[1], 0, f.w), y = C.linear(lo - 0.002, hi + 0.002, f.h, 0);
  bands.forEach((b, i) => {
    s("rect", { x: 0, y: y(b[1]), width: f.w, height: y(b[0]) - y(b[1]), fill: i % 2 ? "var(--surface-2)" : "transparent" }, f.g);
  });
  C.axes(f, x, y, { yFmt: v => fmt.pct(v, 1), xFmt: v => fmt.pct(v, 0), xTitle: "max drawdown in the worst 2%  ← better",
    yTitle: "median 10-year return" });
  const pts = P.map(p => ({ p, px: x(p.max_dd), py: y(p.ret_p50) }));
  for (const q of pts) {
    s("circle", { cx: q.px, cy: q.py, r: q.p.rank === 1 ? 6 : 4.5, fill: q.p.rank === 1 ? "var(--accent)" : "var(--dot)",
      stroke: "var(--surface)", "stroke-width": 2 }, f.g);
    if (q.p.rank === 1) s("text", { x: q.px - 9, y: q.py + 4, "text-anchor": "end", class: "lbl",
      text: `${fmt.pct(q.p.band[0], 1)}–${fmt.pct(q.p.band[1], 1)}` }, f.g);
  }
  C.nearestLayer(f, pts, {
    onHover: (q, e) => C.tip(e, [h("div", { class: "t-title", text: `band ${fmt.pct(q.p.band[0], 1)}–${fmt.pct(q.p.band[1], 1)} · #${q.p.rank}` }),
      compBar(q.p.weights, A), h("div", { style: { height: "6px" } }),
      C.tipRow("median", fmt.pct(q.p.ret_p50, 2)), C.tipRow("worst 5%", fmt.pct(q.p.ret_p5, 1)),
      C.tipRow("drawdown", fmt.pct(q.p.max_dd, 1)), C.tipRow("neutral means", fmt.pct(q.p.shrunk_p50, 1))]),
    onLeave: C.untip,
  });
}

/* ═══════════════════════ navigation ═══════════════════════ */
function setView(v) {
  S.view = v;
  document.querySelectorAll(".tab").forEach(t => t.classList.toggle("on", t.dataset.view === v));
  document.querySelectorAll(".view").forEach(el => el.classList.toggle("on", el.id === "view-" + v));
  const hash = v === "runs" && S.run ? `#runs/${S.run.kind}/${S.run.name}` : "#" + v;
  if (location.hash !== hash) history.replaceState(null, "", hash);
  if (v === "results" && S.board) { renderFrontier(); renderTable(); }
  if (v === "runs" && !S.runData) loadRun(true);
}
document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => setView(t.dataset.view)));

let resizeT = null;
addEventListener("resize", () => {
  clearTimeout(resizeT);
  resizeT = setTimeout(() => {
    if (S.view === "results" && S.board) renderFrontier();
    if (S.view === "runs" && S.runData) (S.runData.kind === "research" ? renderResearchRun : renderBandRun)(S.runData);
  }, 150);
});

(async function init() {
  const m = location.hash.match(/^#runs\/(\w+)\/(.+)$/);
  await poll();
  if (m) openRun(m[1], decodeURIComponent(m[2]));
  else if (location.hash === "#runs") setView("runs");
  setInterval(poll, 2000);
})();
