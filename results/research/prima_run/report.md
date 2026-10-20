# Report ricerca portafoglio robusta

_Stato: **convergito** · aggiornato 2026-09-23 12:38 · 477 iterazioni · run `prima_run`_

## Impostazioni

- Universo (15): BTOP50, EXUS, GOLD, GOVH, HPRD, IWMO, IWVL, LGAP, MVOL, MWEQ, PRAM, SP5A, WEBN, WRDA, XDWS
- Finestra storica comune: **1999-01 → 2023-04** (292 mesi)
- Orizzonte 10 anni, blocchi 12 mesi, storie ricampionate a blocchi di 24 mesi
- γ (avversione al rischio): 2, 3, 5 · aggregazione tra mondi: **min**
- Mondi:
  - `hist`: history as-is
  - `shrunk`: means re-centred on equal Sharpe 0.3 (rf 2.0%)
  - `views`: equal Sharpe with views GOLD=0.1
  - `regime`: 4 equity x bond regimes, 50% balanced — blocchi per regime: equity+ bonds+ (disinflationary growth): 154; equity+ bonds- (reflation / overheating): 43; equity- bonds+ (deflationary bust): 72; equity- bonds- (stagflation / rate shock): 12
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
| 2 | libreria: interesting_point_low_vol: IWMO 30%, XDWS 30%, BTOP50 20%, GOLD 15%, HPRD 5% | +7.46% | +1.62% | 32% |
| 3 | ottimo puntuale γ=3 (storia reale): BTOP50 30%, XDWS 30%, PRAM 16%, GOVH 12%, GOLD 5%, HPRD 4%, LGAP 2% | +6.39% | +1.80% | 27% |
| 5 | ottimo puntuale γ=5 (storia reale): GOVH 29%, BTOP50 28%, XDWS 11%, PRAM 7%, GOLD 6%, SP5A 6%, IWMO 3%, WEBN 3%, LGAP 2% | +5.66% | +2.11% | 18% |
| (attuale) | ATTUALE real_love_corr: IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | +7.56% | -0.28% | 53% |

## γ = 2

**Raccomandato (il più semplice tra gli equivalenti): libreria: interesting_point_low_vol**  
IWMO 30%, XDWS 30%, BTOP50 20%, GOLD 15%, HPRD 5%

Pesi bagged ± dispersione tra iterazioni: BTOP50 24.6%±8.8%, PRAM 15.4%±10.9%, LGAP 11.2%±10.2%, GOLD 9.0%±10.2%, XDWS 8.3%±9.5%, SP5A 7.7%±9.5%, HPRD 6.7%±8.9%, IWMO 6.0%±8.3%, IWVL 4.5%±7.6%, GOVH 3.7%±6.7%, MWEQ 1.0%±2.2%, MVOL 0.5%±1.3%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=3 (arrotondato) | +4.40% | 100% | +4.89% | +6.31% | +5.17% | +4.89% | +5.43% | +1.73% | 30.3% | 10 |
| bagged γ=2 (arrotondato) | +4.39% | 65% | +4.92% | +6.50% | +5.15% | +4.92% | +5.50% | +1.15% | 38.1% | 10 |
| ottimo puntuale γ=2 (storia reale) | +4.37% | 53% | +5.09% | +6.36% | +5.20% | +5.09% | +5.63% | +1.27% | 35.9% | 6 |
| bagged γ=2 | +4.36% | 61% | +4.90% | +6.47% | +5.13% | +4.90% | +5.46% | +1.08% | 38.6% | 10 |
| bagged γ=3 | +4.36% | 29% | +4.89% | +6.26% | +5.14% | +4.89% | +5.36% | +1.63% | 31.1% | 10 |
| **libreria: interesting_point_low_vol** | +4.30% | 33% | +4.71% | +6.76% | +5.14% | +4.71% | +5.91% | +1.62% | 32.3%* | 5 |
| bagged γ=5 (arrotondato) | +4.27% | 26% | +4.76% | +5.91% | +5.05% | +4.76% | +5.11% | +2.24% | 21.2% | 10 |
| ottimo puntuale γ=3 (storia reale) | +4.26% | 33% | +4.99% | +6.00% | +5.12% | +4.99% | +5.29% | +1.80% | 26.8% | 7 |
| bagged γ=5 | +4.25% | 19% | +4.76% | +5.89% | +5.04% | +4.76% | +5.07% | +2.11% | 22.3% | 10 |
| ottimo puntuale γ=5 (storia reale) | +4.04% | 13% | +4.72% | +5.44% | +4.90% | +4.72% | +4.73% | +2.11% | 18.3% | 9 |
| ATTUALE real_love_corr | +3.77% | 21% | +4.27% | +6.30% | +4.46% | +4.27% | +4.38% | -0.28% | 53.1% | 12 |
| baseline inverse-vol | +3.75% | 11% | +4.11% | +5.58% | +4.56% | +4.44% | +4.11% | +0.47% | 40.2% | 15 |
| baseline 1/N | +3.65% | 19% | +4.32% | +5.83% | +4.46% | +4.32% | +4.32% | -0.52% | 51.4% | 15 |

