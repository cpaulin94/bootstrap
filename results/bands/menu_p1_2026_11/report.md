# Proposte per fascia di rendimento

_Generato 2026-11-25 12:16 · run `menu_p1_2026_11`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤15%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni nella simulazione sulla storia reale (block bootstrap 12 mesi). Rischio minimizzato: **CAGR a 10 anni dell'1% peggiore** (massimizzato)
- Proposte nella stessa fascia distanti almeno **30%** (quota di portafoglio da spostare per passare dall'una all'altra)

## Come leggere le colonne

- **mediano / 1% peggiore / 5% peggiore / drawdown**: storia reale, 50,000 simulazioni per portafoglio con un seed nuovo, drawdown mese per mese. Anche la ricerca usa 50,000 simulazioni per ogni candidato.
- **tipi eff.**: numero effettivo di classi di asset, cioè l'esponenziale dell'entropia di Shannon dei pesi sommati per classe (`TYPE` in `TER_table.csv`; le cinque azionarie globali SP5A/WEBN/MWEQ/EXUS/WRDA contano come una sola classe). Vale 1 con una sola classe e k con k classi in parti uguali. **Dentro ogni fascia le proposte sono ordinate per tipi eff. decrescente.** La colonna **#R** è invece la posizione per rischio (1 = il meno rischioso della fascia).
- **mediano se medie neutre**: stesso portafoglio, ma con tutti gli asset allo stesso Sharpe. È il rendimento che resta se il vantaggio di alcuni asset nel 1999–2026 non si ripete. Molto più basso del mediano storico = rendimento dipendente dal periodo.
- **storie alternative**: mediana e intervallo 10–90% su 100 storie ricampionate. Dice quanto sono solidi i numeri.
- **da attuale**: quota di portafoglio da spostare rispetto al portafoglio attuale.

## Portafoglio attuale: real_love_corr

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| attuale | **8.45** | IWMO 14%, IWVL 14%, PRAM 13%, XDWS 12%, HPRD 10%, GOVH 10%, MWEQ 9%, GOLD 8%, LGAP 3%, EXUS 2%, SP5A 2%, WRDA 2% | **7.93%** | **-3.13%** | +0.2% | **51%** | 5.2% | 7.3% [4.2%–10.4%] | 44% | 0% |

