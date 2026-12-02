"""Builds the menu page (editorial-report style) from ../menu.json + comments.json + prose.json."""
import json, math, os
from html import escape

SCR = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(SCR)
CSS = open("/Users/cpaulin94/.claude/skills/editorial-report/assets/report.css").read()
M = json.load(open(os.environ.get("MENU_JSON", f"{RUN}/menu.json")))
C = json.load(open(os.environ.get("MENU_COMM", f"{SCR}/comments.json")))
P = json.load(open(os.environ.get("MENU_PROSE", f"{SCR}/prose.json")))
rows, cur, tickers = M["rows"], M["current"], M["tickers"]
eff = [r for r in rows if not r.get("dominated_by")]          # Pareto-efficient portfolios only
menu_rows = [r for r in eff if r["kind"] in ("menu", "oro5")]
buy_rows = [r for r in eff if r["kind"] == "acquisti"]
QSTEP = 0.0025
K = M["injection"]

NAMES = {"SP5A": "S&P 500", "WEBN": "All-World", "WRDA": "MSCI World", "MWEQ": "World equal weight",
         "EXUS": "World ex USA", "IWMO": "Momentum", "IWVL": "Value", "MVOL": "Min volatility",
         "LGAP": "Pacifico ex Giappone", "PRAM": "Emergenti", "XDWS": "Beni di consumo di base",
         "HPRD": "Immobiliare (REIT)", "GOVH": "Titoli di Stato globali EUR-hedged", "GOLD": "Oro",
         "BTOP50": "Trend following (CTA)"}
GROUP = {t: 1 for t in tickers}
for t in ("GOVH", "GOLD", "BTOP50"):
    GROUP[t] = 3
GROUP["HPRD"] = 2
GROUP_NAME = {1: "Azioni", 2: "Immobiliare", 3: "Diversificatori (Stato, oro, trend)"}
SUBS = (("A", "premi"), ("B", "cicli"), ("C", "valutazioni"), ("D", "diversificazione"),
        ("E", "storia"), ("F", "costi"), ("G", "poco oro"))


def disp(i):
    """Internal id -> what the reader sees: 7.0-3 -> 7,0-3 · b7.0-1 -> 7,0-b1 · A7.0-2 -> A7,0-2."""
    if i.startswith("b"):
        band, n = i[1:].split("-")
        return f"{band.replace('.', ',')}-b{n}"
    return i.replace(".", ",")


def anc(i):
    return i.replace(".", "-")


def pct(x, d=1, sign=False):
    s = f"{x * 100:+.{d}f}" if sign else f"{x * 100:.{d}f}"
    return s.replace(".", ",").replace("-", "−") + "%"


def num(x, d=0):
    return f"{x:.{d}f}".replace(".", ",")


def tier(q):
    return 3 if q >= P["tier_hi"] else (1 if q >= P["tier_lo"] else 2)


TIER_NAME = {3: "qualità alta", 1: "qualità media", 2: "qualità bassa"}


def comp_text(w, min_w=0.02):
    items = sorted(w.items(), key=lambda kv: -kv[1])
    main = [f"{t} {round(x * 100):.0f}%" for t, x in items if x >= min_w]
    small = [(t, x) for t, x in items if 0.0005 <= x < min_w]
    if sum(x for _, x in small) >= 0.005:
        main.append("posizioni sotto il 2%: " + ", ".join(f"{t} {num(x * 100, 1)}%" for t, x in small))
    return ", ".join(main)


def comp_bar(w):
    g = {1: 0.0, 2: 0.0, 3: 0.0}
    for t, x in w.items():
        g[GROUP[t]] += x
    segs = "".join(f'<span class="s{k}" style="width:{g[k] * 100:.1f}%" title="{GROUP_NAME[k]} {round(g[k] * 100)}%"></span>'
                   for k in (1, 2, 3) if g[k] > 0.004)
    return f'<div class="cbar">{segs}</div>'


