# Report ricerca portafoglio robusta

_Stato: **convergito** · aggiornato 2026-09-23 12:59 · 469 iterazioni · run `run_dati_corretti`_

## Impostazioni

- Universo (15): BTOP50, EXUS, GOLD, GOVH, HPRD, IWMO, IWVL, LGAP, MVOL, MWEQ, PRAM, SP5A, WEBN, WRDA, XDWS
- Finestra storica comune: **1999-01 → 2025-05** (317 mesi)
- Orizzonte 10 anni, blocchi 12 mesi, storie ricampionate a blocchi di 24 mesi
- γ (avversione al rischio): 2, 3, 5 · aggregazione tra mondi: **min**
- Mondi:
  - `hist`: history as-is
  - `shrunk`: means re-centred on equal Sharpe 0.3 (rf 2.0%)
  - `views`: equal Sharpe with views GOLD=0.1
  - `regime`: 4 equity x bond regimes, 50% balanced — blocchi per regime: equity+ bonds+ (disinflationary growth): 167; equity+ bonds- (reflation / overheating): 54; equity- bonds+ (deflationary bust): 72; equity- bonds- (stagflation / rate shock): 13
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
| 2 | bagged γ=3: BTOP50 27%, PRAM 12%, GOLD 11%, XDWS 9%, LGAP 9%, GOVH 8%, SP5A 8%, IWVL 5%, IWMO 5%, HPRD 3% | +6.84% | +1.64% | 31% |
| 3 | bagged γ=5: BTOP50 27%, GOVH 20%, GOLD 12%, XDWS 7%, LGAP 7%, PRAM 7%, SP5A 6%, IWVL 4%, IWMO 4% | +6.26% | +2.10% | 23% |
| 5 | bagged γ=5 (arrotondato): BTOP50 28%, GOVH 21%, GOLD 13%, LGAP 8%, XDWS 8%, PRAM 7%, SP5A 6%, IWVL 5%, IWMO 4% | +6.23% | +2.32% | 20% |
| (attuale) | ATTUALE real_love_corr: IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | +7.67% | -0.33% | 52% |

## γ = 2

**Raccomandato (il più semplice tra gli equivalenti): bagged γ=3**  
BTOP50 27%, PRAM 12%, GOLD 11%, XDWS 9%, LGAP 9%, GOVH 8%, SP5A 8%, IWVL 5%, IWMO 5%, HPRD 3%, MWEQ 1%, WRDA 1%, WEBN 1%

Pesi bagged ± dispersione tra iterazioni: BTOP50 26.5%±6.8%, PRAM 13.7%±10.8%, LGAP 10.5%±9.6%, GOLD 10.2%±10.7%, SP5A 9.3%±10.1%, XDWS 7.8%±9.5%, IWMO 5.8%±8.7%, IWVL 5.6%±8.3%, HPRD 5.1%±8.0%, GOVH 2.3%±5.3%, MWEQ 1.1%±2.4%, WEBN 0.7%±1.4%, WRDA 0.6%±1.6%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=2 (arrotondato) | +4.46% | 100% | +4.84% | +6.61% | +5.22% | +4.84% | +5.47% | +1.34% | 36.6% | 10 |
| bagged γ=3 (arrotondato) | +4.44% | 31% | +4.82% | +6.36% | +5.20% | +4.82% | +5.37% | +1.74% | 30.0% | 10 |
| **bagged γ=3** | +4.41% | 25% | +4.81% | +6.37% | +5.19% | +4.81% | +5.33% | +1.64% | 31.3% | 10 |
| bagged γ=2 | +4.41% | 11% | +4.84% | +6.54% | +5.19% | +4.84% | +5.37% | +1.21% | 37.3% | 10 |
| bagged γ=5 (arrotondato) | +4.32% | 27% | +4.63% | +5.98% | +5.08% | +4.63% | +5.16% | +2.32% | 20.2% | 9 |
| bagged γ=5 | +4.28% | 23% | +4.66% | +5.98% | +5.07% | +4.66% | +5.06% | +2.10% | 22.7% | 9 |
| ottimo puntuale γ=2 (storia reale) | +4.20% | 37% | +4.99% | +6.06% | +5.12% | +5.08% | +4.99% | +0.69% | 39.0% | 7 |
| ottimo puntuale γ=3 (storia reale) | +4.13% | 11% | +4.78% | +5.65% | +5.02% | +4.97% | +4.78% | +1.31% | 28.4% | 7 |
| ottimo puntuale γ=5 (storia reale) | +4.05% | 15% | +4.63% | +5.42% | +4.92% | +4.71% | +4.63% | +1.89% | 19.5% | 9 |
| baseline inverse-vol | +3.64% | 5% | +4.02% | +5.70% | +4.60% | +4.41% | +4.02% | +0.42% | 40.3% | 15 |
| ATTUALE real_love_corr | +3.64% | 11% | +4.20% | +6.41% | +4.49% | +4.20% | +4.23% | -0.33% | 51.9% | 12 |
| baseline 1/N | +3.62% | 5% | +4.23% | +6.02% | +4.53% | +4.32% | +4.23% | -0.44% | 50.3% | 15 |