## Fascia 6.0% – 6.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **6.98** | GOVH 29%, GOLD 15%, BTOP50 15%, MVOL 14%, IWVL 9%, LGAP 9%, XDWS 6%, WEBN 2% | **6.22%** | **+0.99%** | +2.5% | **20%** | 4.9% | 6.0% [4.7%–7.4%] | 14% | 62% |
| 6 | **6.88** | XDWS 26%, GOVH 26%, GOLD 13%, SP5A 9%, BTOP50 7%, MVOL 4%, IWVL 4%, WEBN 2%, IWMO 2%, LGAP 2%, HPRD 1% | **6.50%** | **+0.45%** | +2.3% | **26%** | 5.0% | 6.5% [4.8%–8.2%] | 20% | 57% |
| 1 | **5.87** | GOVH 30%, XDWS 19%, GOLD 15%, BTOP50 15%, MWEQ 11%, PRAM 9% | **6.12%** | **+1.18%** | +2.6% | **19%** | 4.9% | 5.9% [4.7%–7.4%] | 14% | 50% |
| 5 | **5.66** | GOVH 30%, LGAP 19%, GOLD 15%, BTOP50 15%, SP5A 7%, IWMO 6%, WRDA 5%, EXUS 3% | **6.37%** | **+0.74%** | +2.4% | **22%** | 5.0% | 6.1% [4.5%–7.8%] | 17% | 67% |
| 3 | **4.72** | GOVH 29%, SP5A 26%, BTOP50 14%, GOLD 14%, WEBN 6%, PRAM 4%, WRDA 2%, XDWS 2% | **6.48%** | **+0.59%** | +2.3% | **24%** | 4.9% | 6.6% [4.7%–8.3%] | 17% | 71% |
| 4 | **4.58** | GOVH 30%, WEBN 30%, BTOP50 15%, GOLD 15%, XDWS 10% | **6.03%** | **+0.77%** | +2.3% | **21%** | 4.8% | 6.0% [4.5%–7.4%] | 15% | 72% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | **8.45** | GOVH 24%, BTOP50 15%, GOLD 13%, MVOL 9%, PRAM 8%, IWMO 7%, XDWS 6%, SP5A 5%, WEBN 4%, LGAP 3%, EXUS 3%, HPRD 2%, MWEQ 1% | **6.53%** | **+0.33%** | +2.2% | **26%** | 5.0% | 6.3% [4.6%–8.2%] | 20% | 50% |
| 2 | **6.76** | GOVH 29%, XDWS 19%, GOLD 15%, IWMO 14%, BTOP50 8%, LGAP 6%, MWEQ 2%, PRAM 2%, EXUS 2%, SP5A 2% | **6.50%** | **+0.81%** | +2.5% | **23%** | 4.9% | 6.3% [4.8%–8.1%] | 18% | 45% |
| 1 | **6.30** | GOVH 30%, BTOP50 15%, GOLD 15%, IWVL 14%, SP5A 13%, IWMO 6%, XDWS 3%, MWEQ 2% | **6.58%** | **+1.06%** | +2.7% | **21%** | 4.8% | 6.4% [4.8%–8.0%] | 16% | 54% |
| 5 | **6.04** | GOVH 30%, PRAM 16%, GOLD 15%, BTOP50 14%, MWEQ 14%, IWMO 10% | **6.54%** | **+0.55%** | +2.2% | **24%** | 4.9% | 6.2% [4.5%–8.2%] | 19% | 49% |
| 3 | **5.58** | GOVH 29%, XDWS 28%, SP5A 17%, GOLD 15%, IWVL 6%, BTOP50 3%, MVOL 1% | **6.66%** | **+0.57%** | +2.4% | **26%** | 5.0% | 6.7% [4.9%–8.4%] | 20% | 60% |
| 6 | **4.69** | XDWS 28%, LGAP 27%, GOVH 20%, GOLD 15%, BTOP50 10% | **6.70%** | **+0.36%** | +2.2% | **27%** | 5.3% | 6.6% [5.0%–8.5%] | 21% | 67% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **8.24** | IWMO 17%, XDWS 15%, BTOP50 14%, GOLD 14%, GOVH 13%, MVOL 9%, WEBN 5%, LGAP 3%, SP5A 2%, PRAM 2%, MWEQ 1%, WRDA 1% | **7.08%** | **-0.12%** | +2.0% | **31%** | 5.2% | 7.1% [4.7%–9.0%] | 24% | 45% |
| 6 | **7.87** | GOVH 26%, GOLD 15%, IWMO 11%, SP5A 11%, LGAP 10%, IWVL 7%, BTOP50 6%, XDWS 3%, WRDA 3%, HPRD 2%, MVOL 2%, MWEQ 1%, EXUS 1% | **7.03%** | **+0.00%** | +2.1% | **30%** | 5.0% | 6.8% [4.7%–8.9%] | 23% | 48% |
| 3 | **7.47** | XDWS 27%, GOVH 21%, GOLD 15%, IWVL 13%, SP5A 6%, BTOP50 4%, IWMO 4%, LGAP 3%, HPRD 3%, MVOL 2%, MWEQ 1% | **7.06%** | **+0.05%** | +2.2% | **31%** | 5.1% | 6.8% [5.0%–8.9%] | 25% | 42% |
| 1 | **7.11** | GOVH 23%, SP5A 19%, GOLD 15%, BTOP50 11%, XDWS 10%, IWVL 9%, PRAM 8%, LGAP 1%, WRDA 1% | **7.02%** | **+0.37%** | +2.3% | **28%** | 5.1% | 6.8% [5.0%–8.7%] | 21% | 50% |
| 4 | **7.09** | IWVL 28%, GOVH 19%, BTOP50 15%, GOLD 15%, XDWS 7%, MWEQ 6%, MVOL 3%, IWMO 3%, LGAP 2%, HPRD 1% | **7.09%** | **+0.07%** | +2.2% | **30%** | 5.0% | 6.7% [4.9%–8.7%] | 24% | 48% |
| 5 | **6.06** | GOVH 25%, IWMO 25%, GOLD 15%, XDWS 12%, BTOP50 10%, IWVL 10% | **7.02%** | **+0.48%** | +2.4% | **26%** | 4.9% | 6.8% [4.9%–9.0%] | 21% | 44% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **8.54** | XDWS 22%, IWMO 17%, GOLD 15%, BTOP50 12%, GOVH 8%, IWVL 5%, LGAP 5%, MVOL 4%, SP5A 4%, WRDA 2%, PRAM 2%, WEBN 2%, EXUS 1% | **7.55%** | **-0.51%** | +1.9% | **35%** | 5.3% | 7.5% [4.9%–9.8%] | 28% | 40% |
| 3 | **8.05** | GOVH 17%, GOLD 15%, IWMO 12%, IWVL 10%, BTOP50 10%, MWEQ 9%, SP5A 8%, PRAM 6%, XDWS 5%, LGAP 3%, WRDA 3% | **7.50%** | **-0.51%** | +1.9% | **35%** | 5.2% | 7.2% [4.9%–9.6%] | 27% | 32% |
| 1 | **7.34** | SP5A 28%, GOLD 15%, GOVH 14%, BTOP50 10%, XDWS 9%, LGAP 5%, PRAM 4%, IWVL 3%, MWEQ 3%, HPRD 3%, WEBN 3%, MVOL 2%, IWMO 2% | **7.52%** | **-0.55%** | +1.8% | **36%** | 5.3% | 7.5% [4.9%–9.5%] | 28% | 53% |
| 5 | **6.64** | GOVH 22%, IWMO 21%, IWVL 20%, GOLD 15%, PRAM 8%, XDWS 8%, BTOP50 4%, MVOL 3% | **7.60%** | **-0.46%** | +1.9% | **35%** | 5.0% | 7.1% [4.9%–9.7%] | 28% | 38% |
| 6 | **6.57** | XDWS 29%, PRAM 17%, GOLD 15%, BTOP50 15%, IWVL 12%, MVOL 7%, GOVH 3%, IWMO 2% | **7.57%** | **-0.45%** | +2.0% | **36%** | 5.4% | 7.2% [5.4%–9.6%] | 29% | 49% |
| 4 | **5.81** | XDWS 30%, SP5A 21%, GOLD 15%, BTOP50 15%, IWMO 4%, MWEQ 3%, WRDA 3%, GOVH 3%, MVOL 3%, IWVL 2%, PRAM 1% | **7.56%** | **-0.60%** | +1.8% | **36%** | 5.4% | 7.8% [5.1%–9.7%] | 28% | 62% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.61** | XDWS 16%, LGAP 15%, GOLD 15%, BTOP50 12%, IWMO 11%, IWVL 11%, SP5A 8%, PRAM 4%, MWEQ 3%, MVOL 3%, WEBN 1%, GOVH 1% | **8.12%** | **-1.32%** | +1.5% | **42%** | 5.5% | 7.9% [5.0%–10.6%] | 34% | 44% |
| 5 | **7.62** | PRAM 23%, SP5A 17%, GOLD 15%, BTOP50 15%, XDWS 12%, IWMO 5%, MVOL 4%, IWVL 3%, LGAP 2%, GOVH 2%, WEBN 2% | **8.01%** | **-1.12%** | +1.6% | **40%** | 5.5% | 7.8% [5.1%–10.3%] | 32% | 53% |
| 6 | **7.21** | IWVL 29%, GOLD 15%, BTOP50 15%, XDWS 10%, PRAM 7%, SP5A 6%, WRDA 5%, MVOL 4%, LGAP 4%, MWEQ 3%, WEBN 2% | **8.07%** | **-1.49%** | +1.4% | **43%** | 5.4% | 7.7% [5.0%–10.1%] | 35% | 48% |
| 3 | **7.12** | IWMO 21%, SP5A 17%, GOLD 14%, MWEQ 11%, GOVH 9%, XDWS 8%, BTOP50 7%, PRAM 4%, IWVL 3%, HPRD 2%, WRDA 1%, WEBN 1%, MVOL 1%, LGAP 1% | **8.03%** | **-1.45%** | +1.4% | **42%** | 5.3% | 7.9% [4.8%–10.6%] | 34% | 38% |
| 2 | **5.43** | XDWS 29%, IWMO 29%, GOLD 15%, BTOP50 14%, SP5A 8%, PRAM 2%, HPRD 1%, IWVL 1% | **8.00%** | **-0.85%** | +1.8% | **38%** | 5.4% | 8.0% [5.3%–10.6%] | 30% | 58% |
| 4 | **4.58** | IWMO 30%, IWVL 30%, BTOP50 15%, GOLD 15%, GOVH 10% | **8.08%** | **-0.82%** | +1.8% | **38%** | 5.0% | 7.7% [4.9%–10.3%] | 30% | 53% |

