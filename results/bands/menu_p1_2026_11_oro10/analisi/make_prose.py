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
OLD = json.load(open(f"{BANDS}/menu_p1_2026_11/menu.json"))["rows"]          # gold <= 15%, 25 Nov morning
f = lambda x, d=1, s=False: (f"{x * 100:+.{d}f}" if s else f"{x * 100:.{d}f}").replace(".", ",").replace("-", "−")
n = lambda x, d=1: f"{x:.{d}f}".replace(".", ",")
menu = [r for r in rows if r["kind"] in ("menu", "oro5")]
main = [r for r in rows if r["kind"] == "menu"]
low = [r for r in rows if r["kind"] == "oro5"]
buy = [r for r in rows if r["kind"] == "acquisti"]
inb = lambda rs, lo: [r for r in rs if abs(r["band"][0] - lo) < 1e-9]
near = inb(main, 0.075) + inb(main, 0.08)
g = lambda lo, k: np.mean([r[k] for r in inb(main, lo)])
ids = lambda rs: ", ".join(r["id"] for r in rs)
disp = lambda i: (f"{i[1:].split('-')[0].replace('.', ',')}-b{i.split('-')[1]}" if i.startswith("b") else i.replace(".", ","))
link = lambda i: f'<a href="#p-{i.replace(".", "-")}">{disp(i)}</a>'
bands = sorted({r["band"][0] for r in main})

# ── gold: three caps side by side + the inflation-only stress ─────────────
gl = []
for b in bands:
    best = lambda rs: max(inb(rs, b), key=lambda r: r["ret_p1"]) if inb(rs, b) else None
    gl.append((b, best(OLD), best(main), best(low)))
gold_drop_main = [r["ret_p1"] - r["gold_p1"] for r in main]
gold_drop_cur = cur["ret_p1"] - cur["gold_p1"]
gold_tbl = ("<table class=\"menu\" style=\"max-width:40rem\"><thead><tr><th>Fascia</th><th>Oro fino al 15%</th>"
            "<th>Oro fino al 10%</th><th>Oro fino al 5%</th><th>Oro 10%, ma rende l'inflazione</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{f(b)}–{f(b + 0.005)}%</td><td>{f(o['ret_p1'], 2, True)}%</td><td>{f(m['ret_p1'], 2, True)}%</td>"
                      f"<td>{f(l['ret_p1'], 2, True) + '%' if l else '–'}</td><td>{f(m['gold_p1'], 2, True)}%</td></tr>"
                      for b, o, m, l in gl) + "</tbody></table>")
d15_10 = [o["ret_p1"] - m["ret_p1"] for _, o, m, _ in gl]
d10_5 = [m["ret_p1"] - l["ret_p1"] for _, _, m, l in gl if l]
gold_at_cap = sum(r["gold"] >= 0.095 for r in main)

# low-gold variants that beat the best 10%-gold portfolio of their band on quality
q_wins = [(l, max(inb(main, l["band"][0]), key=lambda r: r["Q"])) for l in low]
q_wins = [(l, m) for l, m in q_wins if l["Q"] > m["Q"]]

# ── buy-only ───────────────────────────────────────────────────────────────
best_buy = max(buy, key=lambda r: r["ret_p1"]) if buy else None
near_cur_buy = [r for r in buy if r["ret_p50"] >= cur["ret_p50"] - 0.005]
rb = max(near_cur_buy, key=lambda r: r["ret_p1"]) if near_cur_buy else None
# in the gold-at-inflation world, do the 10%-gold portfolios still beat the 5%-gold ones?
infl_lead = [max(r["gold_p1"] for r in inb(main, b)) - max(r["gold_p1"] for r in inb(low, b)) for b in bands if inb(low, b)]
drift_share = [(m["ret_p1"] - m["gold_p1"]) / (m["ret_p1"] - l["ret_p1"]) for _, _, m, l in gl if l and m["ret_p1"] > l["ret_p1"]]
menu_easy = sorted(menu, key=lambda r: r["sell"][str(K)])[:5]