_4 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +0.78% l'anno (P che l'attuale sia almeno pari: 11%). Turnover 42%; tasse vendendo tutto subito ≈ 3.29% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 4.3 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 598 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=2 in-sample), PBO = **0.75** e il vincitore in-sample finirebbe in mediana al percentile 12% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 3

**Raccomandato (il più semplice tra gli equivalenti): bagged γ=5**  
BTOP50 27%, GOVH 20%, GOLD 12%, XDWS 7%, LGAP 7%, PRAM 7%, SP5A 6%, IWVL 4%, IWMO 4%, HPRD 2%, MWEQ 1%, EXUS 1%, WRDA 1%, WEBN 1%, MVOL 1%

Pesi bagged ± dispersione tra iterazioni: BTOP50 27.1%±6.1%, PRAM 11.6%±9.8%, GOLD 11.0%±10.4%, XDWS 9.1%±10.1%, LGAP 8.9%±8.8%, GOVH 8.4%±8.6%, SP5A 7.7%±9.0%, IWVL 5.1%±7.7%, IWMO 4.9%±7.5%, HPRD 3.2%±6.2%, MWEQ 1.0%±2.0%, WRDA 0.6%±1.0%, WEBN 0.6%±0.9%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| bagged γ=5 (arrotondato) | +4.06% | 100% | +4.35% | +5.70% | +4.81% | +4.35% | +4.89% | +2.32% | 20.2% | 9 |
| bagged γ=3 (arrotondato) | +4.04% | 59% | +4.38% | +5.90% | +4.77% | +4.38% | +4.92% | +1.74% | 30.0% | 10 |
| **bagged γ=5** | +4.00% | 46% | +4.36% | +5.66% | +4.77% | +4.36% | +4.75% | +2.10% | 22.7% | 9 |
| bagged γ=3 | +3.99% | 55% | +4.34% | +5.88% | +4.73% | +4.34% | +4.86% | +1.64% | 31.3% | 10 |
| bagged γ=2 (arrotondato) | +3.92% | 49% | +4.25% | +5.98% | +4.63% | +4.25% | +4.87% | +1.34% | 36.6% | 10 |
| bagged γ=2 | +3.86% | 43% | +4.23% | +5.89% | +4.58% | +4.23% | +4.76% | +1.21% | 37.3% | 10 |
| ottimo puntuale γ=5 (storia reale) | +3.82% | 19% | +4.38% | +5.16% | +4.68% | +4.46% | +4.38% | +1.89% | 19.5% | 9 |
| ottimo puntuale γ=3 (storia reale) | +3.77% | 39% | +4.39% | +5.25% | +4.64% | +4.58% | +4.39% | +1.31% | 28.4% | 7 |
| ottimo puntuale γ=2 (storia reale) | +3.63% | 39% | +4.36% | +5.41% | +4.50% | +4.46% | +4.36% | +0.69% | 39.0% | 7 |
| baseline inverse-vol | +3.13% | 11% | +3.41% | +5.07% | +4.00% | +3.81% | +3.41% | +0.42% | 40.3% | 15 |
| baseline 1/N | +2.80% | 12% | +3.24% | +5.00% | +3.57% | +3.35% | +3.24% | -0.44% | 50.3% | 15 |
| ATTUALE real_love_corr | +2.72% | 13% | +3.13% | +5.28% | +3.44% | +3.14% | +3.13% | -0.33% | 51.9% | 12 |

_4 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +1.28% l'anno (P che l'attuale sia almeno pari: 13%). Turnover 50%; tasse vendendo tutto subito ≈ 3.87% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 3.1 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 598 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=3 in-sample), PBO = **0.73** e il vincitore in-sample finirebbe in mediana al percentile 19% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## γ = 5

**Raccomandato (il più semplice tra gli equivalenti): bagged γ=5 (arrotondato)**  
BTOP50 28%, GOVH 21%, GOLD 13%, LGAP 8%, XDWS 8%, PRAM 7%, SP5A 6%, IWVL 5%, IWMO 4%

