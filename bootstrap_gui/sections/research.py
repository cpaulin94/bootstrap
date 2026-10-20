"""bootstrap_gui.sections.research — the Research panel.

The control room for the research bot and the band search:

* left: configure and launch a run (a separate process, see
  :mod:`bootstrap_gui.research_runs`);
* right, top: every run on disk, with its live state, plus stop / resume /
  open in the dashboard and the tail of its log;
* right, bottom: the results ledger (:mod:`engine.ledger`): how many
  portfolios have been found and verified, the verification protocol, the
  portfolio you hold now, and the verification job.

The visualisation itself (Pareto frontier, leaderboard, the anatomy of each
search) is the browser dashboard served by
:class:`bootstrap_gui.research_server.ResearchServer`; this panel starts it
and opens it.
"""

from __future__ import annotations

import logging
import os
import queue
import tkinter as tk
import webbrowser
from tkinter import ttk
from typing import Optional

from engine import runinfo
from bootstrap_gui import research_runs, theme
from bootstrap_gui.library import PortfolioLibrary
from bootstrap_gui.research_server import ResearchServer
from bootstrap_gui.research_service import ResearchService
from bootstrap_gui.runner_mixin import BackgroundJobMixin
from bootstrap_gui.widgets import AccentButton, ErrorLabel, FieldLabel, ScrollableFrame, StyledButton

log = logging.getLogger("bootstrap.gui.research")

_STATE_IT = {"running": "in corso", "finished": "conclusa", "interrupted": "interrotta"}
_KIND_IT = {"research": "ricerca robusta", "bands": "fasce"}
_WORLDS = ("hist", "shrunk", "views", "regime")