_6 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +0.53% l'anno (P che l'attuale sia almeno pari: 21%). Turnover 60%; tasse vendendo tutto subito ≈ 4.68% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 9.0 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 606 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=2 in-sample), PBO = **0.92** e il vincitore in-sample finirebbe in mediana al percentile 2% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 3

**Raccomandato (il più semplice tra gli equivalenti): ottimo puntuale γ=3 (storia reale)**  
BTOP50 30%, XDWS 30%, PRAM 16%, GOVH 12%, GOLD 5%, HPRD 4%, LGAP 2%, SP5A 1%

Pesi bagged ± dispersione tra iterazioni: BTOP50 25.5%±7.7%, PRAM 12.3%±9.6%, GOVH 11.9%±9.9%, LGAP 9.8%±9.4%, GOLD 9.4%±10.0%, XDWS 8.8%±9.6%, SP5A 6.5%±8.2%, IWMO 5.2%±7.6%, HPRD 4.1%±6.6%, IWVL 3.8%±6.5%, MWEQ 0.9%±1.6%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=5 (arrotondato) | +4.01% | 100% | +4.47% | +5.63% | +4.76% | +4.47% | +4.84% | +2.24% | 21.2% | 10 |
| bagged γ=3 (arrotondato) | +3.98% | 56% | +4.42% | +5.85% | +4.70% | +4.42% | +4.99% | +1.73% | 30.3% | 10 |
| bagged γ=5 | +3.97% | 26% | +4.45% | +5.59% | +4.73% | +4.45% | +4.78% | +2.11% | 22.3% | 10 |
| bagged γ=3 | +3.94% | 49% | +4.40% | +5.79% | +4.66% | +4.40% | +4.92% | +1.63% | 31.1% | 10 |
| **ottimo puntuale γ=3 (storia reale)** | +3.91% | 47% | +4.60% | +5.62% | +4.74% | +4.60% | +4.94% | +1.80% | 26.8% | 7 |
| ottimo puntuale γ=2 (storia reale) | +3.84% | 45% | +4.50% | +5.79% | +4.61% | +4.50% | +5.10% | +1.27% | 35.9% | 6 |
| ottimo puntuale γ=5 (storia reale) | +3.83% | 9% | +4.48% | +5.21% | +4.66% | +4.48% | +4.51% | +2.11% | 18.3% | 9 |
| bagged γ=2 (arrotondato) | +3.81% | 43% | +4.25% | +5.86% | +4.48% | +4.25% | +4.88% | +1.15% | 38.1% | 10 |
| bagged γ=2 | +3.77% | 39% | +4.22% | +5.81% | +4.45% | +4.22% | +4.84% | +1.08% | 38.6% | 10 |
| baseline inverse-vol | +3.22% | 16% | +3.54% | +4.98% | +3.94% | +3.82% | +3.54% | +0.47% | 40.2% | 15 |
| ATTUALE real_love_corr | +2.79% | 13% | +3.14% | +5.20% | +3.32% | +3.14% | +3.33% | -0.28% | 53.1% | 12 |
| baseline 1/N | +2.77% | 13% | +3.28% | +4.83% | +3.42% | +3.28% | +3.37% | -0.52% | 51.4% | 15 |