_Distanza minima tra le proposte: 31%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.5% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | **7.36** | IWMO 25%, XDWS 23%, GOLD 15%, IWVL 12%, PRAM 7%, SP5A 5%, LGAP 5%, BTOP50 3%, HPRD 3%, MVOL 1% | **8.56%** | **-2.06%** | +1.2% | **47%** | 5.5% | 8.4% [5.0%–11.3%] | 38% | 37% |
| 3 | **6.86** | SP5A 25%, IWMO 24%, GOLD 15%, BTOP50 12%, LGAP 8%, PRAM 5%, XDWS 4%, IWVL 4%, HPRD 1% | **8.53%** | **-1.76%** | +1.3% | **45%** | 5.5% | 8.4% [5.0%–11.4%] | 36% | 57% |
| 1 | **6.04** | IWMO 29%, IWVL 23%, GOLD 15%, BTOP50 13%, SP5A 9%, XDWS 8%, GOVH 1% | **8.51%** | **-1.51%** | +1.5% | **43%** | 5.3% | 8.2% [4.9%–11.1%] | 35% | 50% |
| 6 | **5.65** | PRAM 30%, IWMO 24%, GOLD 15%, BTOP50 14%, IWVL 9%, SP5A 4%, XDWS 4% | **8.52%** | **-2.00%** | +1.0% | **46%** | 5.4% | 8.1% [4.9%–11.5%] | 38% | 50% |
| 5 | **5.27** | XDWS 30%, SP5A 24%, IWVL 21%, GOLD 15%, MVOL 4%, IWMO 4% | **8.50%** | **-1.95%** | +1.3% | **47%** | 5.5% | 8.7% [5.2%–11.1%] | 38% | 58% |
| 2 | **4.58** | IWVL 30%, SP5A 30%, BTOP50 15%, GOLD 15%, IWMO 10% | **8.58%** | **-1.70%** | +1.4% | **44%** | 5.3% | 8.4% [4.7%–11.1%] | 36% | 65% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