stats = [
    (f"{f(cur['ret_p1'])}%", f"è il rendimento annuo a 10 anni del portafoglio attuale nell'1% dei casi peggiori; nel menu, "
     f"tra il 7,5 e l'8,5% di rendimento, si sta tra {f(max(r['ret_p1'] for r in near))}% e {f(min(r['ret_p1'] for r in near))}%."),
    (f"{f(rb['ret_p1'])}%" if rb else "–",
     f"il miglior caso 1% peggiore raggiungibile senza vendere nulla, investendo {n(K * 100, 0)} € ogni 100 di portafoglio, "
     f"con un rendimento mediano del {f(rb['ret_p50'])}% ({disp(rb['id'])}); oggi è {f(cur['ret_p1'])}% con il {f(cur['ret_p50'])}%."),
    (f"{f(np.median(gold_drop_main))} punti",
     f"è quanto scende, in mediana, il caso 1% peggiore dei portafogli con l'oro al 10% se da qui in avanti l'oro rendesse solo "
     f"l'inflazione invece del {f(M['gold_hist_geo'])}% l'anno del campione. Restano comunque davanti alle versioni con il 5% di oro."),
    (f"+{f(g(bands[-1], 'shrunk_p50') - g(bands[0], 'shrunk_p50'))} punti",
     f"è quanto sale il rendimento dal gruppo più prudente a quello più ambizioso se nessun asset ripete il vantaggio del 1999–2026; "
     f"nei dati storici sale di {f(g(bands[-1], 'ret_p50') - g(bands[0], 'ret_p50'))} punti."),
]

gold_sec = dict(h="Quanto pesa l'oro", anchor="oro", ps=[
    f"Con il limite al 10% l'oro resta al massimo in {gold_at_cap} portafogli su {len(main)}: il criterio del decennio peggiore lo chiede sempre, perché nel 1999–2026 l'oro è salito proprio negli anni peggiori per le azioni. Il tuo dubbio è legittimo: il campione parte al minimo di vent'anni dell'oro e lo vede rendere il {f(M['gold_hist_geo'])}% l'anno, molto più di quanto la sua storia secolare e l'assenza di flussi di cassa giustifichino.",
    f"La tabella mostra, per ogni fascia, il miglior caso 1% peggiore con tre limiti diversi sull'oro, tutti misurati sugli stessi 50.000 decenni simulati. Passare dal 15 al 10% costa {f(min(d15_10))}–{f(max(d15_10))} punti l'anno; scendere al 5% ne costa altri {f(min(d10_5))}–{f(max(d10_5))}.",
    gold_tbl,
    f"L'ultima colonna è la prova più diretta del rischio di sovrastima. Rifà la simulazione con gli stessi mesi e le stesse crisi, ma con l'oro che rende solo l'inflazione, il {f(M['gold_infl'], 0)}% l'anno. Il caso 1% peggiore dei portafogli con l'oro al 10% scende di {f(min(gold_drop_main))}–{f(max(gold_drop_main))} punti (per il portafoglio attuale, con l'8,5% di oro, di {f(gold_drop_cur)}). È una parte importante del contributo dell'oro, ma non tutta: anche in quel mondo i portafogli con l'oro al 10% restano davanti a quelli con il 5%, di {f(min(infl_lead))}–{f(max(infl_lead))} punti nel caso peggiore. Il resto viene da come l'oro si muove nelle crisi: sale quando le azioni crollano e le banche centrali tagliano.",
    "Quindi dipende da che cosa temi. Se temi un oro che per dieci anni rende solo l'inflazione, un 10% è ancora difendibile. Se temi un oro che smette di salire nelle crisi, la protezione del menu è sovrastimata e va cercata nei titoli di Stato e nel trend following: le versioni con l'oro al 5% sono la strada.",
    "Per questo il punteggio sui fondamentali ha ora una settima componente, «poco oro», che vale 100 senza oro e 0 con l'oro al limite del 10%, con peso del 10%. A parità di rendimento e di rischio, un portafoglio con il 5% di oro guadagna 5 punti su uno con il 10%. Nel menu ho aggiunto, per ogni fascia, le due migliori alternative con l'oro al 5% (sigla con la «b»), misurate sugli stessi decenni: così il premio si vede nella classifica."
    + (f" In {len(q_wins)} fasce su {len(bands)} la migliore alternativa con poco oro supera nel punteggio tutti i portafogli con l'oro al 10%." if q_wins else
       " Anche con il premio, però, le versioni con l'oro al 5% non superano nel punteggio le migliori con l'oro al 10%: per sostituire l'oro il motore aggiunge azioni, e la tenuta nei regimi di stagflazione e recessione peggiora.")])