_5 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +1.12% l'anno (P che l'attuale sia almeno pari: 13%). Turnover 53%; tasse vendendo tutto subito ≈ 4.13% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 3.8 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 606 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=3 in-sample), PBO = **0.91** e il vincitore in-sample finirebbe in mediana al percentile 2% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 5

**Raccomandato (il più semplice tra gli equivalenti): ottimo puntuale γ=5 (storia reale)**  
GOVH 29%, BTOP50 28%, XDWS 11%, PRAM 7%, GOLD 6%, SP5A 6%, IWMO 3%, WEBN 3%, LGAP 2%, MWEQ 2%, EXUS 1%, IWVL 1%, HPRD 1%

Pesi bagged ± dispersione tra iterazioni: BTOP50 25.4%±7.0%, GOVH 23.1%±7.3%, GOLD 10.0%±9.3%, LGAP 8.3%±8.9%, PRAM 7.7%±7.5%, XDWS 7.2%±8.5%, IWMO 4.6%±6.7%, SP5A 4.6%±6.7%, IWVL 3.0%±5.1%, HPRD 2.3%±4.6%, MWEQ 1.0%±1.9%, EXUS 0.7%±1.7%, WRDA 0.7%±1.2%, WEBN 0.7%±1.4%, MVOL 0.7%±1.3%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=5 (arrotondato) | +3.50% | 100% | +3.89% | +5.07% | +4.19% | +3.89% | +4.31% | +2.24% | 21.2% | 10 |
| bagged γ=5 | +3.43% | 10% | +3.83% | +5.01% | +4.13% | +3.83% | +4.23% | +2.11% | 22.3% | 10 |
| **ottimo puntuale γ=5 (storia reale)** | +3.41% | 37% | +4.01% | +4.76% | +4.19% | +4.01% | +4.08% | +2.11% | 18.3% | 9 |
| ottimo puntuale γ=3 (storia reale) | +3.21% | 19% | +3.82% | +4.89% | +3.98% | +3.82% | +4.24% | +1.80% | 26.8% | 7 |
| bagged γ=3 (arrotondato) | +3.16% | 13% | +3.47% | +4.95% | +3.77% | +3.47% | +4.14% | +1.73% | 30.3% | 10 |
| bagged γ=3 | +3.09% | 11% | +3.41% | +4.86% | +3.70% | +3.41% | +4.03% | +1.63% | 31.1% | 10 |
| ottimo puntuale γ=2 (storia reale) | +2.75% | 9% | +3.29% | +4.66% | +3.43% | +3.29% | +4.01% | +1.27% | 35.9% | 6 |
| bagged γ=2 (arrotondato) | +2.61% | 8% | +2.88% | +4.57% | +3.14% | +2.88% | +3.65% | +1.15% | 38.1% | 10 |
| bagged γ=2 | +2.55% | 7% | +2.81% | +4.50% | +3.08% | +2.81% | +3.58% | +1.08% | 38.6% | 10 |
| baseline inverse-vol | +2.12% | 5% | +2.37% | +3.74% | +2.63% | +2.50% | +2.37% | +0.47% | 40.2% | 15 |
| baseline 1/N | +0.83% | 2% | +1.05% | +2.77% | +1.14% | +1.05% | +1.43% | -0.52% | 51.4% | 15 |
| ATTUALE real_love_corr | +0.62% | 1% | +0.71% | +2.94% | +0.74% | +0.71% | +1.18% | -0.28% | 53.1% | 12 |

_3 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +2.79% l'anno (P che l'attuale sia almeno pari: 1%). Turnover 54%; tasse vendendo tutto subito ≈ 4.19% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 1.6 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 606 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=5 in-sample), PBO = **0.86** e il vincitore in-sample finirebbe in mediana al percentile 3% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## Avvertenze

- Tutto è condizionato alla finestra storica sopra: nessun bootstrap crea crisi diverse da quelle presenti nei dati.
- `shrunk`/`views` cambiano solo le medie. Volatilità, correlazioni e code restano quelle storiche.
- I rendimenti sono nominali in EUR, al netto del TER, con ribilanciamento mensile gratuito e senza tasse sui ribilanciamenti.

_Report generato in 6s._
