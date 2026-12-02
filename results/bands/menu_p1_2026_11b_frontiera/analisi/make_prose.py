"""Writes prose.json: every number in the text is computed from ../menu.json and the earlier menus;
the judgements (names, picks, per-group intros, conclusions) are in judgements.json."""
import json, os
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(SCR)
BANDS = os.path.dirname(RUN)
M = json.load(open(os.environ.get("MENU_JSON", f"{RUN}/menu.json")))
rows, cur, K = M["rows"], M["current"], M["injection"]
CTX = json.load(open(f"{SCR}/context_prose.json"))
WHY = json.load(open(f"{SCR}/asset_why.json"))
J = json.load(open(os.environ.get("MENU_JUDG", f"{SCR}/judgements.json")))
f = lambda x, d=1, s=False: (f"{x * 100:+.{d}f}" if s else f"{x * 100:.{d}f}").replace(".", ",").replace("-", "−")
n = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
eff = [r for r in rows if not r.get("dominated_by")]
main = [r for r in eff if r["kind"] == "menu"]
low = [r for r in eff if r["kind"] == "oro5"]
buy = [r for r in eff if r["kind"] == "acquisti"]
menu = main + low
dom_main = [r for r in rows if r["kind"] == "menu" and r.get("dominated_by")]
inb = lambda rs, lo: [r for r in rs if abs(r["band"][0] - lo) < 1e-9]
g = lambda lo, k: np.mean([r[k] for r in inb(main, lo)])
disp = lambda i: (f"{i[1:].split('-')[0].replace('.', ',')}-b{i.split('-')[1]}" if i.startswith("b") else i.replace(".", ","))
link = lambda i: f'<a href="#p-{i.replace(".", "-")}">{disp(i)}</a>'
bands = sorted({r["band"][0] for r in main})
near = [r for r in main if 0.075 <= r["ret_p50"] < 0.0825]

# ── frontier: what one more effective source costs in tail risk, band by band ─────
slopes, spans = [], []
for b in bands:
    fr = sorted(inb(main, b), key=lambda r: r["n_src"])
    if len(fr) > 1:
        spans.append((b, fr[0], fr[-1]))
        slopes.append((fr[0]["ret_p1"] - fr[-1]["ret_p1"]) / (fr[-1]["n_src"] - fr[0]["n_src"]))
cost5 = [max(r["ret_p1"] for r in inb(main, b)) - min(r["ret_p1"] for r in inb(main, b) if (r["level"] or 0) >= 5)
         for b in bands if any((r["level"] or 0) >= 5 for r in inb(main, b))]
free_beaten = sorted({r["band"][0] for r in dom_main
                      if any(o["n_src"] > r["n_src"] for o in rows if o["id"] in r["dominated_by"])})

# ── gold ─────────────────────────────────────────────────────────────────────
gl = [(b, max(inb(main, b), key=lambda r: r["ret_p1"]), (max(inb(low, b), key=lambda r: r["ret_p1"]) if inb(low, b) else None))
      for b in bands]
gold_drop_main = [r["ret_p1"] - r["gold_p1"] for r in main]
gold_drop_cur = cur["ret_p1"] - cur["gold_p1"]
gold_tbl = ("<table class=\"menu\" style=\"max-width:36rem\"><thead><tr><th>Fascia</th><th>Oro fino al 10%</th>"
            "<th>Oro fino al 5%</th><th>Oro al 10% che rende solo l'inflazione</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{f(b, 2)}%</td><td>{f(m['ret_p1'], 2, True)}%</td>"
                      f"<td>{f(l['ret_p1'], 2, True) + '%' if l else '–'}</td><td>{f(max(r['gold_p1'] for r in inb(main, b)), 2, True)}%</td></tr>"
                      for b, m, l in gl) + "</tbody></table>")
d10_5 = [m["ret_p1"] - l["ret_p1"] for _, m, l in gl if l]
infl_lead = [max(r["gold_p1"] for r in inb(main, b)) - l["gold_p1"] for b, _, l in gl if l]
gold_at_cap = sum(r["gold"] >= 0.095 for r in main)
q_wins = [l for l in low if l["Q"] > max(r["Q"] for r in inb(main, l["band"][0]))]

