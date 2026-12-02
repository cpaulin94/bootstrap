# Piano — audit 2026-09-23 + "bot ricercatore" di portafoglio robusto

Stato (2026-09-23): **implementato** sul branch `research-bot`. 296 test passano (erano 249).
- Fase 0: F1 corretto (XDWS e BTOP50 convertiti in EUR, vedi `AUDIT.md` M13 e `data/README.md`).
  HPRD dopo aprile 2023 è esteso con l'ETF H4Z7 (`data/raw_ext/`), così la finestra comune
  arriva a 2026-06 (330 mesi).
- Fasi 1–4: `engine/worlds.py`, `objective.py`, `optimize.py`, `validate.py`, `research.py`
  e `scripts/research.py`. Differenze rispetto al piano:
  - la mezza storia `half_A/half_B` non è un mondo dell'obiettivo (non ha senso su una storia
    ricampionata); resta la diagnostica CSCV nel report;
  - il regime world è una miscela 50/50 tra uniforme e bilanciato (`--regime-mix`), perché la
    stagflazione 1999–2023 è in pratica un solo episodio (2022);
  - gli equivalenti sono quelli con score **medio** entro una tolleranza. La regola "P(≥ migliore)
    ≥ 10%" è stata provata e scartata: lasciava passare portafogli volatili come il 52% oro;
  - la convergenza si misura con l'errore standard dei pesi bagged.
Pannello GUI (2026-10-20): scheda 5 RESEARCH + dashboard nel browser e registro dei
risultati `results/ledger.json` (vedi `engine/ledger.py`).
Tutti i numeri sotto sono stati misurati sui dati reali del repo (universo di `search.csv`,
15 asset, finestra comune, rendimenti after-TER), **prima** della conversione valutaria di
XDWS e BTOP50. I risultati aggiornati sono nel report del bot.

---

## Parte 1 — Audit

### Cosa è corretto (verificato, non toccare)
Le correzioni di `AUDIT.md` sono presenti nel codice e coperte dai test: allineamento per
data (C1), etichette dei mesi (C2), common random numbers (C3), campionatori entro i bound
(M10), finestra comune in Compare (M11), effective-N invariante (M12). Il codice dei
campionatori, dell'evolutivo e del Pareto è pulito. **Il problema non è un bug nel codice,
è cosa stiamo chiedendo ai dati.**

### F1 [ALTO, dati] — XDWS e BTOP50 sono in USD, tutto il resto è in EUR
Curvo esporta in EUR; l'export MSCI (XDWS) e l'indice BTOP50 sono in USD. Evidenza nei mesi
con forti movimenti EUR/USD:

| mese | EUR/USD | WRDA (EUR) | SP5A (EUR) | XDWS |
|---|---|---|---|---|
| 05/2010 | −7.5% | −2.2% | −0.4% | **−6.5%** |
| 03/2015 | −4% | +2.8% | +2.8% | **−2.7%** |

XDWS si muove come un indice in USD. Per un investitore in EUR con l'ETF non coperto il
rendimento reale è `(1+r_USD)·(1+Δfx)−1`. Il problema non è la media di lungo periodo
(EUR/USD 1999 ≈ 2025) ma **volatilità e correlazioni**: il dollaro sale nelle crisi, quindi la
serie in USD dà a XDWS un profilo da crisi diverso da quello che vivresti tu. XDWS compare in
quasi ogni ottimo trovato (vedi F4), quindi l'effetto sulla ricerca non è marginale.
BTOP50 in più include il rendimento del T-bill USD (collaterale): una share class EUR-hedged
rende circa `BTOP50 − (r_USD − r_EUR)`, e sopra ci si applica anche un TER dello 0,50% su un
indice già netto di commissioni (caveat §5.4 di `AUDIT.md`).
**Fix:** serie mensile EUR/USD della BCE (pre-1999: sintetica ECU/DEM), convertire in
`preprocess.py` e rigenerare `data/standard/XDWS.csv`; per BTOP50 scegliere tra "unhedged"
e "hedged" (sottraendo il differenziale dei tassi a breve).

