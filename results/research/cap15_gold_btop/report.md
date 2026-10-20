# Report ricerca portafoglio robusta

_Stato: **report rigenerato** · aggiornato 2026-09-23 16:34 · 496 iterazioni · run `cap15_gold_btop`_

## Impostazioni

- Universo (15): BTOP50, EXUS, GOLD, GOVH, HPRD, IWMO, IWVL, LGAP, MVOL, MWEQ, PRAM, SP5A, WEBN, WRDA, XDWS
- Finestra storica comune: **1999-01 → 2026-06** (330 mesi)
- Orizzonte 10 anni, blocchi 12 mesi, storie ricampionate a blocchi di 24 mesi
- γ (avversione al rischio): 2, 3, 5 · aggregazione tra mondi: **min**
- Mondi:
  - `hist`: history as-is
  - `shrunk`: means re-centred on equal Sharpe 0.3 (rf 2.0%)
  - `views`: equal Sharpe with views GOLD=0.1
  - `regime`: 4 equity x bond regimes, 50% balanced — blocchi per regime: equity+ bonds+ (disinflationary growth): 173; equity+ bonds- (reflation / overheating): 61; equity- bonds+ (deflationary bust): 72; equity- bonds- (stagflation / rate shock): 13
- Convergenza: errore standard max dei pesi bagged = **±0.50 pp** (soglia 0.5 pp)
- Equivalenti: score medio entro **0.10 pp/anno** dal migliore, su 150 storie ricampionate

## Come leggerlo

- **CE (equivalente certo)**: il rendimento annuo *garantito* che considereresti equivalente alla distribuzione rischiosa. Più γ è alto, più contano gli scenari brutti.
- **score** = CE nel mondo peggiore. Lo si massimizza.
- **score medio**: lo score medio su molte storie alternative plausibili (incertezza sui parametri). È su questo che si sceglie. Gli **equivalenti** sono i portafogli entro la tolleranza dal migliore: la differenza è troppo piccola per contare, quindi si prende il più semplice (meno asset, TER più basso, meno turnover rispetto al portafoglio attuale).
- **P(≥ migliore)**: in quante storie alternative il portafoglio batte il migliore. Serve solo come indicazione: un portafoglio molto volatile può vincere a volte ma perdere in media.
- **Portafoglio bagged**: media degli ottimi trovati su tutte le storie ricampionate. Tende a essere stabile e diversificato, al contrario dell'ottimo puntuale, che finisce sugli spigoli.

## Scegli il tuo γ

Ogni γ ha il suo portafoglio raccomandato. Scegli la riga i cui scenari (nella storia reale, 10 anni, EUR nominali) ti farebbero dormire tranquillo:

| γ | raccomandato | rend. annuo mediano | 5% peggiore (rend. annuo) | drawdown max nel 2% peggiore |
|---|---|---|---|---|
| 2 | ottimo puntuale γ=2 (storia reale): XDWS 29%, LGAP 17%, BTOP50 14%, SP5A 13%, HPRD 9%, GOVH 7%, GOLD 6%, PRAM 3% | +7.04% | +1.14% | 39% |
| 3 | ottimo puntuale γ=5 (storia reale): GOVH 29%, LGAP 24%, BTOP50 14%, XDWS 14%, GOLD 13%, SP5A 5% | +6.24% | +2.35% | 22% |
| 5 | ottimo puntuale γ=5 (storia reale): GOVH 29%, LGAP 24%, BTOP50 14%, XDWS 14%, GOLD 13%, SP5A 5% | +6.24% | +2.35% | 22% |
| (attuale) | ATTUALE real_love_corr: IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | +7.84% | +0.06% | 52% |

## γ = 2

**Raccomandato (il più semplice tra gli equivalenti): ottimo puntuale γ=2 (storia reale)**  
XDWS 29%, LGAP 17%, BTOP50 14%, SP5A 13%, HPRD 9%, GOVH 7%, GOLD 6%, PRAM 3%, MWEQ 1%, WRDA 1%