# ── buy-only ───────────────────────────────────────────────────────────────
rb = max([r for r in buy if r["ret_p50"] >= cur["ret_p50"] - 0.004], key=lambda r: r["ret_p1"])
menu_easy = sorted(menu, key=lambda r: r["sell"][str(K)])[:5]

stats = [
    (f"{f(cur['ret_p1'])}%", f"è il rendimento annuo a 10 anni del portafoglio attuale nell'1% dei casi peggiori; nel menu, "
     f"tra il 7,5 e l'8,25% di rendimento, si sta tra {f(max(r['ret_p1'] for r in near))}% e {f(min(r['ret_p1'] for r in near))}%."),
    (f"{f(rb['ret_p1'])}%",
     f"il miglior caso 1% peggiore raggiungibile senza vendere nulla, investendo {n(K * 100, 0)} € ogni 100 di portafoglio, "
     f"con un rendimento mediano del {f(rb['ret_p50'])}% ({disp(rb['id'])}); oggi è {f(cur['ret_p1'])}% con il {f(cur['ret_p50'])}%."),
    (f"{len(free_beaten)} fasce su {len(bands)}",
     f"quelle in cui il portafoglio più diversificato è anche il meno rischioso: fino a circa 4,5 fonti di rendimento effettive la "
     f"diversificazione è quasi gratis. Arrivare a 5 costa {f(min(cost5))}–{f(max(cost5))} punti di caso 1% peggiore."),
    (f"+{f(g(bands[-1], 'shrunk_p50') - g(bands[0], 'shrunk_p50'))} punti",
     f"è quanto sale il rendimento dal gruppo più prudente a quello più ambizioso se nessun asset ripete il vantaggio del 1999–2026; "
     f"nei dati storici sale di {f(g(bands[-1], 'ret_p50') - g(bands[0], 'ret_p50'))} punti."),
]

fr_sec = dict(h="La frontiera tra rischio e diversificazione", anchor="frontiera", frontier=True, ps=[
    f"Il vecchio indicatore del motore, il numero effettivo di classi (l'esponenziale dell'entropia di Shannon dei pesi per tipo di fondo), dà al portafoglio attuale {n(cur['ent'])}: sembra diversificatissimo. Ma conta momentum, value, emergenti, Pacifico, consumi di base ed equal weight come sei classi diverse, mentre sono per la gran parte la stessa cosa: utili aziendali, con un'inclinazione diversa.",
    "Per questo ogni fondo è scomposto nelle fonti economiche da cui viene il suo rendimento: utili aziendali, premio value, premio momentum, premio difensivo (bassa volatilità e flussi stabili), affitti, durata (il premio a termine dei titoli di Stato), oro, trend. Un ETF value è per tre quarti mercato azionario e per un quarto premio value; l'immobiliare è metà azioni e metà affitti. Le esposizioni sono pesate per la volatilità, perché a decidere come si muove il portafoglio è il rischio, non il capitale: il 30% in titoli di Stato pesa come un 7% di azioni. L'entropia di queste esposizioni dà le <b>fonti di rendimento effettive</b>, da 1 a 8. Una seconda misura dello stesso tipo conta i <b>regimi coperti</b>, da 1 a 4: quanti dei quattro scenari crescita × inflazione hanno nel portafoglio qualcosa che guadagna.",
    f"Questa volta la diversificazione non è solo un voto: è un asse della ricerca. In ogni fascia di un quarto di punto il motore ha cercato il portafoglio meno rischioso senza vincoli, poi il meno rischioso con almeno 3,5, 4, 4,5 e 5 fonti effettive. Ne esce, fascia per fascia, la frontiera di Pareto: nessun portafoglio della frontiera può avere più fonti senza un caso peggiore più basso, né un caso peggiore più alto senza meno fonti. I portafogli battuti su entrambe le misure da un altro con rendimento almeno uguale sono stati tolti dal menu ({len(dom_main)} su {len(dom_main) + len(main)}).",
    J["frontier_judgement"],
    f"Il portafoglio attuale ha {n(cur['n_src'])} fonti effettive e copre {n(cur['n_reg'])} regimi su 4; i portafogli del menu stanno tra {n(min(r['n_src'] for r in main))} e {n(max(r['n_src'] for r in main))} fonti. In ogni scheda trovi entrambe le misure; la tabella dei giudizi per asset, in fondo, riporta la scomposizione di ogni fondo."])