### F2 [ALTO, metodo] — La ricerca vede un solo periodo: gen 1999 → apr 2023, con un bias di partenza
La finestra comune dei 15 asset è **292 mesi, 1999-01 → 2023-04** (inizia con XDWS, finisce
con HPRD). È un inizio sfortunato per l'azionario e fortunato per l'oro:

| asset | CAGR storia completa | CAGR finestra | 1999–2011 | 2011–2023 |
|---|---|---|---|---|
| GOLD | 7.0% (dal 1979) | **8.4% (il migliore)** | 12.3% | 4.7% |
| WRDA | 10.2% (dal 1979) | 5.7% | 1.5% | 10.2% |
| SP5A | 11.0% (dal 1992) | 7.4% | **1.1%** | 14.2% |
| GOVH | 5.3% (dal 1985) | 2.7% | 4.2% | 1.3% |

Oro 1979–1998: **+1.9%/anno nominale** (negativo in termini reali). Nella finestra l'oro è
l'asset che rende di più **e** ha correlazione ~0 con tutto il resto: qualunque ottimizzatore
lo sovrappesa. La tua sensazione di "overfitting sull'oro" è misurabile, ed è soprattutto un
effetto della data di partenza. Inoltre HPRD (fine 2023-04) taglia 25+ mesi di dati per
*tutte* le ricerche.

### F3 [ALTO, metodo] — Scegliere sul rendimento è overfitting; scegliere sul rischio no
Test CSCV / Probability of Backtest Overfitting (Bailey, Borwein, López de Prado, Zhu 2017):
292 mesi divisi in 12 blocchi, tutte le 924 combinazioni metà in-sample / metà out-of-sample.
Si prende il migliore in-sample e si guarda dove finisce out-of-sample.

| criterio di scelta | pool | PBO | percentile OOS mediano del vincitore IS |
|---|---|---|---|
| CAGR | 3000 random | **0.81** | 9° |
| CAGR | la tua libreria (117) | **0.92** | 6° |
| Sharpe | 3000 random | 0.29 | 86° |
| CAGR / maxDD | 3000 random | **0.08** | 99° |
| CAGR / maxDD | la tua libreria | 0.23 | 97° |

Il portafoglio col CAGR in-sample più alto finisce di solito **nel 10% peggiore**
out-of-sample (gli asset che vincono in una metà perdono nell'altra: vedi la tabella di F2).
Il rischio (volatilità, drawdown, correlazioni) invece persiste. È il risultato classico di
Chopra & Ziemba (1993): gli errori sulle medie costano circa 10 volte quelli sulle varianze.

### F4 [MEDIO] — I tuoi portafogli salvati sono statisticamente indistinguibili
Block bootstrap (blocchi di 24 mesi, 2000 storie alternative) della differenza di crescita
log annua rispetto a `real_love_corr`:

- i primi 12 della libreria: da +0.27 a +0.50 pp, con **intervalli al 90% di circa ±1 pp**,
  tutti a cavallo dello zero;
- P(essere il migliore della libreria): `real_love_corr` 0%; solo 7 portafogli su 117 superano
  l'1%; quello che "vince" più spesso (48%) è `gold_staples` 52/48, un portafoglio a due
  asset in un angolo, il sintomo tipico dell'errore di stima;
- `73/27 acwi` è l'unico chiaramente peggiore *in questa finestra* (−1.8 pp, intervallo
  [−3.4, −0.4]), ma nella storia lunga (F2) le cose cambiano.

Con qualunque ottimizzatore a utilità attesa (CRRA) le soluzioni finiscono sugli **spigoli**
(30/30/30/10 = i cap di `search.csv`): è l'"error maximisation" di Michaud (1989). Il
risultato lo determinano i cap, non i dati.

### F5 [BASSO]
- Per run di ore l'evolutivo ottimizza contro **un solo** `sim_seed`: alla lunga fa overfitting
  su quella specifica estrazione. I finalisti vanno sempre rivalutati con un seed nuovo.
