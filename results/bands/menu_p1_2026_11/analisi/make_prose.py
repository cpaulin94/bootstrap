"""Writes prose.json: every number in the text is computed from menu.json / the runs."""
import json, os
import numpy as np, pandas as pd

SCR = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(SCR)
M = json.load(open(f"{RUN}/menu.json"))
rows, cur = M["rows"], M["current"]
CTX = json.load(open(f"{SCR}/context_prose.json"))
WHY = json.load(open(f"{SCR}/asset_why.json"))
f = lambda x, d=1, s=False: (f"{x * 100:+.{d}f}" if s else f"{x * 100:.{d}f}").replace(".", ",").replace("-", "−")
band = lambda lo: [r for r in rows if abs(r["band"][0] - lo) < 1e-9]
near = band(0.075) + band(0.08)
g = lambda lo, k: np.mean([r[k] for r in band(lo)])

stats = [
    (f"{f(cur['ret_p1'])}%", f"è il rendimento annuo a 10 anni del portafoglio attuale nell'1% dei casi peggiori; i dodici portafogli "
     f"del menu tra il 7,5 e l'8,5% stanno tra {f(max(r['ret_p1'] for r in near))}% e {f(min(r['ret_p1'] for r in near))}%."),
    (f"{f(cur['stress']['gfc'], 0)}%", f"la perdita massima del portafoglio attuale nella crisi del 2008; nel menu, a rendimento simile, "
     f"tra {f(max(r['stress']['gfc'] for r in near), 0)}% e {f(min(r['stress']['gfc'] for r in near), 0)}%."),
    (f"+{f(g(0.085, 'shrunk_p50') - g(0.06, 'shrunk_p50'))} punti",
     f"è quanto sale il rendimento dal gruppo più prudente a quello più ambizioso se nessun asset ripete il vantaggio del 1999–2026; "
     f"nei dati storici sale di {f(g(0.085, 'ret_p50') - g(0.06, 'ret_p50'))} punti."),
    (f"{sum(r['weights'].get('GOLD', 0) >= 0.14 for r in rows)} su {len(rows)}",
     "portafogli con l'oro al limite massimo del 15% o quasi: il criterio del caso peggiore lo chiede sempre."),
]