gold_sec = dict(h="Quanto pesa l'oro", anchor="oro", ps=[
    f"L'oro resta vicino al limite del 10% in {gold_at_cap} portafogli su {len(main)}: il criterio del decennio peggiore lo chiede sempre, perché nel 1999–2026 l'oro è salito proprio negli anni peggiori per le azioni. Il campione però parte al minimo di vent'anni dell'oro e lo vede rendere il {f(M['gold_hist_geo'])}% l'anno, molto più di quanto la sua storia secolare e l'assenza di flussi di cassa giustifichino. Nel primo menu, con l'oro fino al 15%, il miglior caso peggiore era più alto di 0,4–1,1 punti.",
    f"La tabella confronta, per ogni fascia, il miglior caso 1% peggiore con l'oro fino al 10% e fino al 5%, sugli stessi 50.000 decenni simulati. Scendere al 5% costa {f(min(d10_5))}–{f(max(d10_5))} punti. L'ultima colonna rifà la simulazione con l'oro che rende solo l'inflazione, il {f(M['gold_infl'], 0)}% l'anno, lasciando com'è il suo comportamento nelle crisi.",
    gold_tbl,
    f"In quel mondo il caso peggiore dei portafogli con l'oro al 10% scende di {f(min(gold_drop_main))}–{f(max(gold_drop_main))} punti (per il portafoglio attuale di {f(gold_drop_cur)}). È una parte importante del contributo dell'oro, ma non tutta: anche così i portafogli con il 10% restano davanti alle versioni con il 5% in {sum(x > 0 for x in infl_lead)} fasce su {len(infl_lead)}. Quindi dipende da che cosa temi. Se temi un oro che per dieci anni rende solo l'inflazione, un 10% è ancora difendibile. Se temi un oro che smette di salire nelle crisi, la protezione è sovrastimata e va cercata nei titoli di Stato e nel trend following: le versioni con la «b» sono la strada.",
    "Il punteggio sui fondamentali ha una componente «poco oro», che vale 100 senza oro e 0 con l'oro al 10%, con peso del 10%: a parità di rendimento e di rischio, il 5% di oro vale 5 punti sul 10%."
    + (f" In {len(q_wins)} fasce su {len(bands)} la versione con poco oro supera nel punteggio tutti i portafogli della frontiera, sempre al prezzo di un caso peggiore più basso." if q_wins else "")])

buy_sec = dict(h="Senza vendere nulla", anchor="solo-acquisti", buy=True, ps=[
    "Hai detto che tendenzialmente compri e basta, e che la nuova liquidità vale circa metà del portafoglio. Allora, per non vendere nulla, ogni posizione di oggi deve restare almeno ai due terzi del suo peso attuale: l'immobiliare almeno al 7%, i consumi di base all'8%, il momentum al 9,7% e così via. Resta libero un terzo del portafoglio, quello che compri con i soldi nuovi.",
    f"Ho chiesto al motore la stessa frontiera del menu con questi pesi minimi. I rendimenti mediani raggiungibili vanno dal {f(min(r['ret_p50'] for r in buy))} all'{f(max(r['ret_p50'] for r in buy))}%: con due terzi del portafoglio già decisi non si va oltre. Ogni scheda dice cosa comprare per ogni 100 € di portafoglio attuale.",
    J["buy_judgement"],
    f"Tra i portafogli del menu, quelli che richiedono meno vendite con la tua liquidità sono {', '.join(link(r['id']) + ' (' + str(round(r['sell'][str(K)] * 100)) + '%)' for r in menu_easy)}. La colonna «Da vendere» in ogni tabella del menu lo dice per tutti."])