Pesi bagged ± dispersione tra iterazioni: XDWS 14.8%±11.1%, PRAM 14.1%±11.0%, BTOP50 13.7%±3.2%, LGAP 11.8%±10.3%, SP5A 10.3%±10.5%, GOLD 8.2%±6.0%, IWVL 6.7%±8.9%, IWMO 6.6%±8.5%, GOVH 5.9%±9.0%, HPRD 5.0%±7.9%, MWEQ 0.8%±1.8%, MVOL 0.7%±1.8%, WRDA 0.5%±1.2%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| libreria: high entropy nice | +4.33% | 30% | +4.24% | +6.73% | +4.72% | +4.24% | +5.38% | +1.83% | 29.8%* | 11 |
| bagged γ=3 (arrotondato) | +4.32% | 49% | +4.33% | +6.41% | +4.64% | +4.33% | +5.00% | +1.76% | 33.2% | 10 |
| bagged γ=2 (arrotondato) | +4.30% | 53% | +4.27% | +6.73% | +4.55% | +4.27% | +5.13% | +1.08% | 42.4% | 10 |
| bagged γ=3 | +4.30% | 45% | +4.32% | +6.37% | +4.63% | +4.32% | +4.97% | +1.70% | 33.6% | 10 |
| bagged γ=2 | +4.28% | 53% | +4.26% | +6.70% | +4.55% | +4.26% | +5.11% | +1.03% | 42.7% | 10 |
| bagged γ=5 (arrotondato) | +4.26% | 22% | +4.26% | +6.02% | +4.63% | +4.26% | +4.84% | +2.45% | 22.4% | 9 |
| **ottimo puntuale γ=2 (storia reale)** | +4.24% | 53% | +4.49% | +6.31% | +4.73% | +4.49% | +4.99% | +1.14% | 39.2% | 8 |
| bagged γ=5 | +4.22% | 23% | +4.27% | +6.03% | +4.62% | +4.27% | +4.78% | +2.20% | 25.0% | 9 |
| ottimo puntuale γ=3 (storia reale) | +4.21% | 23% | +4.33% | +5.94% | +4.74% | +4.33% | +4.75% | +2.32% | 22.5% | 7 |
| ottimo puntuale γ=5 (storia reale) | +4.20% | 22% | +4.32% | +5.94% | +4.75% | +4.32% | +4.77% | +2.35% | 22.1% | 6 |
| ATTUALE real_love_corr | +3.72% | 23% | +3.79% | +6.67% | +4.08% | +3.79% | +4.38% | +0.06% | 51.7% | 12 |
| baseline 1/N | +3.68% | 21% | +3.95% | +6.22% | +4.17% | +3.95% | +4.35% | -0.04% | 49.8% | 15 |
| baseline inverse-vol | +3.67% | 10% | +4.03% | +5.75% | +4.26% | +4.09% | +4.03% | +0.68% | 39.3% | 15 |

_7 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +0.52% l'anno (P che l'attuale sia almeno pari: 23%). Turnover 56%; tasse vendendo tutto subito ≈ 4.38% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 8.7 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 625 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=2 in-sample), PBO = **0.80** e il vincitore in-sample finirebbe in mediana al percentile 14% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 3

**Raccomandato (il più semplice tra gli equivalenti): ottimo puntuale γ=5 (storia reale)**  
GOVH 29%, LGAP 24%, BTOP50 14%, XDWS 14%, GOLD 13%, SP5A 5%, PRAM 2%

Pesi bagged ± dispersione tra iterazioni: GOVH 16.6%±10.3%, XDWS 15.3%±10.7%, BTOP50 14.0%±2.6%, LGAP 10.4%±9.8%, PRAM 9.9%±9.4%, GOLD 8.9%±5.7%, SP5A 8.9%±9.6%, IWVL 5.5%±7.4%, IWMO 4.6%±6.9%, HPRD 2.6%±5.4%, MVOL 0.9%±2.1%, MWEQ 0.8%±1.9%, WRDA 0.6%±1.1%, EXUS 0.5%±1.4%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=5 (arrotondato) | +4.02% | 100% | +3.99% | +5.76% | +4.37% | +3.99% | +4.56% | +2.45% | 22.4% | 9 |
| ottimo puntuale γ=3 (storia reale) | +3.96% | 34% | +4.06% | +5.67% | +4.47% | +4.06% | +4.48% | +2.32% | 22.5% | 7 |
| **ottimo puntuale γ=5 (storia reale)** | +3.95% | 32% | +4.05% | +5.68% | +4.48% | +4.05% | +4.50% | +2.35% | 22.1% | 6 |
| bagged γ=5 | +3.94% | 33% | +3.96% | +5.72% | +4.31% | +3.96% | +4.46% | +2.20% | 25.0% | 9 |
| bagged γ=3 (arrotondato) | +3.90% | 46% | +3.86% | +5.94% | +4.18% | +3.86% | +4.51% | +1.76% | 33.2% | 10 |
| bagged γ=3 | +3.87% | 43% | +3.85% | +5.90% | +4.16% | +3.85% | +4.48% | +1.70% | 33.6% | 10 |
| ottimo puntuale γ=2 (storia reale) | +3.68% | 39% | +3.88% | +5.70% | +4.12% | +3.88% | +4.37% | +1.14% | 39.2% | 8 |
| bagged γ=2 (arrotondato) | +3.65% | 34% | +3.54% | +6.00% | +3.82% | +3.54% | +4.37% | +1.08% | 42.4% | 10 |
| bagged γ=2 | +3.62% | 32% | +3.53% | +5.97% | +3.82% | +3.53% | +4.34% | +1.03% | 42.7% | 10 |
| baseline inverse-vol | +3.17% | 11% | +3.44% | +5.19% | +3.71% | +3.52% | +3.44% | +0.68% | 39.3% | 15 |
| baseline 1/N | +2.84% | 11% | +3.00% | +5.27% | +3.25% | +3.00% | +3.35% | -0.04% | 49.8% | 15 |
| ATTUALE real_love_corr | +2.80% | 11% | +2.75% | +5.62% | +3.06% | +2.75% | +3.27% | +0.06% | 51.7% | 12 |

