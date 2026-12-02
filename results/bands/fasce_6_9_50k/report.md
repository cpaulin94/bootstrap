# Proposte per fascia di rendimento

_Generato 2026-09-23 17:37 · run `fasce_6_9_50k`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤15%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni nella simulazione sulla storia reale (block bootstrap 12 mesi). Rischio minimizzato: **drawdown massimo nel 2% peggiore**
- Proposte nella stessa fascia distanti almeno **30%** (quota di portafoglio da spostare per passare dall'una all'altra)

## Come leggere le colonne

- **mediano / 5% peggiore / drawdown**: storia reale, 50,000 simulazioni per portafoglio con un seed nuovo, drawdown mese per mese. Anche la ricerca usa 50,000 simulazioni per ogni candidato.
- **tipi eff.**: numero effettivo di classi di asset, cioè l'esponenziale dell'entropia di Shannon dei pesi sommati per classe (`TYPE` in `TER_table.csv`; le cinque azionarie globali SP5A/WEBN/MWEQ/EXUS/WRDA contano come una sola classe). Vale 1 con una sola classe e k con k classi in parti uguali. **Dentro ogni fascia le proposte sono ordinate per tipi eff. decrescente.** La colonna **#R** è invece la posizione per rischio (1 = il meno rischioso della fascia).
- **mediano se medie neutre**: stesso portafoglio, ma con tutti gli asset allo stesso Sharpe. È il rendimento che resta se il vantaggio di alcuni asset nel 1999–2026 non si ripete. Molto più basso del mediano storico = rendimento dipendente dal periodo.
- **storie alternative**: mediana e intervallo 10–90% su 100 storie ricampionate. Dice quanto sono solidi i numeri.
- **da attuale**: quota di portafoglio da spostare rispetto al portafoglio attuale.

## Portafoglio attuale: real_love_corr

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| attuale | **8.45** | IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | **7.93%** | +0.2% | **51%** | 5.2% | 7.3% [4.2%–10.4%] | 44% | 0% |