P = dict(
    title="Menu portafogli 6–9%",
    eyebrow="Analisi di portafoglio · dati da gennaio 1999 a giugno 2026, contesto a fine novembre 2026",
    h1=J["h1"],
    dek="Fasce da un quarto di punto, la frontiera tra caso 1% peggiore e fonti di rendimento in ogni fascia, oro al massimo al 10% e i portafogli raggiungibili solo comprando.",
    lead=J["lead"],
    stats=stats,
    tier_hi=J["tier_hi"], tier_lo=J["tier_lo"],
    label_ids=J["label_ids"],
    shortlist=J["shortlist"],
    fig_title="Più rendimento si paga con un decennio peggiore più duro",
    fig_sub="Ogni punto è un portafoglio: in verticale il rendimento annuo mediano a 10 anni, in orizzontale quello nell'1% dei casi peggiori, su 50.000 decenni simulati dalla storia 1999–2026.",
    fig_note=f"Più a destra = meno rischio. Il colore è il punteggio sui fondamentali (alto da {J['tier_hi']} in su, medio da {J['tier_lo']} a {J['tier_hi']}, basso sotto {J['tier_lo']}); i cerchi vuoti sono i portafogli raggiungibili senza vendere; i punti portano alla scheda. Fonte: motore bootstrap del progetto, ricerca a frontiera del 26 novembre 2026.",
    fr_title="Fino a 4,5 fonti la diversificazione è quasi gratis, poi si paga",
    fr_sub="Una linea per fascia di rendimento: ogni punto è il portafoglio meno rischioso con almeno quel numero di fonti di rendimento effettive. In verticale il CAGR a 10 anni nell'1% dei casi peggiori.",
    fr_note="Più a destra = più diversificato; più in alto = meno rischio. A destra di ogni linea la fascia di rendimento mediano. Il colore è il punteggio sui fondamentali. Fonte: motore bootstrap del progetto, ricerca a frontiera del 26 novembre 2026.",
    sections_before=[CTX["context"], dict(h="Come leggere i numeri", ps=[
        "Il <b>rendimento mediano</b> è il rendimento annuo composto a 10 anni superato da metà dei decenni simulati. Ogni decennio è costruito incollando a caso blocchi di 12 mesi della storia vera, da gennaio 1999 a giugno 2026, in euro, al netto dei costi dei fondi, con ribilanciamento mensile e senza tasse.",
        "Il <b>caso 1% peggiore</b> è il rendimento annuo che solo un decennio simulato su cento fa peggio: è la misura di rischio che hai chiesto, e quella che il motore ha ottimizzato in ogni fascia. La colonna accanto lo rifà con l'<b>oro che rende solo l'inflazione</b>: stessi decenni, stesse crisi, ma senza la corsa dell'oro del campione.",
        "Le colonne <b>2000–03</b>, <b>2008</b> e <b>2022</b> sono le perdite massime che ogni portafoglio avrebbe subito negli episodi veri: lo scoppio della bolla tecnologica, la crisi finanziaria, lo shock di inflazione e tassi. <b>Senza vantaggi storici</b> è il rendimento mediano rifatto dando a tutti gli asset lo stesso rapporto tra rendimento e rischio: quello che resta se i vincitori del 1999–2026 non si ripetono.",
        f"<b>Da vendere</b> è la quota del portafoglio attuale da vendere per arrivare al portafoglio indicato, se aggiungi liquidità pari a {n(K, 1)} volte il suo valore e compri il resto. Zero vuol dire che basta comprare.",
        "La ricerca è un'ottimizzazione su 15 asset con 50.000 decenni per candidato: trova portafogli vicini all'ottimo, non l'ottimo esatto. Due ricerche diverse nella stessa fascia possono differire di due o tre decimi nel caso 1% peggiore, ed è anche per questo che a volte il punto con più fonti risulta meno rischioso di quello senza vincoli. Differenze di quell'ordine vanno lette come pareggi: lì decidono la diversificazione e il punteggio qualitativo."]), fr_sec],
    current_note=J["current_note"],
    sections_mid=[x for x in [buy_sec] if x],
    menu_intro=[
        "Il menu è diviso per punto percentuale, e ogni punto in quattro fasce da un quarto di punto: così i rendimenti mediani salgono a gradini, invece di ammassarsi sul bordo basso di fasce larghe. In ogni fascia ci sono i punti della frontiera con l'oro fino al 10%, dal meno rischioso al più diversificato (l'etichetta «fonti ≥» dice il vincolo con cui è stato trovato), e l'alternativa migliore con l'oro fino al 5% (sigla con la «b»). Sotto ogni tabella, una scheda per portafoglio con composizione, giudizio, punteggi parziali e quanto andrebbe venduto per arrivarci.",
        "La barra sopra la composizione divide il portafoglio in tre blocchi: azioni in blu, immobiliare in arancio, diversificatori (titoli di Stato, oro, trend following) in verde. Le posizioni sotto il 2% sono elencate in fondo alla composizione, con un decimale. Limiti della ricerca: al massimo 30% per asset, 10% per l'oro, 15% per il trend following."],
    pp_intro=J["pp_intro"],
    sections_after=[gold_sec, dict(h="Con la nuova liquidità", injection=True, ps=[
        "Con un versamento importante non serve vendere tutto ciò che non è nel nuovo portafoglio: basta comprare ciò che manca. Se la nuova liquidità vale k volte il portafoglio attuale, la quota da vendere è la somma, asset per asset, di quanto il peso attuale supera il peso obiettivo moltiplicato per (1 + k). Ogni vendita evitata è una plusvalenza non realizzata, cioè il 26% di tasse rimandato.",
        "La tabella lo calcola per i portafogli citati nelle conclusioni, per tre livelli di liquidità, e dice quanta ne servirebbe per non vendere nulla. «Mai» vuol dire che il portafoglio esclude un asset che hai oggi. Una nota fiscale: le plusvalenze degli ETF non possono assorbire minusvalenze, mentre le minusvalenze degli ETF si compensano con le plusvalenze da ETC come l'oro fisico. Se qualche posizione è in perdita, conviene partire da lì."]),
        dict(h="Le versioni semplificate", clean=True, ps=[
            "Le proposte del motore contengono spesso frazioni dell'1–2%. Per i portafogli citati nelle conclusioni ho tolto le posizioni sotto il 3%, ridistribuito il peso senza superare i limiti e arrotondato all'unità, poi rimisurato tutto con le stesse simulazioni. Quando togliere le posizioni sotto il 3% cambia il portafoglio (succede se gli altri asset sono già al limite e il peso liberato può andare solo sui titoli di Stato), tolgo solo quelle sotto il 2 o l'1%: è il caso di 8,0-1.",
            "Per i portafogli raggiungibili solo comprando la semplificazione riguarda gli acquisti: tolgo quelli sotto i 50 centesimi ogni 100 € e ne sposto i soldi sugli altri, senza superare i limiti. Le posizioni che hai già restano tutte. Le differenze sono minime: i decimali delle proposte non contano."]),
        dict(h="Come è costruito il punteggio", assets=True, ps=[
            "Il punteggio va da 0 a 100 ed è la media pesata di sette componenti, calcolate dai pesi del portafoglio e da un giudizio esplicito su ciascun asset, riportato nella tabella sotto. Ogni giudizio è discutibile e si può cambiare: le formule restano le stesse.",
            "<b>Premi con fondamento (16%)</b>: media pesata, su una scala da 1 a 5, di quanto è solida la ragione economica per cui l'asset dovrebbe rendere. Alto per l'azionario, che è pagato dagli utili; medio per fattori, immobiliare, titoli di Stato e trend, premi documentati ma più piccoli o più fragili; basso per l'oro, che non ha flussi di cassa.",
            "<b>Cicli economici (22%)</b>: ogni asset ha un voto da −2 a +2 in ciascuno dei quattro regimi crescita × inflazione (crescita con inflazione in calo, reflazione, recessione deflattiva, stagflazione), dalla letteratura sui premi al rischio (Ilmanen, <i>Expected Returns</i>, 2011; Neville e coautori, 2021, sulle strategie nelle fasi inflazionistiche). Il punteggio premia la distanza ridotta tra regime migliore e peggiore (40%), la tenuta nel peggiore (25%) e il numero di regimi coperti (35%): da 3 o meno vale 0, con 4 vale 100.",
            "<b>Valutazioni di partenza (16%)</b>: voto da 1 a 5 sul prezzo di oggi di ciascun asset alla luce del ciclo descritto sopra. Basso per S&amp;P 500, momentum e oro; alto per titoli di Stato, ex-USA, value ed equal weight.",
            "<b>Diversificazione (18%)</b>: per metà il numero di fonti di rendimento effettive (2,5 o meno vale 0, 5 vale 100); per un quarto la quota stimata nelle mega-cap legate all'AI, ricostruita a grandi linee dalla composizione di ciascun indice; per un quarto i pesi di nicchia molto sopra il loro peso nel mercato mondiale (Pacifico oltre l'8%, consumi di base e immobiliare oltre il 10%, emergenti oltre il 15%).",
            "<b>Dipendenza dalla storia (9%)</b>: differenza tra rendimento mediano storico e rendimento senza vantaggi storici. Un punto o meno vale 100, ogni punto in più ne toglie 35. <b>Costi e semplicità (9%)</b>: TER medio reale (per il trend following il replicatore costa 0,75%) e numero di posizioni oltre sei, con una penalità per quelle sotto il 3%.",
            "<b>Poco oro (10%)</b>: 100 senza oro, 0 con l'oro al limite del 10%, in linea retta. È il contrappeso esplicito al fatto che la ricerca premia l'oro per la sua corsa nel campione. Rispetto al primo menu sono cambiati i pesi: premi e valutazioni scendono dal 20 al 16%, i cicli dal 25 al 22%, la diversificazione sale dal 15 al 18%, storia e costi scendono al 9%."])],
    close=[c if c != "GOLD_CLOSE" else
           f"Sull'oro: limitarlo al 10% è costato 0,4–1,1 punti di caso peggiore rispetto al 15% del primo menu, e scendere al 5% ne costa altri {f(min(d10_5))}–{f(max(d10_5))}. Se l'oro rendesse solo l'inflazione, i portafogli con il 10% perderebbero {f(min(gold_drop_main))}–{f(max(gold_drop_main))} punti ma resterebbero davanti a quelli con il 5% in {sum(x > 0 for x in infl_lead)} fasce su {len(infl_lead)}: la sua utilità nelle crisi regge anche senza la corsa del campione. A parità di rendimento e rischio, il punteggio ora preferisce chi ne ha meno."
           for c in J["close"]],
    disclaimer="Non sono un consulente finanziario abilitato, e questa non è una raccomandazione personalizzata: è l'uscita del tuo motore di simulazione più un'analisi ragionata. Le simulazioni ricampionano un solo periodo storico (1999–2026, 330 mesi), in euro, senza tasse né costi di ribilanciamento. I giudizi qualitativi sono opinioni esplicite, aggiornate a fine novembre 2026, da discutere prima di usarli.",
    sources=[
        ["Bloomberg, «Tech Selloff Rolls On as AI Worries Lift Bonds», 24 novembre 2026", "https://www.bloomberg.com/news/articles/2026-11-24/asian-stocks-to-slide-as-ai-trade-doubts-resurface-markets-wrap"],
        ["CNN, «AI stocks bounce back after $2.5 trillion wipeout», 5 novembre 2026", "https://www.cnn.com/2026/11/05/markets/asian-markets-us-rout-ai-investment-intl-hnk"],
        ["Breitbart, S&P 500 e Dow in correzione, 20 novembre 2026", "https://www.breitbart.com/economy/2026/11/20/stocks-plunge-as-ai-selloff-pushes-sp-500-and-dow-into-correction/"],
        ["MSCI, scheda MSCI World Momentum, fine ottobre 2026", "https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa"],
        ["Trading Economics, «Bund Yields Hit Multi-Week High», novembre 2026", "https://tradingeconomics.com/germany/government-bond-yield/news/601553"]],
    footer1="Generato il 26 novembre 2026 · ricerche menu_p1_2026_11b_frontiera, _acquisti e _oro5 del motore bootstrap (results/bands/)",
    footer2="Numeri: block bootstrap a 12 mesi, 50.000 decenni per portafoglio, seed finale diverso da quello della ricerca, stesse simulazioni per tutte e tre le ricerche. Punteggio: regole esplicite su giudizi per asset, riportati nella tabella.",
    asset_why=WHY,
)
json.dump(P, open(os.environ.get("MENU_PROSE", f"{SCR}/prose.json"), "w"), ensure_ascii=False, indent=1)
for v, c in stats:
    print(v, '|', c)

print("slopes", [round(x * 100, 2) for x in slopes], "cost5", [round(x * 100, 2) for x in cost5], "free_beaten", free_beaten)
print("infl_lead", [round(x * 100, 2) for x in infl_lead], "d10_5", [round(x * 100, 2) for x in d10_5])