_4 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +1.16% l'anno (P che l'attuale sia almeno pari: 11%). Turnover 63%; tasse vendendo tutto subito ≈ 4.92% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 4.4 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 625 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=3 in-sample), PBO = **0.72** e il vincitore in-sample finirebbe in mediana al percentile 21% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 5

**Raccomandato (il più semplice tra gli equivalenti): ottimo puntuale γ=5 (storia reale)**  
GOVH 29%, LGAP 24%, BTOP50 14%, XDWS 14%, GOLD 13%, SP5A 5%, PRAM 2%

Pesi bagged ± dispersione tra iterazioni: GOVH 25.9%±5.8%, XDWS 15.1%±10.1%, BTOP50 14.0%±2.3%, GOLD 10.3%±5.2%, LGAP 8.0%±8.6%, SP5A 6.8%±8.1%, PRAM 5.4%±6.7%, IWVL 4.8%±7.1%, IWMO 3.7%±5.6%, HPRD 1.3%±3.3%, MVOL 1.2%±2.5%, MWEQ 1.1%±2.4%, EXUS 0.9%±2.5%, WRDA 0.9%±1.7%, WEBN 0.7%±1.3%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=5 (arrotondato) | +3.53% | 100% | +3.45% | +5.22% | +3.82% | +3.45% | +4.01% | +2.45% | 22.4% | 9 |
| **ottimo puntuale γ=5 (storia reale)** | +3.46% | 32% | +3.53% | +5.15% | +3.95% | +3.53% | +3.97% | +2.35% | 22.1% | 6 |
| ottimo puntuale γ=3 (storia reale) | +3.46% | 29% | +3.52% | +5.13% | +3.92% | +3.52% | +3.93% | +2.32% | 22.5% | 7 |
| bagged γ=5 | +3.38% | 9% | +3.33% | +5.10% | +3.68% | +3.33% | +3.81% | +2.20% | 25.0% | 9 |
| bagged γ=3 (arrotondato) | +3.04% | 10% | +2.90% | +4.97% | +3.22% | +2.90% | +3.49% | +1.76% | 33.2% | 10 |
| bagged γ=3 | +3.00% | 9% | +2.86% | +4.92% | +3.18% | +2.86% | +3.43% | +1.70% | 33.6% | 10 |
| ottimo puntuale γ=2 (storia reale) | +2.53% | 5% | +2.63% | +4.42% | +2.88% | +2.63% | +2.99% | +1.14% | 39.2% | 8 |
| bagged γ=2 (arrotondato) | +2.27% | 4% | +2.00% | +4.43% | +2.33% | +2.00% | +2.65% | +1.08% | 42.4% | 10 |
| bagged γ=2 | +2.24% | 4% | +1.99% | +4.40% | +2.32% | +1.99% | +2.61% | +1.03% | 42.7% | 10 |
| baseline inverse-vol | +2.12% | 3% | +2.16% | +3.98% | +2.57% | +2.32% | +2.16% | +0.68% | 39.3% | 15 |
| baseline 1/N | +1.02% | 1% | +0.96% | +3.16% | +1.35% | +0.96% | +1.04% | -0.04% | 49.8% | 15 |
| ATTUALE real_love_corr | +0.73% | 1% | +0.48% | +3.28% | +0.94% | +0.48% | +0.68% | +0.06% | 51.7% | 12 |

_3 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +2.73% l'anno (P che l'attuale sia almeno pari: 1%). Turnover 63%; tasse vendendo tutto subito ≈ 4.92% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 1.9 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 625 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=5 in-sample), PBO = **0.74** e il vincitore in-sample finirebbe in mediana al percentile 18% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## Avvertenze

- Tutto è condizionato alla finestra storica sopra: nessun bootstrap crea crisi diverse da quelle presenti nei dati.
- `shrunk`/`views` cambiano solo le medie. Volatilità, correlazioni e code restano quelle storiche.
- I rendimenti sono nominali in EUR, al netto del TER, con ribilanciamento mensile gratuito e senza tasse sui ribilanciamenti.

_Report generato in 7s._