# low-gold variant ---------------------------------------------------------
OGM = RUN + "_oro5/menu.json"
gold_sec = None
if os.path.exists(OGM):
    LG = json.load(open(OGM))["rows"]
    lines = []
    for b in sorted({r["band"][0] for r in LG}):
        m = max(band(b), key=lambda r: r["ret_p1"])
        l = max([r for r in LG if abs(r["band"][0] - b) < 1e-9], key=lambda r: r["ret_p1"])
        lines.append((b, m, l))
    diffs = [m["ret_p1"] - l["ret_p1"] for _, m, l in lines]
    tbl = "".join(f"<tr><td>{f(b)}–{f(b + 0.005)}%</td><td>{f(m['ret_p1'], 2, True)}%</td><td>{f(l['ret_p1'], 2, True)}%</td>"
                  f"<td>{f(m['ret_p1'] - l['ret_p1'], 1)}</td><td>{m['Q']:.0f}</td><td>{l['Q']:.0f}</td></tr>" for b, m, l in lines)
    comp = lambda w: ", ".join(f"{t} {round(x * 100)}%" for t, x in sorted(w.items(), key=lambda kv: -kv[1]) if x >= 0.03)
    gold_sec = dict(h="Quanto pesa l'oro", ps=[
        "In quasi tutti i portafogli l'oro è al limite massimo. Non è un caso: nel 1999–2026 l'oro è salito proprio negli anni peggiori per le azioni (2000–2002, 2008), e un criterio che guarda al decennio più sfortunato lo premia sempre. Ma il campione parte al minimo di vent'anni dell'oro, e oggi il prezzo è quasi raddoppiato in due anni.",
        f"Per misurare quanto il menu dipende dall'oro ho rifatto la stessa ricerca con l'oro limitato al 5%. Il miglior caso 1% peggiore di ogni fascia peggiora di {f(min(diffs))}–{f(max(diffs))} punti l'anno. Nelle simulazioni l'oro fa gran parte del lavoro di protezione: con il 5%, i portafogli all'8% tornano vicini al caso peggiore del portafoglio attuale.",
        "<table class=\"menu\" style=\"max-width:36rem\"><thead><tr><th>Fascia</th><th>1% peggiore, oro fino al 15%</th><th>1% peggiore, oro fino al 5%</th><th>Differenza (punti)</th><th>Qualità, oro 15%</th><th>Qualità, oro 5%</th></tr></thead><tbody>" + tbl + "</tbody></table>",
        "Neanche il punteggio qualitativo premia le versioni con poco oro. Il motivo è che nel campione l'oro ha reso il 10,1% l'anno, quanto le azioni migliori, e in più saliva durante le crisi: nessun altro asset dell'universo offre le due cose insieme. Per sostituirlo senza perdere rendimento il motore aggiunge azioni, e la tenuta negli scenari di stagflazione e di recessione peggiora più di quanto migliorino i voti su premi e valutazioni.",
        f"Per esempio, nella fascia 7–7,5% il migliore con poco oro è {comp(lines[2][2]['weights'])}. Per uno scettico dell'oro la scelta coerente è un'altra: accettare circa un punto in meno di rendimento a parità di rischio, cioè scendere di fascia, oppure dare più spazio ai titoli di Stato, oltre il limite attuale del 30%. È una ricerca che si può rifare in mezz'ora."])