- La simulazione assume ribilanciamento mensile senza costi né tasse. Per te passare da
  `real_love_corr` a un altro portafoglio **realizza plusvalenze al 26%**: un cambio conviene
  solo se il miglioramento robusto supera quel costo.

---

## Parte 2 — Perché sei bloccato

1. **Una frontiera di Pareto a 5 obiettivi non ha una risposta.** Con centinaia di punti
   non dominati nessun algoritmo può sceglierne uno senza una *funzione di utilità* (quanto
   rendimento cedi per quanto drawdown). Oggi quella funzione la stai applicando a occhio,
   un portafoglio alla volta.
2. **Stai cercando di distinguere differenze sotto la soglia di rumore.** Con 24 anni di dati
   l'errore standard sul rendimento medio è circa ±2%/anno per asset (`AUDIT.md` §5.1). Il
   rumore Monte-Carlo (`n_sim`) si può azzerare con la potenza di calcolo, l'errore di stima
   no.
3. **Più calcolo sulla stessa finestra non aiuta.** Le ore di Mac vanno spese sulla
   *robustezza* (molti mondi plausibili), non sulla *precisione* in un mondo solo.

---

## Parte 3 — Cosa dicono letteratura e pratica quant (in breve)

- **Shrinkage delle medie**: Jorion 1986 (Bayes-Stein), Black-Litterman 1992 (le "view",
  per esempio "l'oro rende circa l'inflazione"). Le medie storiche sono il dato meno affidabile.
- **Resampled efficiency / bagging**: Michaud 1998. Si ottimizza su tante storie ricampionate
  e si fa la media dei pesi ottimi: niente spigoli, pesi stabili.
- **1/N come baseline**: DeMiguel, Garlappi, Uppal 2009. La maggior parte degli ottimizzatori
  non batte l'equal-weight out-of-sample. Qualunque candidato va confrontato con 1/N.
- **Validazione anti-overfitting**: CSCV/PBO e Deflated Sharpe (Bailey & López de Prado);
  HRP (López de Prado 2016) come altra baseline robusta.