## Fascia 6.0% – 6.5%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 5 | **6.94** | GOVH 29%, SP5A 15%, GOLD 13%, BTOP50 13%, MVOL 9%, XDWS 9%, PRAM 8%, IWVL 1% | **6.33%** | +2.4% | **22%** | 4.9% | 6.2% [4.8%–7.6%] | 16% | 59% |
| 6 | **6.75** | GOVH 30%, IWMO 20%, BTOP50 15%, GOLD 15%, HPRD 7%, IWVL 4%, XDWS 3%, SP5A 1%, WRDA 1%, LGAP 1%, PRAM 1% | **6.51%** | +2.4% | **21%** | 4.9% | 6.3% [4.6%–8.0%] | 16% | 48% |
| 1 | **6.57** | GOVH 30%, XDWS 16%, GOLD 15%, BTOP50 15%, LGAP 11%, IWMO 4%, MVOL 4%, MWEQ 3%, WEBN 2% | **6.09%** | +2.6% | **18%** | 4.9% | 6.0% [4.6%–7.4%] | 13% | 60% |
| 2 | **5.58** | GOVH 30%, MVOL 21%, GOLD 15%, BTOP50 15%, IWVL 14%, XDWS 4% | **6.10%** | +2.4% | **19%** | 4.7% | 5.9% [4.7%–7.2%] | 14% | 63% |
| 3 | **5.46** | GOVH 30%, MWEQ 23%, GOLD 15%, BTOP50 15%, XDWS 7%, PRAM 4%, HPRD 3%, SP5A 3% | **6.19%** | +2.4% | **21%** | 4.9% | 5.9% [4.6%–7.5%] | 16% | 57% |
| 4 | **4.83** | GOVH 30%, WEBN 23%, BTOP50 15%, GOLD 15%, SP5A 7%, XDWS 3%, MWEQ 2%, MVOL 1%, LGAP 1%, EXUS 1% | **6.16%** | +2.2% | **22%** | 4.9% | 6.1% [4.6%–7.7%] | 16% | 72% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 3 | **7.35** | XDWS 21%, GOVH 20%, GOLD 15%, BTOP50 14%, MVOL 11%, PRAM 9%, WEBN 4%, SP5A 4%, LGAP 2% | **6.56%** | +2.3% | **25%** | 5.1% | 6.5% [4.8%–8.2%] | 19% | 56% |
| 5 | **6.96** | GOVH 27%, LGAP 21%, GOLD 14%, BTOP50 14%, SP5A 8%, IWVL 5%, XDWS 4%, PRAM 2%, WRDA 1%, HPRD 1% | **6.59%** | +2.3% | **25%** | 5.1% | 6.3% [4.8%–8.2%] | 19% | 62% |
| 1 | **6.96** | GOVH 30%, GOLD 15%, BTOP50 14%, IWMO 14%, IWVL 13%, XDWS 4%, HPRD 3%, MWEQ 3%, SP5A 1%, MVOL 1%, LGAP 1% | **6.57%** | +2.6% | **21%** | 4.8% | 6.3% [4.7%–8.0%] | 16% | 43% |
| 6 | **6.28** | GOVH 29%, PRAM 16%, GOLD 15%, BTOP50 14%, HPRD 13%, SP5A 9%, MVOL 2%, LGAP 1% | **6.54%** | +2.1% | **25%** | 5.0% | 6.1% [4.6%–8.1%] | 19% | 55% |
| 4 | **5.62** | GOVH 29%, XDWS 25%, IWVL 21%, GOLD 15%, BTOP50 5%, PRAM 2%, IWMO 1%, MWEQ 1% | **6.67%** | +2.4% | **26%** | 4.9% | 6.3% [5.1%–8.0%] | 20% | 51% |
| 2 | **5.60** | GOVH 30%, SP5A 22%, GOLD 15%, XDWS 14%, BTOP50 11%, PRAM 5%, IWVL 1% | **6.53%** | +2.6% | **23%** | 5.0% | 6.6% [5.0%–8.1%] | 17% | 60% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.95** | GOVH 18%, GOLD 15%, BTOP50 13%, IWVL 12%, XDWS 12%, IWMO 11%, MVOL 6%, MWEQ 3%, HPRD 2%, LGAP 2%, PRAM 1%, SP5A 1%, EXUS 1% | **7.03%** | +2.2% | **29%** | 5.1% | 6.8% [4.9%–8.9%] | 23% | 35% |
| 4 | **8.68** | GOVH 25%, GOLD 15%, SP5A 13%, PRAM 8%, BTOP50 8%, LGAP 6%, HPRD 5%, IWMO 5%, IWVL 4%, XDWS 4%, MVOL 3%, WEBN 2%, MWEQ 1% | **7.00%** | +2.0% | **30%** | 5.1% | 6.8% [4.8%–8.9%] | 24% | 48% |
| 3 | **6.54** | IWVL 29%, GOVH 26%, GOLD 15%, XDWS 9%, BTOP50 7%, HPRD 6%, SP5A 3%, IWMO 3% | **7.14%** | +2.2% | **30%** | 4.9% | 6.7% [5.0%–8.8%] | 24% | 47% |
| 5 | **6.00** | IWMO 23%, XDWS 21%, GOVH 20%, GOLD 13%, BTOP50 10%, WEBN 6%, SP5A 5% | **7.02%** | +2.1% | **30%** | 5.0% | 7.1% [4.8%–9.4%] | 23% | 52% |
| 6 | **5.97** | GOVH 27%, SP5A 23%, XDWS 17%, GOLD 15%, IWVL 8%, IWMO 3%, BTOP50 2%, HPRD 1%, EXUS 1% | **7.01%** | +2.2% | **30%** | 5.0% | 7.0% [4.9%–8.9%] | 23% | 53% |
| 2 | **5.90** | IWMO 28%, GOVH 26%, GOLD 15%, BTOP50 13%, IWVL 7%, PRAM 7%, WEBN 1%, XDWS 1% | **7.03%** | +2.3% | **26%** | 4.8% | 6.7% [4.7%–8.8%] | 20% | 51% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 3 | **8.88** | IWMO 20%, GOLD 15%, XDWS 12%, GOVH 12%, BTOP50 11%, IWVL 10%, MVOL 6%, LGAP 3%, WRDA 3%, MWEQ 2%, PRAM 2%, SP5A 2% | **7.55%** | +1.9% | **35%** | 5.2% | 7.3% [4.9%–9.8%] | 28% | 34% |
| 4 | **8.22** | GOVH 18%, IWMO 17%, GOLD 14%, PRAM 12%, SP5A 11%, XDWS 10%, BTOP50 8%, HPRD 5%, IWVL 2%, WEBN 1% | **7.52%** | +1.9% | **35%** | 5.2% | 7.4% [4.9%–9.8%] | 27% | 35% |
| 1 | **7.61** | XDWS 25%, GOLD 15%, BTOP50 15%, IWVL 13%, PRAM 12%, GOVH 7%, IWMO 7%, MVOL 3% | **7.54%** | +2.1% | **34%** | 5.3% | 7.2% [5.3%–9.7%] | 27% | 39% |
| 6 | **7.04** | SP5A 24%, GOLD 15%, GOVH 13%, BTOP50 13%, IWVL 7%, PRAM 7%, WRDA 5%, IWMO 5%, MWEQ 3%, MVOL 2%, XDWS 2%, LGAP 1% | **7.51%** | +1.8% | **35%** | 5.2% | 7.4% [4.9%–9.5%] | 28% | 52% |
| 2 | **6.96** | XDWS 28%, LGAP 18%, GOLD 15%, BTOP50 14%, IWMO 8%, MVOL 6%, SP5A 5%, GOVH 3%, WRDA 2% | **7.52%** | +1.8% | **35%** | 5.5% | 7.5% [5.1%–9.8%] | 29% | 61% |
| 5 | **4.37** | IWMO 28%, IWVL 28%, GOVH 26%, GOLD 15%, BTOP50 4% | **7.61%** | +1.9% | **35%** | 4.8% | 7.1% [4.8%–9.6%] | 27% | 54% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 5 | **8.01** | SP5A 27%, BTOP50 15%, GOLD 14%, IWMO 11%, MVOL 9%, LGAP 9%, XDWS 6%, PRAM 3%, IWVL 3%, HPRD 1%, GOVH 1% | **8.02%** | +1.4% | **41%** | 5.5% | 8.0% [4.9%–10.4%] | 33% | 61% |
| 2 | **7.95** | IWVL 22%, SP5A 19%, GOLD 14%, BTOP50 11%, XDWS 11%, IWMO 7%, GOVH 7%, PRAM 3%, HPRD 2%, MVOL 2% | **8.02%** | +1.7% | **40%** | 5.3% | 7.9% [4.9%–10.3%] | 32% | 45% |
| 1 | **7.63** | IWMO 28%, GOLD 15%, BTOP50 14%, XDWS 14%, SP5A 8%, LGAP 5%, IWVL 4%, HPRD 4%, GOVH 3%, PRAM 2%, WRDA 1% | **8.02%** | +1.7% | **38%** | 5.4% | 7.9% [5.1%–10.6%] | 31% | 45% |
| 6 | **5.61** | SP5A 29%, XDWS 17%, PRAM 15%, GOLD 15%, BTOP50 15%, MWEQ 4%, LGAP 2%, IWVL 1% | **8.03%** | +1.7% | **40%** | 5.6% | 7.9% [5.2%–10.4%] | 32% | 56% |
| 3 | **5.54** | XDWS 30%, IWMO 18%, IWVL 16%, GOLD 15%, BTOP50 15%, PRAM 6% | **8.02%** | +1.9% | **38%** | 5.4% | 7.8% [5.2%–10.5%] | 31% | 45% |
| 4 | **5.23** | IWMO 30%, IWVL 27%, GOLD 15%, BTOP50 15%, GOVH 10%, XDWS 3% | **8.02%** | +1.9% | **37%** | 5.1% | 7.7% [4.9%–10.2%] | 30% | 50% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.5% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|
| 2 | **6.93** | IWMO 25%, SP5A 20%, GOLD 15%, PRAM 11%, BTOP50 10%, XDWS 7%, IWVL 4%, MWEQ 3%, HPRD 2%, GOVH 1% | **8.52%** | +1.2% | **45%** | 5.4% | 8.3% [5.1%–11.4%] | 36% | 46% |
| 5 | **6.73** | PRAM 27%, IWMO 22%, GOLD 15%, BTOP50 10%, IWVL 10%, WEBN 6%, XDWS 6%, MVOL 2%, MWEQ 1% | **8.50%** | +0.9% | **48%** | 5.4% | 8.0% [4.8%–11.5%] | 40% | 47% |
| 4 | **6.60** | XDWS 28%, IWMO 26%, GOLD 15%, IWVL 12%, LGAP 7%, HPRD 5%, PRAM 3%, BTOP50 2%, MVOL 1%, WEBN 1% | **8.52%** | +1.2% | **46%** | 5.5% | 8.3% [4.9%–11.3%] | 38% | 42% |
| 6 | **6.51** | SP5A 27%, XDWS 24%, GOLD 15%, IWMO 9%, PRAM 9%, IWVL 7%, LGAP 6%, BTOP50 2% | **8.58%** | +1.2% | **47%** | 5.6% | 8.5% [5.1%–11.2%] | 39% | 48% |
| 1 | **5.91** | IWMO 27%, IWVL 25%, GOLD 15%, BTOP50 14%, XDWS 9%, SP5A 7%, LGAP 2% | **8.50%** | +1.5% | **43%** | 5.3% | 8.2% [5.0%–10.9%] | 35% | 49% |
| 3 | **5.42** | IWVL 28%, SP5A 27%, GOLD 15%, BTOP50 15%, PRAM 11%, IWMO 2% | **8.50%** | +1.4% | **44%** | 5.4% | 8.1% [5.0%–10.6%] | 36% | 61% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