def kzero_text(r):
    k = r["k_zero"]
    if k == float("inf"):
        dropped = [t for t in cur["weights"] if r["weights"].get(t, 0) < 1e-6]
        return f"senza vendere non si raggiunge mai (esce da {', '.join(dropped)})"
    if k < 1e-9:
        return "si raggiunge senza vendere con qualsiasi liquidità"
    if k >= 10:
        return "senza vendere servirebbe oltre 10 volte il portafoglio"
    return f"senza vendere serve liquidità pari a {num(k, 1)} volte il portafoglio"


def nice_step(span, n=5):
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if raw <= m * mag:
            return m * mag


# ── scatter: p1 (x) vs median (y) ─────────────────────────────────────────
def scatter():
    Wd, H, L, Rm, T, B = 680, 410, 54, 22, 30, 48
    xs = [r["ret_p1"] for r in eff] + [cur["ret_p1"]]
    sx = nice_step(max(xs) - min(xs), 5)
    x0, x1 = math.floor(min(xs) / sx) * sx, math.ceil(max(xs) / sx) * sx
    y0, y1 = 0.058, 0.092
    X = lambda v: L + (v - x0) / (x1 - x0) * (Wd - L - Rm)
    Y = lambda v: T + (y1 - v) / (y1 - y0) * (H - T - B)
    o = [f'<svg class="chart" viewBox="0 0 {Wd} {H}" role="img" aria-label="Rendimento mediano contro rendimento nel caso 1% peggiore, per ogni portafoglio">']
    v = 0.06
    while v <= y1 + 1e-9:
        o.append(f'<line class="grid" x1="{L}" x2="{Wd - Rm}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                 f'<text class="axis" x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{pct(v, 0)}</text>')
        v += 0.01
    v = x0
    while v <= x1 + 1e-9:
        o.append(f'<line class="grid" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}"/>'
                 f'<text class="axis" x="{X(v):.1f}" y="{H - B + 16}" text-anchor="middle">{pct(v, 1 if sx < 0.01 else 0, sign=True)}</text>')
        v += sx
    o.append(f'<text class="axis" x="{(L + Wd - Rm) / 2:.0f}" y="{H - 8}" text-anchor="middle">'
             'CAGR a 10 anni nel caso 1% peggiore  →  meno rischio</text>')
    o.append(f'<text class="axis" x="{L - 8}" y="14" text-anchor="start">↑ rendimento mediano annuo a 10 anni</text>')
    tip = lambda r: (f'{disp(r["id"])} · mediano {pct(r["ret_p50"], 2)} · 1% peggiore {pct(r["ret_p1"], 2, True)} · '
                     f'oro {round(r["gold"] * 100)}% · qualità {r["Q"]:.0f}')
    for r in menu_rows:
        k = tier(r["Q"])
        o.append(f'<a href="#p-{anc(r["id"])}"><circle class="dot" cx="{X(r["ret_p1"]):.1f}" cy="{Y(r["ret_p50"]):.1f}" r="5" '
                 f'style="fill:var(--series-{k})"><title>{tip(r)}</title></circle></a>')
    for r in buy_rows:
        k = tier(r["Q"])
        o.append(f'<a href="#p-{anc(r["id"])}"><circle cx="{X(r["ret_p1"]):.1f}" cy="{Y(r["ret_p50"]):.1f}" r="5" '
                 f'style="fill:var(--paper);stroke:var(--series-{k});stroke-width:2.2"><title>{tip(r)} · solo acquisti</title></circle></a>')
    cx, cy = X(cur["ret_p1"]), Y(cur["ret_p50"])
    o.append(f'<rect x="{cx - 6:.1f}" y="{cy - 6:.1f}" width="12" height="12" transform="rotate(45 {cx:.1f} {cy:.1f})" '
             f'style="fill:var(--paper);stroke:var(--clay);stroke-width:2.5"><title>Portafoglio attuale · mediano '
             f'{pct(cur["ret_p50"], 2)} · 1% peggiore {pct(cur["ret_p1"], 2, True)}</title></rect>')
    o.append(f'<text class="peak-label" x="{cx - 10:.1f}" y="{cy + 4:.1f}" text-anchor="end">attuale</text>')
    for pid in P["label_ids"]:
        r = next(r for r in rows if r["id"] == pid)
        o.append(f'<text class="peak-label" x="{X(r["ret_p1"]) + 8:.1f}" y="{Y(r["ret_p50"]) - 7:.1f}">{disp(pid)}</text>')
    o.append("</svg>")
    leg = ('<div class="legend">' + "".join(f'<span><i style="background:var(--series-{k})"></i>{TIER_NAME[k]}</span>'
                                             for k in (3, 1, 2))
           + '<span><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4.2" '
             'style="fill:var(--paper);stroke:var(--ink-soft);stroke-width:2"/></svg>raggiungibile solo comprando</span>'
           + '<span><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="2.5" y="2.5" width="7" height="7" '
             'transform="rotate(45 6 6)" style="fill:var(--paper);stroke:var(--clay);stroke-width:2"/></svg>il portafoglio attuale</span></div>')
    table = ('<details class="data"><summary>Vedi i dati</summary><div class="table-scroll"><table><tr><th>Portafoglio</th>'
             '<th>Mediano</th><th>1% peggiore</th><th>Oro</th><th>Qualità</th></tr>'
             + "".join(f'<tr><td>{disp(r["id"])}</td><td>{pct(r["ret_p50"], 2)}</td><td>{pct(r["ret_p1"], 2, True)}</td>'
                       f'<td>{round(r["gold"] * 100)}%</td><td>{r["Q"]:.0f}</td></tr>' for r in eff)
             + f'<tr><td>attuale</td><td>{pct(cur["ret_p50"], 2)}</td><td>{pct(cur["ret_p1"], 2, True)}</td>'
               f'<td>{round(cur["gold"] * 100)}%</td><td>{cur["Q"]:.0f}</td></tr>'
             + "</table></div></details>")
    return (f'<figure class="viz"><h3>{escape(P["fig_title"])}</h3><p class="viz-sub">{escape(P["fig_sub"])}</p>{leg}'
            + "".join(o) + f'<p class="viz-note">{escape(P["fig_note"])}</p>{table}</figure>')


# ── frontier: tail risk (p1) vs effective return sources, one line per quarter-point band ──
def frontier_chart():
    Wd, H, L, Rm, T, B = 680, 430, 54, 60, 30, 48
    pts = [r for r in menu_rows if r["kind"] == "menu"]
    xs = [r["n_src"] for r in pts] + [cur["n_src"]]
    ys = [r["ret_p1"] for r in pts] + [cur["ret_p1"]]
    x0, x1 = math.floor(min(xs) * 2 - 0.2) / 2, math.ceil(max(xs) * 2) / 2
    y0, y1 = math.floor(min(ys) * 100) / 100, math.ceil(max(ys) * 100) / 100
    X = lambda v: L + (v - x0) / (x1 - x0) * (Wd - L - Rm)
    Y = lambda v: T + (y1 - v) / (y1 - y0) * (H - T - B)
    o = [f'<svg class="chart" viewBox="0 0 {Wd} {H}" role="img" aria-label="Caso 1% peggiore contro fonti di rendimento effettive, per fascia di rendimento">']
    v = y0
    while v <= y1 + 1e-9:
        o.append(f'<line class="grid" x1="{L}" x2="{Wd - Rm}" y1="{Y(v):.1f}" y2="{Y(v):.1f}"/>'
                 f'<text class="axis" x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end">{pct(v, 0, sign=True)}</text>')
        v += 0.01
    v = x0
    while v <= x1 + 1e-9:
        o.append(f'<line class="grid" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{H - B}"/>'
                 f'<text class="axis" x="{X(v):.1f}" y="{H - B + 16}" text-anchor="middle">{num(v, 1)}</text>')
        v += 0.5
    o.append(f'<text class="axis" x="{(L + Wd - Rm) / 2:.0f}" y="{H - 8}" text-anchor="middle">'
             'fonti di rendimento effettive (su 8)  →  più diversificato</text>')
    o.append(f'<text class="axis" x="{L - 8}" y="14" text-anchor="start">↑ CAGR a 10 anni nel caso 1% peggiore</text>')
    bands = sorted({r["band"][0] for r in pts})
    labels = []                                              # (x, y, text) placed after, without overlaps
    for b in bands:
        line = sorted([r for r in pts if abs(r["band"][0] - b) < 1e-9], key=lambda r: r["n_src"])
        if len(line) > 1:
            o.append('<polyline points="' + " ".join(f"{X(r['n_src']):.1f},{Y(r['ret_p1']):.1f}" for r in line)
                     + '" style="fill:none;stroke:var(--ink-faint);stroke-width:1.5"/>')
        last = line[-1]
        labels.append([X(last["n_src"]) + 8, Y(last["ret_p1"]) + 4, f"{num(b * 100, 2)}%"])
        for r in line:
            o.append(f'<a href="#p-{anc(r["id"])}"><circle class="dot" cx="{X(r["n_src"]):.1f}" cy="{Y(r["ret_p1"]):.1f}" r="5" '
                     f'style="fill:var(--series-{tier(r["Q"])})"><title>{disp(r["id"])} · mediano {pct(r["ret_p50"], 2)} · '
                     f'1% peggiore {pct(r["ret_p1"], 2, True)} · fonti {num(r["n_src"], 1)} · qualità {r["Q"]:.0f}</title></circle></a>')
    labels.sort(key=lambda t: t[1])
    for i in range(1, len(labels)):                          # push down labels that would overlap
        for j in range(i):
            if abs(labels[i][0] - labels[j][0]) < 48 and labels[i][1] - labels[j][1] < 12:
                labels[i][1] = labels[j][1] + 12
    o += [f'<text class="axis" x="{x:.1f}" y="{y:.1f}">{t}</text>' for x, y, t in labels]
    cx, cy = X(cur["n_src"]), Y(cur["ret_p1"])
    o.append(f'<rect x="{cx - 6:.1f}" y="{cy - 6:.1f}" width="12" height="12" transform="rotate(45 {cx:.1f} {cy:.1f})" '
             f'style="fill:var(--paper);stroke:var(--clay);stroke-width:2.5"><title>Portafoglio attuale · fonti {num(cur["n_src"], 1)} · '
             f'1% peggiore {pct(cur["ret_p1"], 2, True)}</title></rect>'
             f'<text class="peak-label" x="{cx + 10:.1f}" y="{cy + 18:.1f}">attuale (7,9%)</text>')
    o.append("</svg>")
    leg = ('<div class="legend">' + "".join(f'<span><i style="background:var(--series-{k})"></i>{TIER_NAME[k]}</span>' for k in (3, 1, 2))
           + '<span><svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="2.5" y="2.5" width="7" height="7" '
             'transform="rotate(45 6 6)" style="fill:var(--paper);stroke:var(--clay);stroke-width:2"/></svg>il portafoglio attuale</span></div>')
    table = ('<details class="data"><summary>Vedi i dati</summary><div class="table-scroll"><table><tr><th>Fascia</th><th>Portafoglio</th>'
             '<th>Fonti effettive</th><th>1% peggiore</th><th>Mediano</th></tr>'
             + "".join(f'<tr><td>{num(r["band"][0] * 100, 2)}%</td><td>{disp(r["id"])}</td><td>{num(r["n_src"], 2)}</td>'
                       f'<td>{pct(r["ret_p1"], 2, True)}</td><td>{pct(r["ret_p50"], 2)}</td></tr>'
                       for r in sorted(pts, key=lambda r: (r["band"][0], r["n_src"])))
             + "</table></div></details>")
    return (f'<figure class="viz"><h3>{escape(P["fr_title"])}</h3><p class="viz-sub">{escape(P["fr_sub"])}</p>{leg}'
            + "".join(o) + f'<p class="viz-note">{escape(P["fr_note"])}</p>{table}</figure>')


# ── tables + cards ────────────────────────────────────────────────────────
def table(rs, sell=True):
    h = ['<div class="table-scroll"><table class="menu"><thead><tr><th>Portafoglio</th><th>Fonti effettive</th><th>Oro</th><th>Mediano</th>'
         '<th>1% peggiore</th><th>2000–03</th><th>2008</th><th>2022</th>'
         '<th>Senza vantaggi storici</th>' + (f'<th>Da vendere con liquidità {num(K, 1)}×</th>' if sell else "")
         + '<th>Qualità</th></tr></thead><tbody>']
    for r in rs:
        h.append(f'<tr><td><a href="#p-{anc(r["id"])}">{disp(r["id"])}</a></td><td>{num(r["n_src"], 1)}</td><td>{round(r["gold"] * 100)}%</td>'
                 f'<td>{pct(r["ret_p50"], 2)}</td><td><b>{pct(r["ret_p1"], 2, True)}</b></td>'
                 f'<td>{pct(r["stress"]["dotcom"], 0)}</td><td>{pct(r["stress"]["gfc"], 0)}</td><td>{pct(r["stress"]["y2022"], 0)}</td>'
                 f'<td>{pct(r["shrunk_p50"], 1)}</td>'
                 + (f'<td>{round(r["sell"][str(K)] * 100)}%</td>' if sell else "")
                 + f'<td><span class="qpill q{tier(r["Q"])}">{r["Q"]:.0f}</span></td></tr>')
    h.append("</tbody></table></div>")
    return "".join(h)


def card(r, buy=False):
    c = C[r["id"]]
    k = tier(r["Q"])
    cls = "good" if k == 3 else ("bad" if k == 2 else "")
    subs = " · ".join(f"{lab} {r[key]:.0f}" for key, lab in SUBS)
    tag = ' <span class="tag gold">oro ≤5%</span>' if r["kind"] == "oro5" else (
        f' <span class="tag gold">fonti ≥ {num(r["level"], 1)}</span>' if r.get("level") else "")
    if buy:
        b = sorted(r["buys"].items(), key=lambda kv: -kv[1])
        big = [(t, x) for t, x in b if x >= 0.005]
        crumbs = sum(x for t, x in b if x < 0.005)
        action = (f'<p class="card-buy"><b>Con {round(K * 100)} € di liquidità ogni 100 € di portafoglio, compra:</b> '
                  + ", ".join(f"{t} {num(x * 100, 1)} €" for t, x in big)
                  + (f", più ritocchi sotto i 50 centesimi per {num(crumbs * 100, 1)} €" if crumbs >= 0.0005 else "")
                  + "; non vendi nulla.</p>")
    else:
        action = ""
    meta = (f'{subs} · fonti di rendimento effettive {num(r["n_src"], 1)} su 8 · regimi coperti {num(r["n_reg"], 1)} su 4 · '
            f'mega-cap/AI ≈{round(r["ai"] * 100)}% · USD ≈{round(r["usd"] * 100)}% · TER {num(r["ter"], 2)}% · '
            f'drawdown 2% peggiore {pct(-r["max_dd"], 0)} · 1% peggiore se l\'oro rende solo l\'inflazione {pct(r["gold_p1"], 1, True)}')
    if not buy:
        meta += (f' · da vendere con liquidità {num(K, 1)}× il portafoglio: {round(r["sell"][str(K)] * 100)}% · {kzero_text(r)}')
    return (f'<div class="card {cls}" id="p-{anc(r["id"])}"><div class="card-head"><span class="card-title">'
            f'{disp(r["id"])} · {escape(c["name"])}{tag}</span><span class="tag">qualità {r["Q"]:.0f}</span></div>'
            f'{comp_bar(r["weights"])}<p class="card-comp">{escape(comp_text(r["weights"]))}</p>{action}'
            f'<p class="card-detail">{escape(c["text"])}</p><p class="card-meta">{meta}</p></div>')


def band_section(lo, hi):
    # frontier order: fewest sources and lowest risk first, then the low-gold alternative
    rs = sorted([r for r in menu_rows if abs(r["band"][0] - lo) < 1e-9], key=lambda r: (r["kind"] == "oro5", r["n_src"]))
    h = [f'<h3 class="band-h" id="fascia-{int(round(lo * 10000))}">Fascia {num(lo * 100, 2)}–{num(hi * 100, 2)}%</h3>']
    if not rs:
        return "".join(h) + "<p>Nessun portafoglio trovato in questa fascia.</p>"
    h.append(table(rs))
    h.append('<div class="cards">' + "".join(card(r) for r in rs) + "</div>")
    return "".join(h)


def buy_section():
    rs = sorted(buy_rows, key=lambda r: (r["band"][0], r["n_src"]))
    return table(rs, sell=False) + '<div class="cards">' + "".join(card(r, buy=True) for r in rs) + "</div>"


def current_block():
    comps = [("Premi con fondamento", "A", "quanto del portafoglio è pagato per un rischio con una spiegazione economica (utili, cedole, premi documentati)"),
             ("Cicli economici", "B", f"equilibrio tra i quattro regimi crescita × inflazione, tenuta nel peggiore e numero di regimi in cui qualcosa vince: {num(cur['n_reg'], 1)} su 4"),
             ("Valutazioni di partenza", "C", "quanto sono care o a buon mercato oggi le componenti, alla luce del ciclo"),
             ("Diversificazione", "D", f"fonti di rendimento indipendenti, pesate per il rischio: {num(cur['n_src'], 1)} su 8 (contando le classi alla vecchia maniera sarebbero {num(cur['ent'], 1)}); più esposizione alle mega-cap AI e pesi di nicchia"),
             ("Dipendenza dalla storia", "E", "quanto il rendimento storico cala se nessun asset ha un vantaggio di Sharpe"),
             ("Costi e semplicità", "F", "TER medio ponderato reale e numero di posizioni da gestire"),
             ("Poco oro", "G", "100 senza oro, 0 con l'oro al limite del 10%: il contrappeso esplicito al rischio che il backtest sopravvaluti l'oro")]
    o = [f'<section class="score-block"><p class="eyebrow" style="margin-bottom:.5rem">Il portafoglio attuale, con lo stesso metro</p>'
         f'<div class="score-row"><span class="score-num">{cur["Q"]:.0f}</span><span class="score-den">su 100</span></div>'
         f'<p class="score-note">{escape(P["current_note"])}</p><div class="components">']
    for name, key, why in comps:
        o.append(f'<div><div class="component-head"><span class="component-name">{name}</span>'
                 f'<span class="component-val">{cur[key]:.0f} · peso {round(M["weights"][key] * 100)}%</span></div>'
                 f'<div class="meter"><span style="width:{cur[key]:.0f}%"></span></div><p class="component-why">{why}.</p></div>')
    o.append("</div></section>")
    return "".join(o)


def asset_table():
    A = M["assets"]
    lab = lambda reg: " / ".join(("+" if x > 0 else ("−" if x < 0 else "")) + num(abs(x), 1 if x % 1 else 0) for x in reg)
    h = ['<details class="data"><summary>I giudizi per asset (modificabili)</summary><div class="table-scroll"><table>'
         '<tr><th>Asset</th><th>Premio</th><th>Valutazione oggi</th><th>Regimi G+I− / G+I+ / G−I− / G−I+</th>'
         '<th>Fonti di rendimento</th><th>Mega-cap/AI</th><th>USD</th><th>TER reale</th><th>Perché</th></tr>']
    F = next(m for m in M["diversity"]["measures"] if m["name"] == "fonti")
    src = lambda t: " + ".join(f"{round(x * 100)}% {c}" for c, x in zip(F["columns"], F["loadings"][t]) if x > 0)
    for t in tickers:
        a = A[t]
        h.append(f'<tr><td><b>{t}</b> {NAMES[t]}</td><td>{num(a["A"], 1)}</td><td>{num(a["C"], 1)}</td><td>{lab(a["reg"])}</td>'
                 f'<td style="white-space:normal;min-width:8rem">{src(t)}</td><td>{round(a["ai"] * 100)}%</td><td>{round(a["usd"] * 100)}%</td><td>{num(a["ter"], 2)}%</td>'
                 f'<td class="why">{escape(P["asset_why"][t])}</td></tr>')
    h.append("</table></div></details>")
    return "".join(h)


def para(p):
    return f'<div class="table-scroll">{p}</div>' if p.lstrip().startswith("<table") else f"<p>{p}</p>"


def clean_table():
    CL = json.load(open(os.environ.get("MENU_CLEAN", f"{RUN}/shortlist_clean.json")))
    h = ['<div class="table-scroll"><table class="menu"><thead><tr><th>Portafoglio</th><th style="text-align:left">Versione semplificata</th>'
         '<th>Mediano</th><th>1% peggiore</th><th>Drawdown 2% peggiore</th><th>Senza vantaggi storici</th></tr></thead><tbody>']
    for pid, c in CL.items():
        comp = ", ".join(f"{t} {round(x * 100)}%" for t, x in sorted(c["weights"].items(), key=lambda kv: -kv[1]))
        if c.get("buys"):
            comp = "compra " + ", ".join(f"{t} {num(x, 1)} €" for t, x in sorted(c["buys"].items(), key=lambda kv: -kv[1])) \
                   + " ogni 100 € di portafoglio, e non vendere nulla"
        h.append(f'<tr><td><a href="#p-{anc(pid)}">{disp(pid)}</a></td><td style="text-align:left;white-space:normal;min-width:15rem">{comp}</td>'
                 f'<td>{pct(c["ret_p50"], 2)}</td><td><b>{pct(c["ret_p1"], 2, True)}</b></td><td>{pct(-c["max_dd"], 0)}</td>'
                 f'<td>{pct(c["shrunk_p50"], 1)}</td></tr>')
    h.append("</tbody></table></div>")
    return "".join(h)


def injection_table():
    h = ['<div class="table-scroll"><table class="menu"><thead><tr><th>Portafoglio</th><th>Liquidità = metà del portafoglio</th>'
         '<th>Liquidità = tutto il portafoglio</th><th>Liquidità = 2× il portafoglio</th><th>Liquidità per non vendere nulla</th></tr></thead><tbody>']
    for pid in P["shortlist"]:
        r = next(r for r in rows if r["id"] == pid)
        kz = "mai" if r["k_zero"] == float("inf") else ("oltre 10×" if r["k_zero"] >= 10 else f'{num(r["k_zero"], 1)}×')
        h.append(f'<tr><td><a href="#p-{anc(pid)}">{disp(pid)}</a></td>'
                 + "".join(f'<td>{round(r["sell"][k] * 100)}%</td>' for k in ("0.5", "1", "2")) + f"<td>{kz}</td></tr>")
    h.append("</tbody></table></div>")
    return "".join(h)


EXTRA_CSS = """
body { padding-left: max(1.5rem, env(safe-area-inset-left, 0px)); padding-right: max(1.5rem, env(safe-area-inset-right, 0px)); }
@media (max-width: 30rem) { body { padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); } }
.sans { font-family: ui-sans-serif, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
table.menu { border-collapse: collapse; width: 100%; margin: .4rem 0 1.25rem; font-size: .8125rem;
  font-family: ui-sans-serif, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; font-variant-numeric: tabular-nums; }
table.menu th { color: var(--ink-faint); font-weight: 500; text-align: right; padding: .3rem .5rem; border-bottom: 1px solid var(--rule); vertical-align: bottom; line-height: 1.3; }
table.menu td { text-align: right; padding: .35rem .5rem; border-bottom: 1px solid var(--rule); white-space: nowrap; }
table.menu th:first-child, table.menu td:first-child { text-align: left; padding-left: 0; }
table.menu a { text-decoration: none; border-bottom: 1px dotted var(--ink-faint); }
.qpill { display: inline-block; min-width: 2.2em; text-align: center; padding: .05rem .4rem; border-radius: 3px; font-weight: 600; }
.qpill.q3 { background: var(--sage-soft); color: var(--ink); }
.qpill.q1 { background: var(--paper-warm); color: var(--ink); }
.qpill.q2 { background: var(--clay-soft); color: var(--ink); }
.cbar { display: flex; height: 6px; border-radius: 3px; overflow: hidden; background: var(--paper-warm); margin: .55rem 0 .35rem; }
.cbar span { display: block; height: 100%; }
.cbar .s1 { background: var(--series-1); } .cbar .s2 { background: var(--series-2); } .cbar .s3 { background: var(--series-3); }
.card-comp, .card-buy { font-family: ui-sans-serif, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; font-size: .8125rem; color: var(--ink); margin: 0 0 .5rem; font-variant-numeric: tabular-nums; }
.card-buy b { font-weight: 600; }
.card { scroll-margin-top: 1.5rem; }
.tag.gold { margin-left: .4rem; font-weight: 500; }
h3.band-h { font-size: 1.125rem; margin-top: 2.5rem; }
td.why { white-space: normal; min-width: 16rem; color: var(--ink-soft); }
details.data td { vertical-align: top; }
.legend span { display: inline-flex; align-items: center; gap: .35rem; margin-right: 1rem; }
.sources li { font-size: .875rem; color: var(--ink-soft); margin-bottom: .3rem; }
"""


def section(sec):
    out = [f'<div class="sheet"><h2 id="{sec["anchor"]}">' if sec.get("anchor") else '<div class="sheet"><h2>',
           f'{escape(sec["h"])}</h2>' + "".join(para(p) for p in sec["ps"]) + "</div>"]
    if sec.get("frontier"):
        out.append(frontier_chart())
    if sec.get("buy"):
        out.append(buy_section())
    if sec.get("injection"):
        out.append(injection_table())
    if sec.get("clean"):
        out.append(clean_table())
    if sec.get("assets"):
        out.append(asset_table())
    return "".join(out)


def main():
    body = [f'<article class="wide"><header class="sheet"><p class="eyebrow">{escape(P["eyebrow"])}</p>'
            f'<h1>{escape(P["h1"])}</h1><p class="dek">{escape(P["dek"])}</p><p class="lead">{escape(P["lead"])}</p></header>']
    body.append('<h2>I numeri</h2>' + '<div class="stats">' + "".join(
        f'<div class="stat"><div class="stat-value">{escape(v)}</div><p class="stat-caption">{escape(c)}</p></div>'
        for v, c in P["stats"]) + "</div>")
    body.append(scatter())
    for sec in P["sections_before"]:
        body.append(section(sec))
    body.append(current_block())
    for sec in P["sections_mid"]:
        body.append(section(sec))
    body.append('<h2 id="menu">Il menu</h2><div class="sheet">' + "".join(f"<p>{p}</p>" for p in P["menu_intro"]) + "</div>")
    for lo in (0.06, 0.07, 0.08):
        body.append(f'<h2 class="pp">Tra il {num(lo * 100, 0)} e il {num(lo * 100 + 1, 0)}%</h2>')
        body.append(f'<div class="sheet"><p>{P["pp_intro"][str(int(round(lo * 100)))]}</p></div>')
        for q in range(4):
            body.append(band_section(round(lo + q * QSTEP, 6), round(lo + (q + 1) * QSTEP, 6)))
    for sec in P["sections_after"]:
        body.append(section(sec))
    body.append(f'<div class="sheet"><h2>In conclusione</h2>' + "".join(f"<p>{p}</p>" for p in P["close"])
                + f'<div class="disclaimer">{P["disclaimer"]}</div>'
                + '<h3>Fonti sul contesto attuale</h3><ul class="sources">'
                + "".join(f'<li><a href="{u}">{escape(t)}</a></li>' for t, u in P["sources"]) + "</ul>"
                + f'<footer><p>{escape(P["footer1"])}</p><p>{escape(P["footer2"])}</p></footer></div></article>')
    html = (f'<title>{escape(P["title"])}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            f"<style>\n{CSS}\n{EXTRA_CSS}</style>\n" + "\n".join(body))
    open(os.environ.get("MENU_HTML", f"{SCR}/menu_portafogli.html"), "w").write(html)
    print(len(html))


main()