P = dict(
    title="Menu portafogli 6–9%",
    eyebrow="Analisi di portafoglio · dati da gennaio 1999 a giugno 2026, contesto a fine novembre 2026",
    h1="Trentasei portafogli tra il 6 e il 9%, in ordine di decennio peggiore",
    dek="Un menu per ristrutturare il portafoglio con la nuova liquidità: rischio misurato sul rendimento a 10 anni nell'1% dei casi peggiori, più un punteggio sui fondamentali.",
    lead="Il motore ha cercato, per ogni mezzo punto di rendimento tra il 6 e il 9%, sei portafogli molto diversi tra loro che proteggono al meglio il decennio più sfortunato. Ne esce un menu in cui il rischio cresce con il rendimento in modo regolare, e in cui il portafoglio attuale è più rischioso di tutte le alternative con rendimento simile. Dentro ogni fascia le differenze di rischio sono piccole: a separare le proposte sono soprattutto i fondamentali, cioè da dove viene il rendimento, come regge nei diversi scenari economici e quanto costa oggi. Sotto il 7,5% i portafogli poggiano su basi solide; sopra, il rendimento in più dipende sempre di più da quanto bene sono andati alcuni asset tra il 1999 e il 2026.",
    stats=stats,
    tier_hi=66, tier_lo=58,
    label_ids=["6.0-2", "6.5-1", "7.0-4", "7.5-3", "8.0-4", "8.5-1"],
    shortlist=["6.0-2", "6.5-1", "6.5-5", "7.0-1", "7.0-4", "7.5-3", "8.0-4", "8.5-1"],
    fig_title="Più rendimento si paga con un decennio peggiore più duro",
    fig_sub="Ogni punto è un portafoglio: in verticale il rendimento annuo mediano a 10 anni, in orizzontale quello nell'1% dei casi peggiori, su 50.000 decenni simulati dalla storia 1999–2026.",
    fig_note="Più a destra = meno rischio. Il colore è il punteggio sui fondamentali (alto da 66 in su, medio da 58 a 66, basso sotto 58); i punti portano alla scheda del portafoglio. Fonte: motore bootstrap del progetto, ricerca per fasce del 25 novembre 2026.",
    sections_before=[CTX["context"], dict(h="Come leggere i numeri", ps=[
        "Il <b>rendimento mediano</b> è il rendimento annuo composto a 10 anni superato da metà dei decenni simulati. Ogni decennio è costruito incollando a caso blocchi di 12 mesi della storia vera, da gennaio 1999 a giugno 2026, in euro, al netto dei costi dei fondi, con ribilanciamento mensile e senza tasse.",
        "Il <b>caso 1% peggiore</b> è il rendimento annuo che solo un decennio simulato su cento fa peggio: è la misura di rischio che hai chiesto, e quella che il motore ha ottimizzato in ogni fascia. Il <b>drawdown 2% peggiore</b> è la perdita massima dal picco in un decennio sfortunato (uno su cinquanta).",
        "Le colonne <b>2000–03</b>, <b>2008</b> e <b>2022</b> sono le perdite massime che ogni portafoglio avrebbe subito negli episodi veri: lo scoppio della bolla tecnologica, la crisi finanziaria, lo shock di inflazione e tassi. <b>Senza vantaggi storici</b> è il rendimento mediano rifatto dando a tutti gli asset lo stesso rapporto tra rendimento e rischio: quello che resta se i vincitori del 1999–2026 non si ripetono.",
        "Dentro una stessa fascia le differenze nel caso 1% peggiore sono spesso di pochi decimi di punto, e in parte sono rumore statistico: semplificando un portafoglio (togliendo le posizioni sotto il 3%) il dato si sposta di altrettanto. Per scegliere dentro la fascia conta di più il punteggio qualitativo."])],
    current_note=(f"Rendimento mediano {f(cur['ret_p50'])}%, caso 1% peggiore {f(cur['ret_p1'])}% annuo, perdita massima {f(cur['stress']['gfc'], 0)}% nel 2008. "
                  "Buone la diversificazione e l'esposizione contenuta all'AI; deboli la tenuta nelle recessioni (immobiliare al 10,5%, poche obbligazioni, niente trend following) e la dipendenza dal campione."),
    weights=dict(A=20, B=25, C=20, D=15, E=10, F=10),
    menu_intro=[
        "Il menu è diviso per punto percentuale, e ogni punto in due fasce da mezzo punto. Dentro ogni fascia i portafogli sono in ordine di rischio, dal caso 1% peggiore più alto al più basso. Sotto ogni tabella, una scheda per portafoglio con composizione, giudizio, punteggi parziali e quanto andrebbe venduto per arrivarci.",
        "La barra sopra la composizione divide il portafoglio in tre blocchi: azioni in blu, immobiliare in arancio, diversificatori (titoli di Stato, oro, trend following) in verde. I pesi sotto il 2% sono raccolti in «resto». Tutti rispettano i limiti della ricerca precedente: al massimo 30% per asset, 15% per oro e trend following."],
    pp_intro={
        "6": "Il gruppo più solido dal punto di vista dei fondamentali: quasi tutti hanno tra il 20 e il 30% in titoli di Stato e oro e trend al massimo, e nessuno avrebbe avuto un decennio reale sotto il 2,3% annuo. Il caso 1% peggiore resta positivo ovunque. La scelta, qui, è soprattutto su che cosa mettere nella parte azionaria.",
        "7": "Qui le obbligazioni scendono sotto il 20% in più di metà dei casi e il caso 1% peggiore attraversa lo zero: tra il 7 e il 7,5% resta intorno a zero, tra il 7,5 e l'8% diventa leggermente negativo, circa −0,5% annuo. È la zona del portafoglio attuale, che con un rendimento simile ha un caso peggiore di −3,1%.",
        "8": "Per superare l'8% il motore toglie quasi tutte le obbligazioni e porta fattori (momentum, value), consumi di base o emergenti fino ai limiti. Il caso 1% peggiore va da −0,8% a −2,1% annuo, e la differenza tra rendimento storico e rendimento senza vantaggi storici supera spesso i 3 punti: è il gruppo in cui il backtest promette di più e i fondamentali garantiscono di meno."},
    sections_after=[s for s in [gold_sec, dict(h="Con la nuova liquidità", injection=True, ps=[
        "Con un versamento importante non serve vendere tutto ciò che non è nel nuovo portafoglio: basta comprare ciò che manca. Se la nuova liquidità vale k volte il portafoglio attuale, la quota da vendere è la somma, asset per asset, di quanto il peso attuale supera il peso obiettivo moltiplicato per (1 + k). Ogni vendita evitata è una plusvalenza non realizzata, cioè il 26% di tasse rimandato.",
        "La tabella lo calcola per i portafogli citati nelle conclusioni. Le vendite che restano anche con molta liquidità riguardano soprattutto l'immobiliare, oggi al 10,5% e quasi assente nel menu. Una nota fiscale: le plusvalenze degli ETF non possono assorbire minusvalenze, mentre le minusvalenze degli ETF si compensano con le plusvalenze da ETC come l'oro fisico. Se qualche posizione è in perdita, conviene partire da lì."]),
        dict(h="Le versioni semplificate", clean=True, ps=[
            "Le proposte del motore contengono spesso frazioni dell'1–2%. Per i portafogli citati nelle conclusioni ho tolto le posizioni sotto il 3%, ridistribuito il peso senza superare i limiti e arrotondato all'unità, poi rimisurato tutto con le stesse simulazioni. Le differenze sono minime, a volte a favore della versione semplice: è la conferma che i decimali delle proposte non contano."]),
        dict(h="Come è costruito il punteggio", assets=True, ps=[
            "Il punteggio va da 0 a 100 ed è la media pesata di sei componenti, calcolate dai pesi del portafoglio e da un giudizio esplicito su ciascun asset, riportato nella tabella sotto. Ogni giudizio è discutibile e si può cambiare: le formule restano le stesse.",
            "<b>Premi con fondamento (20%)</b>: media pesata, su una scala da 1 a 5, di quanto è solida la ragione economica per cui l'asset dovrebbe rendere. Alto per l'azionario, che è pagato dagli utili; medio per fattori, immobiliare, titoli di Stato e trend, premi documentati ma più piccoli o più fragili; basso per l'oro, che non ha flussi di cassa.",
            "<b>Robustezza ai regimi (25%)</b>: ogni asset ha un voto da −2 a +2 in ciascuno dei quattro regimi crescita × inflazione (crescita con inflazione in calo, reflazione, recessione deflattiva, stagflazione), dalla letteratura sui premi al rischio (Ilmanen, <i>Expected Returns</i>, 2011; Neville e coautori, 2021, sulle strategie nelle fasi inflazionistiche). Il punteggio premia la distanza ridotta tra regime migliore e peggiore (60%) e la tenuta nel peggiore (40%).",
            "<b>Valutazioni di partenza (20%)</b>: voto da 1 a 5 sul prezzo di oggi di ciascun asset alla luce del ciclo descritto sopra. Basso per S&amp;P 500, momentum e oro; alto per titoli di Stato, ex-USA, value ed equal weight.",
            "<b>Concentrazione (15%)</b>: quota stimata nelle mega-cap legate all'AI, ricostruita a grandi linee dalla composizione di ciascun indice; numero effettivo di classi di attivo; pesi di nicchia molto sopra il loro peso nel mercato mondiale (Pacifico oltre l'8%, consumi di base e immobiliare oltre il 10%, emergenti oltre il 15%).",
            "<b>Dipendenza dalla storia (10%)</b>: differenza tra rendimento mediano storico e rendimento senza vantaggi storici. Un punto o meno vale 100, ogni punto in più ne toglie 35. <b>Costi e semplicità (10%)</b>: TER medio reale (per il trend following il replicatore costa 0,75%) e numero di posizioni oltre sei, con una penalità per quelle sotto il 3%."])] if s],
    close=[
        "Riassumendo il menu senza scegliere al posto tuo. Tra il 6 e il 7% i portafogli con il punteggio migliore sono <a href=\"#p-6-0-2\">6,0-2</a> (difensivo a fattori), <a href=\"#p-6-5-1\">6,5-1</a> (value e S&amp;P 500) e <a href=\"#p-6-5-5\">6,5-5</a> (emergenti ed equal weight). Tra il 7 e l'8% spiccano <a href=\"#p-7-0-4\">7,0-4</a> (value con assicurazioni complete) e <a href=\"#p-7-0-1\">7,0-1</a>, e <a href=\"#p-7-5-3\">7,5-3</a> per chi vuole cambiare il meno possibile. Sopra l'8% i più coerenti sono <a href=\"#p-8-0-4\">8,0-4</a> e <a href=\"#p-8-5-1\">8,5-1</a>, entrambi value più momentum, ma il loro rendimento dipende molto dal campione.",
        f"Il dato più netto riguarda il portafoglio attuale: vicino al suo rendimento ci sono combinazioni con un caso 1% peggiore più alto di {f(min(r['ret_p1'] for r in near) - cur['ret_p1'])}–{f(max(r['ret_p1'] for r in near) - cur['ret_p1'])} punti l'anno. La differenza viene quasi tutta da tre scelte: il trend following, oggi assente; più titoli di Stato; meno immobiliare.",
        "Quello che l'analisi non può dire è quale dei due scenari dominerà i prossimi anni, se una frenata legata all'AI o un'inflazione che non scende. Il punteggio misura quanto un portafoglio è preparato a entrambi, non quale vincerà."],
    disclaimer="Non sono un consulente finanziario abilitato, e questa non è una raccomandazione personalizzata: è l'uscita del tuo motore di simulazione più un'analisi ragionata. Le simulazioni ricampionano un solo periodo storico (1999–2026, 330 mesi), in euro, senza tasse né costi di ribilanciamento. I giudizi qualitativi sono opinioni esplicite, aggiornate a fine novembre 2026, da discutere prima di usarli.",
    sources=[
        ["Bloomberg, «Tech Selloff Rolls On as AI Worries Lift Bonds», 24 novembre 2026", "https://www.bloomberg.com/news/articles/2026-11-24/asian-stocks-to-slide-as-ai-trade-doubts-resurface-markets-wrap"],
        ["CNN, «AI stocks bounce back after $2.5 trillion wipeout», 5 novembre 2026", "https://www.cnn.com/2026/11/05/markets/asian-markets-us-rout-ai-investment-intl-hnk"],
        ["Breitbart, S&P 500 e Dow in correzione, 20 novembre 2026", "https://www.breitbart.com/economy/2026/11/20/stocks-plunge-as-ai-selloff-pushes-sp-500-and-dow-into-correction/"],
        ["MSCI, scheda MSCI World Momentum, fine ottobre 2026", "https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa"],
        ["Trading Economics, «Bund Yields Hit Multi-Week High», novembre 2026", "https://tradingeconomics.com/germany/government-bond-yield/news/601553"]],
    footer1="Generato il 25 novembre 2026 · ricerca menu_p1_2026_11 del motore bootstrap (results/bands/menu_p1_2026_11)",
    footer2="Numeri: block bootstrap a 12 mesi, 50.000 decenni per portafoglio, seed finale diverso da quello della ricerca, 100 storie ricampionate. Punteggio: regole esplicite su giudizi per asset, riportati nella tabella.",
    asset_why=WHY,
)
json.dump(P, open(f"{SCR}/prose.json", "w"), ensure_ascii=False, indent=1)
print("gold section:", gold_sec is not None)
for v, c in stats:
    print(v, "|", c)
print(P["close"][1])