Pesi bagged ± dispersione tra iterazioni: BTOP50 26.6%±5.9%, GOVH 19.8%±8.4%, GOLD 11.9%±9.9%, XDWS 7.2%±8.2%, LGAP 7.1%±7.7%, PRAM 7.0%±7.1%, SP5A 5.7%±7.3%, IWVL 4.4%±6.4%, IWMO 4.0%±6.3%, HPRD 1.8%±4.2%, MWEQ 1.3%±2.3%, EXUS 0.9%±2.0%, WRDA 0.9%±1.4%, WEBN 0.8%±1.3%, MVOL 0.6%±0.9%

| portafoglio | score medio (storie ricamp.) | P(≥ migliore) | score storia reale | CE hist | CE shrunk | CE views | CE regime | p5 rend. (hist) | maxDD p2 (hist, mensile) | n. asset ≥2% |
|---|---|---|---|---|---|---|---|---|---|---|
| **bagged γ=5 (arrotondato)** | +3.56% | 100% | +3.82% | +5.14% | +4.27% | +3.82% | +4.35% | +2.32% | 20.2% | 9 |
| bagged γ=5 | +3.45% | 19% | +3.76% | +5.03% | +4.17% | +3.76% | +4.15% | +2.10% | 22.7% | 9 |
| ottimo puntuale γ=5 (storia reale) | +3.37% | 28% | +3.89% | +4.65% | +4.19% | +3.98% | +3.89% | +1.89% | 19.5% | 9 |
| bagged γ=3 (arrotondato) | +3.23% | 20% | +3.51% | +4.98% | +3.89% | +3.51% | +4.02% | +1.74% | 30.0% | 10 |
| bagged γ=3 | +3.15% | 16% | +3.42% | +4.90% | +3.80% | +3.42% | +3.90% | +1.64% | 31.3% | 10 |
| ottimo puntuale γ=3 (storia reale) | +3.07% | 19% | +3.60% | +4.45% | +3.88% | +3.83% | +3.60% | +1.31% | 28.4% | 7 |
| bagged γ=2 (arrotondato) | +2.84% | 14% | +3.06% | +4.71% | +3.42% | +3.06% | +3.60% | +1.34% | 36.6% | 10 |
| bagged γ=2 | +2.76% | 12% | +3.01% | +4.59% | +3.35% | +3.01% | +3.47% | +1.21% | 37.3% | 10 |
| ottimo puntuale γ=2 (storia reale) | +2.47% | 5% | +3.03% | +4.08% | +3.25% | +3.21% | +3.03% | +0.69% | 39.0% | 7 |
| baseline inverse-vol | +2.05% | 6% | +2.11% | +3.73% | +2.75% | +2.51% | +2.11% | +0.42% | 40.3% | 15 |
| baseline 1/N | +1.01% | 2% | +1.05% | +2.77% | +1.52% | +1.13% | +1.05% | -0.44% | 50.3% | 15 |
| ATTUALE real_love_corr | +0.73% | 1% | +0.62% | +2.85% | +1.17% | +0.62% | +0.72% | -0.33% | 51.9% | 12 |

_1 portafogli equivalenti su 129 candidati. * = drawdown misurato a fine blocco (sottostima).
_
**Cambio da real_love_corr**: vantaggio medio +2.83% l'anno (P che l'attuale sia almeno pari: 1%). Turnover 53%; tasse vendendo tutto subito ≈ 4.13% del patrimonio (con plusvalenze latenti al 30%) → recuperate in 1.5 anni. Se ci arrivi coi nuovi versamenti il costo fiscale è zero.

Diagnostica overfitting (CSCV su 598 candidati): se si scegliesse il migliore guardando **solo la storia** (CE γ=5 in-sample), PBO = **0.69** e il vincitore in-sample finirebbe in mediana al percentile 24% out-of-sample. PBO vicino a 0 vuol dire che scegliere sulla storia funziona, 0.5 o più che non funziona. È per questo che il bot non sceglie così.

## Avvertenze

- Tutto è condizionato alla finestra storica sopra: nessun bootstrap crea crisi diverse da quelle presenti nei dati.
- `shrunk`/`views` cambiano solo le medie. Volatilità, correlazioni e code restano quelle storiche.
- I rendimenti sono nominali in EUR, al netto del TER, con ribilanciamento mensile gratuito e senza tasse sui ribilanciamenti.

_Report generato in 6s._
