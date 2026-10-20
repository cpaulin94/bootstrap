# Proposte per fascia di rendimento

_Generato 2026-09-23 16:45 · run `fasce_6_9`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤15%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni nella simulazione sulla storia reale (block bootstrap 12 mesi). Rischio minimizzato: **drawdown massimo nel 2% peggiore**
- Proposte nella stessa fascia distanti almeno **30%** (quota di portafoglio da spostare per passare dall'una all'altra)

## Come leggere le colonne

- **mediano / 5% peggiore / drawdown**: storia reale, 10.000 simulazioni con un seed nuovo e drawdown mese per mese.
- **mediano se medie neutre**: stesso portafoglio, ma con tutti gli asset allo stesso Sharpe. È il rendimento che resta se il vantaggio di alcuni asset nel 1999–2026 non si ripete. Molto più basso del mediano storico = rendimento dipendente dal periodo.
- **storie alternative**: mediana e intervallo 10–90% su 100 storie ricampionate. Dice quanto sono solidi i numeri.
- **da attuale**: quota di portafoglio da spostare rispetto al portafoglio attuale.

## Portafoglio attuale: real_love_corr

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| attuale | IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | **8.05%** | +0.4% | **51%** | 5.2% | 7.3% [4.2%–10.4%] | 44% | 0% |

## Fascia 6.0% – 6.5%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | GOVH 30%, XDWS 26%, BTOP50 15%, GOLD 15%, HPRD 5%, LGAP 5%, MWEQ 3% | **5.96%** | +2.5% | **18%** | 4.9% | 5.9% [4.5%–7.4%] | 13% | 58% |
| 2 | GOVH 29%, LGAP 14%, GOLD 14%, BTOP50 13%, MVOL 9%, XDWS 4%, WRDA 4%, EXUS 3%, WEBN 3%, IWMO 3%, HPRD 2% | **6.19%** | +2.2% | **23%** | 5.0% | 5.8% [4.4%–7.6%] | 17% | 63% |
| 3 | GOVH 30%, MWEQ 15%, BTOP50 15%, GOLD 15%, IWMO 7%, IWVL 7%, XDWS 4%, PRAM 3%, MVOL 3% | **6.39%** | +2.5% | **21%** | 4.9% | 6.1% [4.6%–7.7%] | 15% | 51% |

_Distanza minima tra le proposte: 31%. Proposte trovate: 3 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 6.5% – 7.0%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | GOVH 30%, GOLD 15%, BTOP50 15%, PRAM 9%, IWVL 8%, LGAP 5%, IWMO 4%, XDWS 4%, MVOL 4%, MWEQ 3%, WRDA 1% | **6.45%** | +2.5% | **22%** | 4.9% | 6.1% [4.7%–7.9%] | 16% | 48% |
| 2 | GOVH 30%, XDWS 17%, LGAP 15%, GOLD 15%, BTOP50 10%, SP5A 9%, PRAM 4% | **6.45%** | +2.5% | **22%** | 5.1% | 6.3% [4.8%–7.9%] | 16% | 60% |
| 3 | GOVH 30%, IWMO 30%, BTOP50 15%, GOLD 15%, LGAP 10% | **6.73%** | +2.4% | **22%** | 4.9% | 6.5% [4.7%–8.4%] | 17% | 64% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 3 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 7.0% – 7.5%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | GOVH 21%, GOLD 15%, BTOP50 13%, SP5A 12%, LGAP 9%, MVOL 8%, MWEQ 6%, IWVL 6%, IWMO 4%, PRAM 4%, WRDA 1% | **7.03%** | +2.1% | **29%** | 5.1% | 6.8% [4.7%–8.8%] | 23% | 55% |
| 2 | IWMO 29%, GOVH 28%, GOLD 15%, BTOP50 14%, PRAM 8%, IWVL 3% | **6.92%** | +2.3% | **25%** | 4.8% | 6.6% [4.7%–8.6%] | 19% | 54% |
| 3 | IWVL 25%, GOVH 24%, GOLD 15%, BTOP50 15%, SP5A 8%, XDWS 4%, WEBN 3%, PRAM 2%, HPRD 2%, MVOL 1% | **7.00%** | +2.4% | **27%** | 5.0% | 6.5% [4.8%–8.4%] | 21% | 56% |
| 4 | GOVH 23%, MVOL 19%, IWMO 17%, GOLD 15%, BTOP50 7%, XDWS 6%, PRAM 5%, LGAP 3%, HPRD 3%, MWEQ 1% | **6.96%** | +2.0% | **30%** | 5.0% | 6.8% [4.7%–8.7%] | 23% | 49% |