buy_sec = None if not buy else dict(h="Senza vendere nulla", anchor="solo-acquisti", buy=True, ps=[
    f"Hai detto che tendenzialmente compri e basta, e che la nuova liquidità vale circa metà del portafoglio. Allora, per non vendere nulla, ogni posizione di oggi deve restare almeno ai due terzi del suo peso attuale: l'immobiliare almeno al 7%, i consumi di base all'8%, il momentum al 9,7% e così via. Resta libero un terzo del portafoglio, quello che compri con i soldi nuovi.",
    f"Ho chiesto al motore la stessa cosa del menu, il miglior caso 1% peggiore per ogni mezzo punto di rendimento, con questi pesi minimi e l'oro al massimo al 10%. I rendimenti mediani raggiungibili vanno dal {f(min(r['ret_p50'] for r in buy))} all'{f(max(r['ret_p50'] for r in buy))}%: con due terzi del portafoglio già decisi non si scende di più né si sale oltre. Ogni scheda dice cosa comprare per ogni 100 € di portafoglio attuale.",
    J["buy_judgement"],
    f"Tra i portafogli del menu, quelli che richiedono meno vendite con la tua liquidità sono {', '.join(link(r['id']) + ' (' + str(round(r['sell'][str(K)] * 100)) + '%)' for r in menu_easy)}. La colonna «Da vendere» in ogni tabella del menu lo dice per tutti."])

tb = M.get("tiebreak", [])
div_sec = dict(h="Diversificare le fonti, non le etichette", anchor="entropia", ps=[
    f"Il vecchio indicatore del motore, il numero effettivo di classi (l'esponenziale dell'entropia di Shannon dei pesi per tipo di fondo), dà al portafoglio attuale {n(cur['ent'])}: sembra diversificatissimo. Ma conta momentum, value, emergenti, Pacifico, consumi di base ed equal weight come sei classi diverse, mentre sono per la gran parte la stessa cosa: utili aziendali, con un'inclinazione diversa.",
    "Ho quindi scomposto ogni fondo nelle fonti economiche da cui viene il suo rendimento: utili aziendali, premio value, premio momentum, premio difensivo (bassa volatilità e flussi stabili), affitti, durata (il premio a termine dei titoli di Stato), oro, trend. Un ETF value, per esempio, è per tre quarti mercato azionario e per un quarto premio value; l'immobiliare è metà azioni e metà affitti. Le esposizioni sono pesate per la volatilità di ciascun fondo, perché a decidere come si muove il portafoglio è il rischio, non il capitale: il 30% in titoli di Stato pesa come un 7% di azioni. L'entropia di queste esposizioni dà le <b>fonti di rendimento effettive</b>, da 1 a 8.",
    f"Sullo stesso principio, la seconda misura guarda ai <b>cicli economici</b>: per ciascuno dei quattro regimi conta quanta parte del portafoglio vi guadagna, e ne prende l'entropia. Vale 4 se il portafoglio ha un motore per ogni scenario, cioè asset che per i fondamentali dovrebbero muoversi in direzioni opposte: azioni nella crescita, titoli di Stato nella recessione deflattiva, oro e trend nella stagflazione, value nella reflazione. Il portafoglio attuale ha {n(cur['n_src'])} fonti effettive e copre {n(cur['n_reg'])} regimi su 4; i portafogli del menu stanno tra {n(min(r['n_src'] for r in menu))} e {n(max(r['n_src'] for r in menu))} fonti e tra {n(min(r['n_reg'] for r in menu))} e {n(max(r['n_reg'] for r in menu))} regimi.",
    "Le due misure entrano in due punti. Nella ricerca, come criterio di spareggio a parità di rischio: ogni fonte effettiva in più vale come 0,1 punti di caso 1% peggiore, ogni regime in più come 0,2. Sono valori dell'ordine del rumore statistico, quindi scelgono tra portafogli equivalenti senza comprare diversificazione a spese del rischio. Nel punteggio sui fondamentali, dove pesano per il 9% (fonti) e per circa l'8% (regimi) del totale."
    + (f" Per controllare il costo ho rifatto due volte la ricerca con l'oro al 5%, senza e con lo spareggio, sugli stessi decenni simulati: il miglior caso 1% peggiore di ogni fascia cambia di {f(min(t['div_p1'] - t['pure_p1'] for t in tb), 2, True)}–{f(max(t['div_p1'] - t['pure_p1'] for t in tb), 2, True)} punti, mentre le fonti effettive passano in media da {n(np.mean([t['pure_src'] for t in tb]))} a {n(np.mean([t['div_src'] for t in tb]))}." if tb else "")])