- **Cicli economici**: il quadro a quattro regimi crescita × inflazione (All Weather / risk
  parity; Asness-Frazzini-Pedersen 2012 sull'"equal Sharpe"). Neville, Van Hemert et al. 2021
  ("The Best Strategies for Inflationary Times"): nei regimi inflattivi azioni e bond nominali
  soffrono, il trend-following (CTA) funziona, l'oro in parte. La correlazione azioni-bond è
  stata negativa circa dal 2000 al 2021 e **positiva prima e dal 2022**: la finestra 1999–2023
  sopravvaluta la protezione di GOVH.
- **Scegliere tra equivalenti**: Model Confidence Set (Hansen, Lunde, Nason 2011). Si trova
  l'insieme dei portafogli non distinguibili dal migliore e dentro quell'insieme si sceglie per
  parsimonia (meno asset, TER più basso, meno turnover rispetto a oggi).
- **Utilità**: equivalente certo CRRA, `CE = (E[W^(1−γ)])^(1/(1−γ))`, calcolato direttamente
  dai percorsi del bootstrap. Un solo numero, con una sola manopola (γ) al posto di cinque assi.

Assaggio su 20.000 candidati (CE a 10 anni, blocchi di 12 mesi):

| mondo | γ | ottimo | peso oro nei top-200 |
|---|---|---|---|
| storia così com'è | 2 | GOLD 52 / XDWS 48 | 29% |
| medie "equal-Sharpe 0.3" | 2 | GOLD 52 / XDWS 48 | 29% |
| equal-Sharpe, **oro 0.1** | 2 | BTOP50/SP5A/XDWS 30, PRAM 10 | **1%** |

Esprimere la tua view sull'oro come *prior esplicito* sposta l'ottimo da circa 30% di oro a
circa 0%, senza escluderlo a mano. Tutte le soluzioni restano però agli spigoli, e per questo
servono il bagging e la validazione.

---

## Parte 4 — Strategia di ricerca proposta

### Fase 0 — Dati (prerequisito, circa mezza giornata)
1. Conversione EUR/USD di XDWS (e scelta hedged/unhedged per BTOP50) → F1.
2. Aggiornare HPRD oltre il 2023-04, oppure accettare di toglierlo dall'universo.
3. (Opzionale, grande valore) estendere all'indietro con indici MSCI XDWS (Consumer Staples),
   IWVL (Value) e IWMO (Momentum), come già fatto per XDWS. Ogni anno pre-1999 recuperato vale
   più di qualunque ora di calcolo.

### Fase 1 — "Mondi" di valutazione (`engine/worlds.py`)
Ogni candidato viene valutato in K mondi, con common random numbers *per mondo*:

| mondo | cosa rappresenta | come |
|---|---|---|
| `hist` | la storia com'è | matrice attuale |
| `shrunk` | "non so quale asset renderà di più" | rendimenti de-meanati + prior equal-Sharpe (tiene vol, correlazioni, code) |
| `views` | le tue convinzioni | come `shrunk`, con Sharpe per asset configurabile (oro 0.1, …) |
| `half_A` / `half_B` | cambio di regime | bootstrap solo 1999–2011 / solo 2011–2023 |
| `regime_balanced` | cicli economici | blocchi classificati in 4 regimi (segno azioni × co-movimento azioni-bond) e campionati in modo equiprobabile, così il futuro non eredita il mix di regimi 1999–2023 |

### Fase 2 — Un obiettivo solo, robusto (`engine/objective.py`)
`score = min over mondi (o media dei 2 peggiori) di CE_γ`, soggetto a vincoli duri opzionali
(`max_dd_p2 ≤ X`, `peso_oro ≤ Y`, `n_asset ≤ Z`). Il Pareto resta per la visualizzazione, ma
la scelta la fa lo score.

### Fase 3 — Il bot (`scripts/research.py`, headless, riprendibile)
Loop esterno di **resampled efficiency**. Consuma naturalmente ore e ha un criterio di arresto
chiaro:
```
per b = 1, 2, 3, … (all'infinito o fino a convergenza):
    storia_b  = block-bootstrap dei 292 mesi (blocchi 24m)   ← incertezza sui parametri
    mondi_b   = build_worlds(storia_b)
    w*_b      = evolutivo (operatori esistenti) che massimizza score su mondi_b,
                a fedeltà crescente: n_sim 500 → 5k → 20k (successive halving)
    salva w*_b in results/research.sqlite
    w_bag     = media dei w*_1..b ; se ‖Δw_bag‖ < 0.5pp per 20 iterazioni → convergito
```
- Pool di multiprocessing unico per tutta la run; `caffeinate -i`; checkpoint dopo ogni `b`;
  ripartenza da SQLite.
- Ogni N iterazioni rigenera `results/research_report.html` con pesi bagged ± dispersione,
  convergenza, confronto con le baseline.

### Fase 4 — Validazione e decisione (`engine/validate.py`)
1. Baseline: 1/N, 73/27 ACWI, `real_love_corr`, HRP, risk parity.
2. Finalisti = portafoglio bagged + top per score, **rivalutati con un `sim_seed` mai usato**.
3. CSCV/PBO sui finalisti; il test va superato contro le baseline.
4. Model Confidence Set → insieme degli equivalenti.
5. Regola di decisione: nell'insieme scegli il più semplice. Passa dal portafoglio attuale solo
   se `ΔCE robusto > costo fiscale del cambio` (26% sulle plusvalenze realizzate).
   In pratica spesso vuol dire "aggiusta gradualmente con i nuovi versamenti", che non costa
   tasse.

### Ordine di lavoro
Fase 0 → Fase 1 + 2 (con test closed-form come in `test_lifecycle.py`) → Fase 4 (validazione
standalone, già utile su `real_love_corr` e sulla libreria) → Fase 3 (il bot) → pannello GUI
(opzionale).

### Cosa NON fare
- Non escludere l'oro a mano: esprimerlo come view (`views`) e lasciar decidere lo score.
- Non aumentare i cap a 1.0 senza bagging: le soluzioni andrebbero agli spigoli estremi.
- Non confrontare score calcolati con `sim_seed` o mondi diversi (stessa regola di `CLAUDE.md`).