_Distanza minima tra le proposte: 31%. Proposte trovate: 4 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Fascia 7.5% – 8.0%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | XDWS 18%, GOLD 15%, BTOP50 15%, IWMO 12%, IWVL 12%, GOVH 11%, PRAM 10%, MVOL 4%, LGAP 1% | **7.48%** | +2.1% | **33%** | 5.2% | 7.1% [5.1%–9.5%] | 25% | 33% |
| 2 | GOVH 19%, LGAP 15%, GOLD 15%, SP5A 13%, PRAM 13%, XDWS 9%, IWMO 7%, BTOP50 7% | **7.47%** | +1.9% | **35%** | 5.3% | 7.2% [4.9%–9.6%] | 27% | 47% |
| 3 | SP5A 27%, GOVH 17%, GOLD 15%, HPRD 12%, PRAM 10%, BTOP50 9%, MWEQ 3%, WEBN 2%, MVOL 1% | **7.50%** | +1.7% | **35%** | 5.3% | 7.3% [4.7%–9.4%] | 28% | 54% |
| 4 | IWMO 25%, GOVH 21%, SP5A 17%, GOLD 14%, BTOP50 10%, PRAM 5%, HPRD 3%, XDWS 2% | **7.50%** | +2.0% | **33%** | 5.1% | 7.3% [4.9%–9.8%] | 26% | 53% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 4 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Fascia 8.0% – 8.5%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | XDWS 24%, IWMO 24%, GOLD 15%, BTOP50 15%, PRAM 7%, SP5A 6%, HPRD 4%, GOVH 2%, LGAP 2%, WRDA 1% | **7.97%** | +1.8% | **38%** | 5.5% | 7.8% [5.1%–10.3%] | 30% | 46% |
| 2 | IWVL 24%, IWMO 15%, GOLD 15%, BTOP50 14%, SP5A 14%, GOVH 10%, LGAP 3%, PRAM 2%, XDWS 1%, HPRD 1% | **8.04%** | +1.8% | **38%** | 5.2% | 7.6% [4.9%–10.0%] | 30% | 44% |
| 3 | IWVL 15%, XDWS 14%, GOLD 14%, IWMO 13%, PRAM 10%, GOVH 10%, BTOP50 8%, LGAP 6%, MVOL 4%, SP5A 3%, WRDA 1% | **7.92%** | +1.7% | **40%** | 5.3% | 7.5% [4.9%–10.1%] | 32% | 26% |
| 4 | SP5A 24%, GOLD 15%, IWMO 13%, GOVH 10%, PRAM 7%, BTOP50 7%, MVOL 7%, XDWS 6%, HPRD 4%, IWVL 4%, MWEQ 2% | **8.01%** | +1.5% | **41%** | 5.4% | 7.8% [4.8%–10.3%] | 33% | 43% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 4 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Fascia 8.5% – 9.0%

| # | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|
| 1 | IWMO 20%, PRAM 17%, GOLD 15%, BTOP50 14%, SP5A 11%, IWVL 10%, XDWS 8%, HPRD 1%, MVOL 1% | **8.42%** | +1.5% | **43%** | 5.4% | 8.1% [5.2%–11.0%] | 35% | 41% |
| 2 | IWVL 23%, IWMO 20%, GOLD 15%, BTOP50 15%, LGAP 10%, HPRD 9%, SP5A 6%, GOVH 1% | **8.48%** | +1.5% | **43%** | 5.4% | 8.0% [4.9%–10.7%] | 36% | 46% |
| 3 | IWMO 28%, SP5A 23%, GOLD 15%, BTOP50 14%, LGAP 12%, XDWS 7% | **8.50%** | +1.5% | **43%** | 5.5% | 8.3% [5.2%–11.2%] | 34% | 64% |
| 4 | IWVL 28%, SP5A 18%, GOLD 15%, BTOP50 14%, PRAM 14%, LGAP 7%, GOVH 2%, XDWS 2% | **8.42%** | +1.4% | **45%** | 5.4% | 7.9% [5.1%–10.6%] | 36% | 55% |

_Distanza minima tra le proposte: 31%. Proposte trovate: 4 di 4 (se meno, non esistono altre alternative abbastanza diverse)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
