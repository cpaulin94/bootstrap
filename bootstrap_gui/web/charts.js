/* charts.js — a small SVG toolkit for the research dashboard.
 * No dependencies. Text always goes through textContent. */
"use strict";

const C = (() => {
  const NS = "http://www.w3.org/2000/svg";

  function s(tag, attrs = {}, parent = null) {
    const el = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null) continue;
      if (k === "text") el.textContent = v;
      else el.setAttribute(k, v);
    }
    if (parent) parent.appendChild(el);
    return el;
  }

  function h(tag, attrs = {}, children = []) {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "text") el.textContent = v;
      else if (k === "class") el.className = v;
      else if (k === "style" && typeof v === "object") Object.assign(el.style, v);
      else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v);
    }
    for (const c of [].concat(children)) {
      if (c === null || c === undefined || c === false) continue;
      el.appendChild(typeof c === "string" || typeof c === "number" ? document.createTextNode(String(c)) : c);
    }
    return el;
  }

  function niceStep(span, n) {
    const raw = span / Math.max(1, n);
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const r = raw / mag;
    return (r >= 5 ? 10 : r >= 2 ? 5 : r >= 1 ? 2 : 1) * mag;
  }

  function linear(d0, d1, r0, r1) {
    if (d0 === d1) { d0 -= 1e-6; d1 += 1e-6; }
    const f = v => r0 + (v - d0) / (d1 - d0) * (r1 - r0);
    f.invert = p => d0 + (p - r0) / (r1 - r0) * (d1 - d0);
    f.domain = [d0, d1];
    f.ticks = (n = 5) => {
      const st = niceStep(Math.abs(d1 - d0), n);
      const lo = Math.min(d0, d1), hi = Math.max(d0, d1);
      const out = [];
      for (let v = Math.ceil(lo / st) * st; v <= hi + st * 1e-9; v += st) out.push(+v.toPrecision(12));
      return out;
    };
    return f;
  }

  function log(d0, d1, r0, r1) {
    const l0 = Math.log10(d0), l1 = Math.log10(d1);
    const f = v => r0 + (Math.log10(Math.max(v, 1e-12)) - l0) / (l1 - l0) * (r1 - r0);
    f.domain = [d0, d1];
    f.ticks = () => {
      const out = [];
      for (let e = Math.floor(l0); e <= Math.ceil(l1); e++)
        for (const m of [1, 2, 5]) {
          const v = m * Math.pow(10, e);
          if (v >= d0 * 0.999 && v <= d1 * 1.001) out.push(v);
        }
      return out;
    };
    return f;
  }

  function extent(vals, pad = 0.06) {
    const v = vals.filter(x => x !== null && x !== undefined && isFinite(x));
    if (!v.length) return [0, 1];
    let lo = Math.min(...v), hi = Math.max(...v);
    if (lo === hi) { lo -= Math.abs(lo) * 0.1 || 0.01; hi += Math.abs(hi) * 0.1 || 0.01; }
    const p = (hi - lo) * pad;
    return [lo - p, hi + p];
  }

  const fmt = {
    pct: (x, d = 1) => x === null || x === undefined || !isFinite(x) ? "–" :
      (x * 100).toFixed(d).replace(".", ",") + "%",
    pp: (x, d = 2) => x === null || x === undefined || !isFinite(x) ? "–" :
      (x >= 0 ? "+" : "−") + Math.abs(x * 100).toFixed(d).replace(".", ",") + " pp",
    num: (x, d = 2) => x === null || x === undefined || !isFinite(x) ? "–" : x.toFixed(d).replace(".", ","),
    int: x => x === null || x === undefined ? "–" : Math.round(x).toLocaleString("it-IT"),
    when: ts => {
      if (!ts) return "–";
      const d = typeof ts === "number" ? new Date(ts * 1000) : new Date(ts);
      return d.toLocaleString("it-IT", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
    },
    ago: ts => {
      if (!ts) return "–";
      const sec = Date.now() / 1000 - (typeof ts === "number" ? ts : Date.parse(ts) / 1000);
      if (sec < 60) return "ora";
      if (sec < 3600) return Math.round(sec / 60) + " min fa";
      if (sec < 86400) return Math.round(sec / 3600) + " h fa";
      return Math.round(sec / 86400) + " g fa";
    },
    dur: sec => {
      if (!sec && sec !== 0) return "–";
      if (sec < 90) return Math.round(sec) + " s";
      if (sec < 5400) return Math.round(sec / 60) + " min";
      return (sec / 3600).toFixed(1).replace(".", ",") + " h";
    },
  };

  /* metric formatter from catalog unit */
  function fmtUnit(unit, x) {
    if (unit === "pct") return fmt.pct(x, Math.abs(x) < 0.1 ? 2 : 1);
    if (unit === "count") return fmt.int(x);
    return fmt.num(x, 2);
  }

  /* ── tooltip ── */
  let tipEl = null;
  function tip(evt, nodes) {
    if (!tipEl) { tipEl = h("div", { class: "tip" }); document.body.appendChild(tipEl); }
    tipEl.replaceChildren(...[].concat(nodes));
    tipEl.classList.add("on");
    const pad = 14, r = tipEl.getBoundingClientRect();
    let x = evt.clientX + pad, y = evt.clientY + pad;
    if (x + r.width > innerWidth - 8) x = evt.clientX - r.width - pad;
    if (y + r.height > innerHeight - 8) y = evt.clientY - r.height - pad;
    tipEl.style.left = x + "px";
    tipEl.style.top = y + "px";
  }
  function untip() { if (tipEl) tipEl.classList.remove("on"); }
  function tipRow(label, value, color) {
    return h("div", { class: "t-row" }, [
      h("span", {}, [color ? h("i", { class: "t-key", style: { background: color } }) : null, label]),
      h("b", { text: value }),
    ]);
  }

  /* ── frame + axes ── */
  function frame(el, { height = 300, margin = {} } = {}) {
    const m = Object.assign({ t: 12, r: 16, b: 38, l: 52 }, margin);
    el.replaceChildren();
    const W = Math.max(280, el.clientWidth || 600);
    const svg = s("svg", { viewBox: `0 0 ${W} ${height}`, height, role: "img" }, el);
    const g = s("g", { transform: `translate(${m.l},${m.t})` }, svg);
    return { svg, g, w: W - m.l - m.r, h: height - m.t - m.b, m, W, H: height };
  }

  function axes(f, x, y, o = {}) {
    const { g, w, h: hh } = f;
    const grid = s("g", { class: "grid" }, g);
    const yt = o.yTicks || y.ticks(o.nY || 5);
    for (const t of yt) {
      const py = y(t);
      if (py < -0.5 || py > hh + 0.5) continue;
      s("line", { x1: 0, x2: w, y1: py, y2: py }, grid);
      s("text", { x: -8, y: py + 3.5, "text-anchor": "end", text: (o.yFmt || String)(t) }, g);
    }
    if (o.xGrid) {
      for (const t of (o.xTicks || x.ticks(o.nX || 6))) {
        const px = x(t);
        if (px >= 0 && px <= w) s("line", { x1: px, x2: px, y1: 0, y2: hh }, grid);
      }
    }
    s("line", { class: "base", x1: 0, x2: w, y1: hh, y2: hh }, g);
    for (const t of (o.xTicks || x.ticks(o.nX || 6))) {
      const px = x(t);
      if (px < -0.5 || px > w + 0.5) continue;
      s("line", { class: "base", x1: px, x2: px, y1: hh, y2: hh + 4 }, g);
      s("text", { x: px, y: hh + 16, "text-anchor": "middle", text: (o.xFmt || String)(t) }, g);
    }
    if (o.xTitle) s("text", { class: "ax-title", x: w, y: hh + 32, "text-anchor": "end", text: o.xTitle }, g);
    if (o.yTitle) s("text", { class: "ax-title", x: -f.m.l + 2, y: -2, "text-anchor": "start", text: o.yTitle }, g);
  }

  function path(points) {
    let d = "";
    let pen = false;
    for (const [px, py] of points) {
      if (px === null || py === null || !isFinite(px) || !isFinite(py)) { pen = false; continue; }
      d += (pen ? "L" : "M") + px.toFixed(1) + "," + py.toFixed(1);
      pen = true;
    }
    return d;
  }

  /* Nearest-point hit layer: the pointer only has to be closest. */
  function nearestLayer(f, pts, { onHover, onLeave, onClick, maxDist = 40 }) {
    const r = s("rect", { x: 0, y: 0, width: f.w, height: f.h, fill: "transparent" }, f.g);
    let last = null;
    function find(evt) {
      const b = r.getBoundingClientRect();
      const sx = f.w / b.width, sy = f.h / b.height;
      const px = (evt.clientX - b.left) * sx, py = (evt.clientY - b.top) * sy;
      let best = null, bd = Infinity;
      for (const p of pts) {
        const d = (p.px - px) ** 2 + (p.py - py) ** 2;
        if (d < bd) { bd = d; best = p; }
      }
      return bd <= maxDist * maxDist ? best : null;
    }
    r.addEventListener("pointermove", e => {
      const p = find(e);
      if (p) { r.style.cursor = onClick ? "pointer" : "default"; onHover && onHover(p, e); last = p; }
      else { r.style.cursor = "default"; if (last) { onLeave && onLeave(); last = null; } }
    });
    r.addEventListener("pointerleave", () => { last = null; onLeave && onLeave(); });
    if (onClick) r.addEventListener("click", e => { const p = find(e); if (p) onClick(p, e); });
    return r;
  }

  /* Vertical crosshair snapping to the nearest x among xs. */
  function crosshair(f, xs, xScale, { onMove, onLeave }) {
    const line = s("line", { y1: 0, y2: f.h, stroke: "var(--baseline)", "stroke-width": 1, visibility: "hidden" }, f.g);
    const r = s("rect", { x: 0, y: 0, width: f.w, height: f.h, fill: "transparent" }, f.g);
    r.addEventListener("pointermove", e => {
      const b = r.getBoundingClientRect();
      const px = (e.clientX - b.left) * f.w / b.width;
      let bi = 0, bd = Infinity;
      xs.forEach((x, i) => { const d = Math.abs(xScale(x) - px); if (d < bd) { bd = d; bi = i; } });
      line.setAttribute("x1", xScale(xs[bi]));
      line.setAttribute("x2", xScale(xs[bi]));
      line.setAttribute("visibility", "visible");
      onMove(bi, e);
    });
    r.addEventListener("pointerleave", () => { line.setAttribute("visibility", "hidden"); onLeave && onLeave(); });
    return r;
  }

  return { s, h, linear, log, extent, fmt, fmtUnit, tip, untip, tipRow, frame, axes, path, nearestLayer, crosshair };
})();