P = dict(
    title="Menu portafogli 6–9%",
    eyebrow="Analisi di portafoglio · dati da gennaio 1999 a giugno 2026, contesto a fine novembre 2026",
    h1=J["h1"],
    dek="Rischio misurato sul rendimento a 10 anni nell'1% dei casi peggiori, oro al massimo al 10%, un punteggio sui fondamentali che premia chi ne ha meno, e i portafogli raggiungibili solo comprando.",
    lead=J["lead"],
    stats=stats,
    tier_hi=J["tier_hi"], tier_lo=J["tier_lo"],
    label_ids=J["label_ids"],
    shortlist=J["shortlist"],
    fig_title="Più rendimento si paga con un decennio peggiore più duro",
    fig_sub="Ogni punto è un portafoglio: in verticale il rendimento annuo mediano a 10 anni, in orizzontale quello nell'1% dei casi peggiori, su 50.000 decenni simulati dalla storia 1999–2026.",
    fig_note=f"Più a destra = meno rischio. Il colore è il punteggio sui fondamentali (alto da {J['tier_hi']} in su, medio da {J['tier_lo']} a {J['tier_hi']}, basso sotto {J['tier_lo']}); i cerchi vuoti sono i portafogli raggiungibili senza vendere; i punti portano alla scheda. Fonte: motore bootstrap del progetto, ricerche per fasce del 25 novembre 2026.",
    sections_before=[CTX["context"], dict(h="Come leggere i numeri", ps=[
        "Il <b>rendimento mediano</b> è il rendimento annuo composto a 10 anni superato da metà dei decenni simulati. Ogni decennio è costruito incollando a caso blocchi di 12 mesi della storia vera, da gennaio 1999 a giugno 2026, in euro, al netto dei costi dei fondi, con ribilanciamento mensile e senza tasse.",
        "Il <b>caso 1% peggiore</b> è il rendimento annuo che solo un decennio simulato su cento fa peggio: è la misura di rischio che hai chiesto, e quella che il motore ha ottimizzato in ogni fascia. La colonna accanto lo rifà con l'<b>oro che rende solo l'inflazione</b>: stessi decenni, stesse crisi, ma senza la corsa dell'oro del campione.",
        "Le colonne <b>2000–03</b>, <b>2008</b> e <b>2022</b> sono le perdite massime che ogni portafoglio avrebbe subito negli episodi veri: lo scoppio della bolla tecnologica, la crisi finanziaria, lo shock di inflazione e tassi. <b>Senza vantaggi storici</b> è il rendimento mediano rifatto dando a tutti gli asset lo stesso rapporto tra rendimento e rischio: quello che resta se i vincitori del 1999–2026 non si ripetono.",
        f"<b>Da vendere</b> è la quota del portafoglio attuale da vendere per arrivare al portafoglio indicato, se aggiungi liquidità pari a {n(K, 1)} volte il suo valore e compri il resto. Zero vuol dire che basta comprare.",
        "Dentro una stessa fascia le differenze nel caso 1% peggiore sono spesso di pochi decimi di punto, e in parte sono rumore statistico: per scegliere dentro la fascia conta di più il punteggio qualitativo, e per questo il menu è ordinato per punteggio."]), div_sec],
    current_note=J["current_note"],
    sections_mid=[x for x in [buy_sec] if x],
    menu_intro=[
        f"Il menu è diviso per punto percentuale, e ogni punto in due fasce da mezzo punto. In ogni fascia ci sono i sei portafogli trovati con l'oro fino al 10% e le due alternative migliori con l'oro fino al 5% (sigla con la «b»), in ordine di punteggio sui fondamentali. Sotto ogni tabella, una scheda per portafoglio con composizione, giudizio, punteggi parziali e quanto andrebbe venduto per arrivarci.",
        "La barra sopra la composizione divide il portafoglio in tre blocchi: azioni in blu, immobiliare in arancio, diversificatori (titoli di Stato, oro, trend following) in verde. I pesi sotto il 2% sono raccolti in «resto». Limiti della ricerca: al massimo 30% per asset, 10% per l'oro, 15% per il trend following."],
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
           f"Sull'oro: limitarlo al 10% costa {f(min(d15_10))}–{f(max(d15_10))} punti di caso peggiore rispetto al 15%, e scendere al 5% ne costa altri {f(min(d10_5))}–{f(max(d10_5))}. Se l'oro rendesse solo l'inflazione, i portafogli con il 10% perderebbero {f(min(gold_drop_main))}–{f(max(gold_drop_main))} punti ma resterebbero davanti a quelli con il 5%: la sua utilità nelle crisi regge anche senza la corsa del campione. A parità di rendimento e rischio, il punteggio ora preferisce chi ne ha meno."
           for c in J["close"]],
    disclaimer="Non sono un consulente finanziario abilitato, e questa non è una raccomandazione personalizzata: è l'uscita del tuo motore di simulazione più un'analisi ragionata. Le simulazioni ricampionano un solo periodo storico (1999–2026, 330 mesi), in euro, senza tasse né costi di ribilanciamento. I giudizi qualitativi sono opinioni esplicite, aggiornate a fine novembre 2026, da discutere prima di usarli.",
    sources=[
        ["Bloomberg, «Tech Selloff Rolls On as AI Worries Lift Bonds», 24 novembre 2026", "https://www.bloomberg.com/news/articles/2026-11-24/asian-stocks-to-slide-as-ai-trade-doubts-resurface-markets-wrap"],
        ["CNN, «AI stocks bounce back after $2.5 trillion wipeout», 5 novembre 2026", "https://www.cnn.com/2026/11/05/markets/asian-markets-us-rout-ai-investment-intl-hnk"],
        ["Breitbart, S&P 500 e Dow in correzione, 20 novembre 2026", "https://www.breitbart.com/economy/2026/11/20/stocks-plunge-as-ai-selloff-pushes-sp-500-and-dow-into-correction/"],
        ["MSCI, scheda MSCI World Momentum, fine ottobre 2026", "https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa"],
        ["Trading Economics, «Bund Yields Hit Multi-Week High», novembre 2026", "https://tradingeconomics.com/germany/government-bond-yield/news/601553"]],
    footer1="Generato il 25 novembre 2026 · ricerche menu_p1_2026_11_oro10, _oro5 e _acquisti del motore bootstrap (results/bands/)",
    footer2="Numeri: block bootstrap a 12 mesi, 50.000 decenni per portafoglio, seed finale diverso da quello della ricerca, stesse simulazioni per tutte e tre le ricerche. Punteggio: regole esplicite su giudizi per asset, riportati nella tabella.",
    asset_why=WHY,
)
json.dump(P, open(os.environ.get("MENU_PROSE", f"{SCR}/prose.json"), "w"), ensure_ascii=False, indent=1)
for v, c in stats:
    print(v, "|", c)
print("15→10:", [round(x * 100, 2) for x in d15_10], "10→5:", [round(x * 100, 2) for x in d10_5])
print("gold drop main:", round(min(gold_drop_main) * 100, 2), round(max(gold_drop_main) * 100, 2), "cur", round(gold_drop_cur * 100, 2))
print("low-gold Q wins:", [(l["id"], round(l["Q"], 1), m["id"], round(m["Q"], 1)) for l, m in q_wins])
print("infl lead:", [round(x * 100, 2) for x in infl_lead], "drift share:", [round(x, 2) for x in drift_share])
print("menu easiest:", [(r["id"], round(r["sell"][str(K)], 3)) for r in menu_easy])