class ResearchSection(tk.Frame, BackgroundJobMixin):
    def __init__(self, parent, library: PortfolioLibrary, **kw):
        super().__init__(parent, bg=theme.BG, **kw)
        self._bg_init()
        self.library = library
        self._lib_queue: queue.Queue = queue.Queue()
        self.service = ResearchService(
            library_get=lambda: dict(library.portfolios),
            library_add=lambda name, w: self._lib_queue.put((name, w)),
        )
        self.server = ResearchServer(self.service)
        try:
            self.url: Optional[str] = self.server.start()
        except OSError as e:
            self.url = None
            log.warning("[RESEARCH] dashboard server could not start: %s", e)
        self._destroyed = False
        self._runs: list[dict] = []
        self._selected: Optional[tuple[str, str]] = None
        self._seen_finished: set[tuple[str, str]] = set()

        self._build_ui()
        library.on_change(self._refresh_current_choices)
        self.after(300, self._startup)
        self.after(1500, self._tick)
        self.after(300, self._drain_library_queue)

    def destroy(self):
        self._destroyed = True
        self.mark_bg_destroyed()
        self.server.stop()
        super().destroy()

    # ══════════════════════════════════════════════════════════════════
    # UI
    # ══════════════════════════════════════════════════════════════════
    def _build_ui(self) -> None:
        pw = ttk.PanedWindow(self, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=theme.SPACE_L, pady=theme.SPACE_L)
        left = ScrollableFrame(pw, bg=theme.PANEL_BG, width=380)
        right = tk.Frame(pw, bg=theme.BG)
        pw.add(left, weight=0)
        pw.add(right, weight=1)
        self._build_form(left.inner)
        self._build_runs(right)
        self._build_ledger(right)

    # ── new run form ──────────────────────────────────────────────────
    def _heading(self, parent, text: str) -> None:
        ttk.Label(parent, text=text, style="Card.TLabel", font=(theme.FONT_FAMILY[0], 12, "bold")).pack(
            anchor="w", padx=theme.SPACE_L, pady=(theme.SPACE_L, theme.SPACE_S))

    def _field(self, parent, label: str, default: str = "", width: int = 18) -> tk.StringVar:
        row = tk.Frame(parent, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=2)
        FieldLabel(row, text=label).pack(anchor="w")
        var = tk.StringVar(value=default)
        ttk.Entry(row, textvariable=var, width=width).pack(fill="x")
        return var

    def _build_form(self, p) -> None:
        self._heading(p, "Nuova ricerca")
        self.kind_var = tk.StringVar(value="research")
        row = tk.Frame(p, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=(0, theme.SPACE_S))
        for val, lab in (("research", "Ricerca robusta"), ("bands", "Fasce di rendimento")):
            ttk.Radiobutton(row, text=lab, value=val, variable=self.kind_var, style="Card.TCheckbutton",
                            command=self._on_kind).pack(side="left", padx=(0, 10))
        self.v_name = self._field(p, "Nome della run (cartella in results/)", "ricerca")

        FieldLabel(p, text="Problema").pack(anchor="w", padx=theme.SPACE_L, pady=(theme.SPACE_M, 0))
        self.v_caps = self._field(p, "Tetti per asset (es. GOLD=15% BTOP50=15%)", "GOLD=15% BTOP50=15%")
        self.v_drop = self._field(p, "Escludi asset (spazio fra i ticker)", "")
        self.cur_var = tk.StringVar(value="")
        row = tk.Frame(p, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=2)
        FieldLabel(row, text="Portafoglio attuale (confronto e costo del cambio)").pack(anchor="w")
        self.cur_combo = ttk.Combobox(row, textvariable=self.cur_var, state="readonly")
        self.cur_combo.pack(fill="x")

        # research-only
        self.research_box = tk.Frame(p, bg=theme.PANEL_BG)
        self.research_box.pack(fill="x")
        rb = self.research_box
        self.v_start = self._field(rb, "Dati da (AAAA-MM, vuoto = tutto)", "")
        self.v_end = self._field(rb, "Dati fino a (AAAA-MM)", "")
        self.v_gammas = self._field(rb, "γ, avversione al rischio", "2 3 5")
        row = tk.Frame(rb, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=2)
        FieldLabel(row, text="Mondi").pack(anchor="w")
        self.world_vars = {}
        for w in _WORLDS:
            v = tk.BooleanVar(value=True)
            ttk.Checkbutton(row, text=w, variable=v, style="Card.TCheckbutton").pack(side="left", padx=(0, 8))
            self.world_vars[w] = v
        self.v_views = self._field(rb, "View (Sharpe per asset, es. GOLD=0.1)", "GOLD=0.1")
        self.v_hours = self._field(rb, "Ore massime", "8")
        self.v_conv = self._field(rb, "Stop quando i pesi sono noti entro (pp)", "0.5")
        self.v_pop = self._field(rb, "Popolazione × generazioni", "1500 12")
        self.v_nsim = self._field(rb, "Simulazioni: ricerca, finalisti", "2000 8000")
        self.fresh_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(rb, text="Ricomincia da zero se il nome esiste", variable=self.fresh_var,
                        style="Card.TCheckbutton").pack(anchor="w", padx=theme.SPACE_L, pady=2)

        # bands-only
        self.bands_box = tk.Frame(p, bg=theme.PANEL_BG)
        bb = self.bands_box
        self.v_band = self._field(bb, "Fasce di rendimento: da, a, passo (%)", "6 9 0.5")
        self.v_per = self._field(bb, "Proposte per fascia", "6")
        self.v_turn = self._field(bb, "Distanza minima tra proposte (%)", "30")
        self.risk_var = tk.StringVar(value="max_dd")
        row = tk.Frame(bb, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=2)
        FieldLabel(row, text="Rischio da minimizzare").pack(anchor="w")
        for val, lab in (("max_dd", "drawdown p98"), ("p5", "5% peggiore")):
            ttk.Radiobutton(row, text=lab, value=val, variable=self.risk_var,
                            style="Card.TCheckbutton").pack(side="left", padx=(0, 10))
        self.v_bsim = self._field(bb, "Simulazioni per portafoglio", "50000")

        self.awake_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(p, text="Tieni sveglio il Mac durante la run", variable=self.awake_var,
                        style="Card.TCheckbutton").pack(anchor="w", padx=theme.SPACE_L, pady=(theme.SPACE_M, 2))
        self.form_err = ErrorLabel(p, wraplength=330)
        self.form_err.pack(fill="x", padx=theme.SPACE_L)
        AccentButton(p, text="Avvia", command=self._launch).pack(fill="x", padx=theme.SPACE_L, pady=theme.SPACE_M)
        ttk.Label(p, style="Field.Card.TLabel", wraplength=330, justify="left",
                  text="La run è un processo separato: continua anche se chiudi l'app, e il "
                       "pannello la ritrova alla riapertura. Ferma = Ctrl-C, scrive comunque il report.").pack(
            anchor="w", padx=theme.SPACE_L, pady=(0, theme.SPACE_L))
        self._refresh_current_choices()

    def _on_kind(self) -> None:
        if self.kind_var.get() == "research":
            self.bands_box.pack_forget()
            self.research_box.pack(fill="x", after=self.cur_combo.master)
        else:
            self.research_box.pack_forget()
            self.bands_box.pack(fill="x", after=self.cur_combo.master)
        if self.v_name.get() in ("ricerca", "fasce"):
            self.v_name.set("ricerca" if self.kind_var.get() == "research" else "fasce")

    # ── runs list ─────────────────────────────────────────────────────
    def _build_runs(self, parent) -> None:
        card = tk.Frame(parent, bg=theme.PANEL_BG, highlightthickness=1, highlightbackground=theme.BORDER)
        card.pack(fill="both", expand=True, padx=(theme.SPACE_M, 0))
        head = tk.Frame(card, bg=theme.PANEL_BG)
        head.pack(fill="x", padx=theme.SPACE_L, pady=(theme.SPACE_M, theme.SPACE_S))
        ttk.Label(head, text="Ricerche", style="Card.TLabel",
                  font=(theme.FONT_FAMILY[0], 12, "bold")).pack(side="left")
        AccentButton(head, text="Apri la dashboard", command=lambda: self._open()).pack(side="right")

        cols = ("tipo", "stato", "progresso", "finestra", "attività")
        self.tree = ttk.Treeview(card, columns=cols, show="tree headings", height=7, selectmode="browse")
        self.tree.heading("#0", text="NOME")
        self.tree.column("#0", width=170)
        for c, w in zip(cols, (110, 90, 170, 140, 90)):
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="x", padx=theme.SPACE_L)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", lambda e: self._open_selected())

        btns = tk.Frame(card, bg=theme.PANEL_BG)
        btns.pack(fill="x", padx=theme.SPACE_L, pady=theme.SPACE_S)
        self.btn_view = StyledButton(btns, text="Vedi nella dashboard", command=self._open_selected)
        self.btn_stop = StyledButton(btns, text="Ferma", command=self._stop_selected)
        self.btn_resume = StyledButton(btns, text="Riprendi", command=self._resume_selected)
        self.btn_report = StyledButton(btns, text="Apri report.md", command=self._open_report)
        for b in (self.btn_view, self.btn_stop, self.btn_resume, self.btn_report):
            b.pack(side="left", padx=(0, theme.SPACE_S))
        self.run_msg = ErrorLabel(btns)
        self.run_msg.pack(side="left", padx=theme.SPACE_M)

        FieldLabel(card, text="Log della run selezionata").pack(anchor="w", padx=theme.SPACE_L)
        self.log_text = tk.Text(card, height=12, bg=theme.BG, fg=theme.TEXT, relief="flat",
                                font=theme.FONT_MONO_REG, wrap="none", highlightthickness=0)
        self.log_text.pack(fill="both", expand=True, padx=theme.SPACE_L, pady=(2, theme.SPACE_L))
        self.log_text.configure(state="disabled")

    # ── ledger card ───────────────────────────────────────────────────
    def _build_ledger(self, parent) -> None:
        card = tk.Frame(parent, bg=theme.PANEL_BG, highlightthickness=1, highlightbackground=theme.BORDER)
        card.pack(fill="x", padx=(theme.SPACE_M, 0), pady=(theme.SPACE_M, 0))
        head = tk.Frame(card, bg=theme.PANEL_BG)
        head.pack(fill="x", padx=theme.SPACE_L, pady=(theme.SPACE_M, 0))
        ttk.Label(head, text="Registro dei risultati", style="Card.TLabel",
                  font=(theme.FONT_FAMILY[0], 12, "bold")).pack(side="left")
        ttk.Label(head, text="results/ledger.json", style="Field.Card.TLabel").pack(side="left", padx=theme.SPACE_M)

        self.ledger_var = tk.StringVar(value="…")
        ttk.Label(card, textvariable=self.ledger_var, style="Card.TLabel", justify="left", wraplength=760).pack(
            anchor="w", padx=theme.SPACE_L, pady=(theme.SPACE_S, 0))
        self.protocol_var = tk.StringVar(value="")
        ttk.Label(card, textvariable=self.protocol_var, style="Field.Card.TLabel", justify="left",
                  wraplength=760).pack(anchor="w", padx=theme.SPACE_L, pady=(2, 0))

        row = tk.Frame(card, bg=theme.PANEL_BG)
        row.pack(fill="x", padx=theme.SPACE_L, pady=theme.SPACE_M)
        FieldLabel(row, text="Portafoglio attuale").pack(side="left")
        self.ledger_cur = tk.StringVar(value="")
        self.ledger_cur_combo = ttk.Combobox(row, textvariable=self.ledger_cur, state="readonly", width=26)
        self.ledger_cur_combo.pack(side="left", padx=theme.SPACE_S)
        self.ledger_cur_combo.bind("<<ComboboxSelected>>", self._on_set_current)
        self.btn_verify = StyledButton(row, text="Raccogli e verifica", command=self._verify)
        self.btn_verify.pack(side="right")
        self.progress = ttk.Progressbar(card, mode="determinate", maximum=1.0)
        self.progress.pack(fill="x", padx=theme.SPACE_L, pady=(0, theme.SPACE_M))

    # ══════════════════════════════════════════════════════════════════
    # Behaviour
    # ══════════════════════════════════════════════════════════════════
    def _alive(self) -> bool:
        if self._destroyed:
            return False
        try:
            return bool(self.winfo_exists())
        except tk.TclError:
            return False

    def _startup(self) -> None:
        """Register whatever finished while the app was closed, then verify it."""
        if not self._alive():
            return
        try:
            self.service.harvest()
        except Exception as e:  # noqa: BLE001 — shown, not fatal
            log.error("[RESEARCH] harvest failed: %s", e, exc_info=True)
        self._refresh_runs()
        self._refresh_ledger()
        if self.service.pending_count():
            self._verify(harvest=False)

    def _tick(self) -> None:
        if not self._alive():
            return
        try:
            self._refresh_runs()
            if not self.is_running:
                self._refresh_ledger()
        except Exception as e:  # noqa: BLE001
            log.error("[RESEARCH] refresh failed: %s", e, exc_info=True)
        self.after(2000, self._tick)

    def _drain_library_queue(self) -> None:
        """Library writes requested by the dashboard happen here, on the Tk
        thread, because the library notifies Tk widgets on change."""
        if not self._alive():
            return
        try:
            while True:
                name, w = self._lib_queue.get_nowait()
                self.library.add(name, w)
                log.info("[RESEARCH] saved %s to the library from the dashboard", name)
        except queue.Empty:
            pass
        self.after(300, self._drain_library_queue)

    def _refresh_current_choices(self) -> None:
        names = sorted(self.library.names())
        self.cur_combo["values"] = [""] + names
        if hasattr(self, "ledger_cur_combo"):
            self.ledger_cur_combo["values"] = [""] + names
        if not self.cur_var.get() and "real_love_corr" in names:
            self.cur_var.set("real_love_corr")

    # ── runs ──────────────────────────────────────────────────────────
    def _refresh_runs(self) -> None:
        runs = runinfo.list_runs(self.service.results_dir)
        newly_finished = False
        for r in runs:
            key = (r["kind"], r["name"])
            if r["state"] != "running" and key not in self._seen_finished:
                if self._runs:            # finished since the panel opened
                    newly_finished = any((o["kind"], o["name"]) == key and o["state"] == "running"
                                         for o in self._runs)
                self._seen_finished.add(key)
            elif r["state"] == "running":
                self._seen_finished.discard(key)
        self._runs = runs
        have = set(self.tree.get_children())
        want = []
        for r in runs:
            iid = f"{r['kind']}/{r['name']}"
            want.append(iid)
            if r["kind"] == "research":
                prog = f"{r.get('iterations', 0)} iterazioni"
                if r.get("se"):
                    prog += f" · ±{r['se'] * 100:.2f} pp"
            else:
                prog = f"{r.get('proposals', 0)} proposte"
            if r["state"] == "running" and r.get("status"):
                prog = r["status"] if r["kind"] == "bands" else prog
            vals = (_KIND_IT[r["kind"]], _STATE_IT.get(r["state"], r["state"]), prog,
                    " → ".join(r.get("window") or []), _ago(r.get("activity")))
            if iid in have:
                self.tree.item(iid, text=r["name"], values=vals)
            else:
                self.tree.insert("", "end", iid=iid, text=r["name"], values=vals)
        for iid in have - set(want):
            self.tree.delete(iid)
        for i, iid in enumerate(want):
            self.tree.move(iid, "", i)
        if self._selected:
            self._show_log()
        self._update_buttons()
        if newly_finished:
            self._verify()

    def _on_select(self, _e=None) -> None:
        sel = self.tree.selection()
        self._selected = tuple(sel[0].split("/", 1)) if sel else None
        self.run_msg.clear()
        self._show_log()
        self._update_buttons()

    def _sel_run(self) -> Optional[dict]:
        if not self._selected:
            return None
        return next((r for r in self._runs if (r["kind"], r["name"]) == self._selected), None)

    def _update_buttons(self) -> None:
        r = self._sel_run()
        running = bool(r and r["state"] == "running")
        self.btn_stop.state(["!disabled"] if running else ["disabled"])
        self.btn_resume.state(["!disabled"] if r and r["kind"] == "research" and not running else ["disabled"])
        for b in (self.btn_view, self.btn_report):
            b.state(["!disabled"] if r else ["disabled"])

    def _show_log(self) -> None:
        r = self._sel_run()
        if not r:
            return
        d = os.path.join(self.service.results_dir, r["kind"], r["name"])
        name = "research.log" if r["kind"] == "research" else "band_search.log"
        lines = runinfo.tail(os.path.join(d, name), 200) or runinfo.tail(
            os.path.join(d, research_runs.CONSOLE_LOG), 200)
        text = "\n".join(lines)
        if text == getattr(self, "_log_shown", None):
            return
        self._log_shown = text
        at_end = self.log_text.yview()[1] > 0.98
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("end", text)
        self.log_text.configure(state="disabled")
        if at_end:
            self.log_text.see("end")

    def _open(self, fragment: str = "") -> None:
        if not self.url:
            self.run_msg.show("Il server della dashboard non è partito (vedi il log).")
            return
        webbrowser.open(self.url + fragment)

    def _open_selected(self) -> None:
        if self._selected:
            self._open(f"#runs/{self._selected[0]}/{self._selected[1]}")

    def _open_report(self) -> None:
        if self._selected:
            p = os.path.join(self.service.results_dir, *self._selected, "report.md")
            if os.path.exists(p):
                webbrowser.open("file://" + p)
            else:
                self.run_msg.show("Nessun report.md ancora.")

    def _stop_selected(self) -> None:
        if self._selected and research_runs.stop_run(*self._selected, results_dir=self.service.results_dir):
            self.run_msg.show("Stop inviato: la run scrive il report e si ferma.")
        self._refresh_runs()

    def _resume_selected(self) -> None:
        if not self._selected:
            return
        try:
            research_runs.resume_run(self._selected[1], keep_awake=self.awake_var.get(),
                                     results_dir=self.service.results_dir)
            self.run_msg.show("Ripresa.")
        except (RuntimeError, OSError, ValueError) as e:
            self.run_msg.show(str(e))
        self.after(800, self._refresh_runs)

    def _launch(self) -> None:
        self.form_err.clear()
        try:
            req = self._request()
            research_runs.start_run(req, results_dir=self.service.results_dir)
        except (ValueError, RuntimeError, OSError) as e:
            self.form_err.show(str(e))
            return
        self._selected = (req.kind, req.name)
        self.after(1200, self._after_launch)

    def _after_launch(self) -> None:
        self._refresh_runs()
        iid = "/".join(self._selected) if self._selected else None
        if iid and self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.see(iid)

    def _request(self) -> research_runs.RunRequest:
        P = research_runs
        kind = self.kind_var.get()
        req = P.RunRequest(kind=kind, name=self.v_name.get().strip(),
                           caps=P.parse_assignments(self.v_caps.get()),
                           drop=self.v_drop.get().upper().split(),
                           current=self.cur_var.get() or None, keep_awake=self.awake_var.get())
        if kind == "research":
            pop = P.parse_numbers(self.v_pop.get())
            nsim = P.parse_numbers(self.v_nsim.get())
            if len(pop) != 2 or len(nsim) != 2:
                raise ValueError("Popolazione × generazioni e simulazioni vogliono due numeri ciascuno")
            worlds = [w for w, v in self.world_vars.items() if v.get()]
            if not worlds:
                raise ValueError("Scegli almeno un mondo")
            req.date_start = self.v_start.get().strip() or None
            req.date_end = self.v_end.get().strip() or None
            req.gammas = P.parse_numbers(self.v_gammas.get())
            req.worlds = worlds
            req.views = P.parse_assignments(self.v_views.get())
            req.hours = float(self.v_hours.get())
            req.converge_tol = float(self.v_conv.get()) / 100
            req.population, req.generations = int(pop[0]), int(pop[1])
            req.n_sim, req.n_sim_final = int(nsim[0]), int(nsim[1])
            req.fresh = self.fresh_var.get()
        else:
            band = P.parse_numbers(self.v_band.get())
            if len(band) != 3:
                raise ValueError("Fasce: tre numeri (da, a, passo) in %")
            req.band_min, req.band_max, req.band_step = (x / 100 for x in band)
            req.per_band = int(self.v_per.get())
            req.min_turnover = float(self.v_turn.get()) / 100
            req.risk = self.risk_var.get()
            req.band_n_sim = int(float(self.v_bsim.get()))
        P.build_command(req)          # validates the name
        return req

    # ── ledger ────────────────────────────────────────────────────────
    def _refresh_ledger(self) -> None:
        st = self.service.state()
        c = st["counts"]
        p = st["protocol"]
        self.ledger_var.set(
            f"{c['discovered']} portafogli scoperti · {c['verified']} verificati sui dati attuali · "
            f"{c['pending']} da verificare" + (f" · {c['stale']} da ri-verificare" if c['stale'] else "")
            + (f" · {c['outside']} fuori universo" if c['outside'] else ""))
        self.protocol_var.set(
            f"Protocollo comune: {p['n_sim']:,} simulazioni, ".replace(",", ".", 1)
            + f"{p['n_histories']} storie ricampionate, "
            f"γ {', '.join(f'{g:g}' for g in p['gammas'])}, mondi {', '.join(p['worlds'])}, seed fisso "
            f"{p['seed']} · dati {st['data']['window'][0]} → {st['data']['window'][1]} "
            f"({st['data']['months']} mesi, hash {st['data']['data_hash'][:8]})")
        if self.ledger_cur.get() != (st["current"] or ""):
            self.ledger_cur.set(st["current"] or "")

    def _on_set_current(self, _e=None) -> None:
        self.service.action({"type": "set_current", "name": self.ledger_cur.get() or None})
        self._refresh_ledger()

    def _verify(self, harvest: bool = True) -> None:
        if self.is_running:
            return
        if harvest:
            self.service.harvest()
        if not self.service.pending_count():
            self._refresh_ledger()
            return
        self.btn_verify.state(["disabled"])
        self.progress["value"] = 0

        def on_message(msg):
            if msg[0] == "progress":
                self.progress["value"] = msg[1] / max(1, msg[2])
                self.ledger_var.set(f"Verifica in corso: {msg[1]} di {msg[2]} portafogli…")

        def finish():
            self.btn_verify.state(["!disabled"])
            self.progress["value"] = 0
            self._refresh_ledger()

        def on_error(exc):
            finish()
            self.ledger_var.set(f"Verifica fallita: {exc}")

        self.start_job(self.service.verify, on_message=on_message, on_done=finish, on_error=on_error)


def _ago(ts) -> str:
    import time
    if not ts:
        return "–"
    sec = time.time() - ts
    if sec < 60:
        return "ora"
    if sec < 3600:
        return f"{sec / 60:.0f} min fa"
    if sec < 86400:
        return f"{sec / 3600:.0f} h fa"
    return f"{sec / 86400:.0f} g fa"
