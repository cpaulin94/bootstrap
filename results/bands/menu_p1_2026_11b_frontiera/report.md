# Proposte per fascia di rendimento

_Generato 2026-11-26 15:00 · run `menu_p1_2026_11b_frontiera`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤10%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni nella simulazione sulla storia reale (block bootstrap 12 mesi). Rischio minimizzato: **CAGR a 10 anni dell'1% peggiore** (massimizzato)
- Proposte nella stessa fascia distanti almeno **30%** (quota di portafoglio da spostare per passare dall'una all'altra)
- A parità di rischio, preferenza per la diversificazione sui fondamentali (`diversity_sources.json`): Fonti di rendimento (−0.1 punti di rischio per ogni unità effettiva in più); Cicli economici (−0.2 punti di rischio per ogni unità effettiva in più)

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

## Fascia 6.0% – 6.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.52** | GOVH 29%, BTOP50 14%, XDWS 12%, MVOL 10%, GOLD 9%, LGAP 7%, IWMO 4%, IWVL 4%, HPRD 3%, MWEQ 3%, PRAM 2%, SP5A 2% | **6.06%** | **+0.43%** | +2.1% | **23%** | 4.8% | 5.9% [4.6%–7.4%] | 18% | 48% |
| 2 (≥5) | **8.06** | GOVH 26%, BTOP50 15%, MVOL 14%, HPRD 9%, GOLD 8%, XDWS 8%, IWVL 7%, IWMO 4%, MWEQ 3%, WEBN 2%, SP5A 2% | **6.07%** | **-0.12%** | +1.7% | **27%** | 4.8% | 5.8% [4.3%–7.4%] | 21% | 47% |

_Distanza minima tra le proposte: 17%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 6.2% – 6.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 (≥5) | **8.80** | GOVH 25%, BTOP50 13%, IWMO 10%, GOLD 10%, MVOL 10%, IWVL 9%, HPRD 8%, XDWS 5%, WRDA 5%, PRAM 4% | **6.46%** | **-0.08%** | +1.8% | **28%** | 4.9% | 6.2% [4.4%–8.1%] | 22% | 43% |
| 2 (≥4.5) | **8.01** | GOVH 27%, IWMO 15%, BTOP50 15%, GOLD 10%, LGAP 6%, XDWS 5%, SP5A 5%, WEBN 4%, IWVL 4%, HPRD 3%, PRAM 2%, EXUS 2%, WRDA 2%, MVOL 1% | **6.43%** | **+0.14%** | +2.0% | **26%** | 4.9% | 6.2% [4.4%–8.1%] | 20% | 45% |
| 1 | **7.45** | GOVH 28%, XDWS 15%, BTOP50 12%, IWVL 11%, SP5A 10%, GOLD 10%, WEBN 3%, PRAM 3%, HPRD 3%, IWMO 2%, EXUS 2%, MVOL 1% | **6.34%** | **+0.31%** | +2.1% | **26%** | 4.9% | 6.2% [4.5%–7.8%] | 20% | 46% |

_Distanza minima tra le proposte: 24%. Proposte trovate: 3 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 6.5% – 6.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 (≥5) | **8.16** | GOVH 27%, HPRD 14%, IWMO 14%, BTOP50 12%, GOLD 10%, IWVL 8%, MVOL 4%, XDWS 3%, MWEQ 2%, LGAP 2%, PRAM 1%, WEBN 1%, SP5A 1% | **6.58%** | **-0.33%** | +1.7% | **30%** | 4.9% | 6.2% [4.4%–8.3%] | 24% | 40% |
| 1 | **7.63** | GOVH 24%, XDWS 19%, BTOP50 11%, IWVL 11%, SP5A 10%, GOLD 10%, PRAM 6%, MVOL 4%, IWMO 1%, HPRD 1% | **6.54%** | **+0.21%** | +2.1% | **28%** | 4.9% | 6.4% [4.7%–8.1%] | 22% | 47% |
| 2 (≥4.5) | **5.63** | GOVH 29%, IWMO 25%, IWVL 16%, BTOP50 15%, GOLD 10%, XDWS 2% | **6.67%** | **+0.23%** | +2.1% | **26%** | 4.7% | 6.4% [4.4%–8.4%] | 20% | 49% |

_Distanza minima tra le proposte: 25%. Proposte trovate: 3 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 6.8% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 (≥4.5) | **8.63** | GOVH 21%, IWMO 19%, BTOP50 12%, XDWS 12%, GOLD 9%, HPRD 7%, IWVL 5%, SP5A 4%, WEBN 4%, LGAP 3%, MVOL 3% | **6.82%** | **-0.45%** | +1.7% | **32%** | 5.0% | 6.8% [4.4%–8.7%] | 25% | 37% |
| 1 | **7.67** | XDWS 25%, GOVH 16%, BTOP50 14%, PRAM 11%, IWVL 11%, GOLD 10%, IWMO 8%, MVOL 4% | **6.89%** | **-0.12%** | +2.0% | **31%** | 5.1% | 6.6% [4.8%–8.7%] | 25% | 39% |
| 3 (≥5) | **7.19** | GOVH 24%, IWMO 20%, HPRD 13%, BTOP50 13%, IWVL 10%, GOLD 9%, SP5A 4%, XDWS 3%, WEBN 1% | **6.79%** | **-0.50%** | +1.6% | **31%** | 4.9% | 6.6% [4.3%–8.5%] | 25% | 40% |

_Distanza minima tra le proposte: 19%. Proposte trovate: 3 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 7.0% – 7.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 (≥5) | **8.72** | GOVH 15%, IWMO 15%, IWVL 14%, BTOP50 12%, MVOL 11%, GOLD 10%, XDWS 9%, HPRD 8%, EXUS 3%, MWEQ 2% | **7.04%** | **-0.92%** | +1.5% | **35%** | 5.0% | 6.9% [4.5%–8.9%] | 28% | 32% |
| 2 (≥4) | **7.91** | GOVH 20%, IWMO 19%, XDWS 11%, BTOP50 11%, SP5A 10%, GOLD 9%, LGAP 7%, WEBN 4%, HPRD 3%, IWVL 3%, WRDA 2% | **7.02%** | **-0.67%** | +1.6% | **34%** | 5.1% | 7.0% [4.5%–9.1%] | 27% | 43% |
| 3 (≥4.5) | **7.38** | XDWS 27%, GOVH 17%, IWVL 13%, IWMO 13%, GOLD 10%, BTOP50 10%, HPRD 5%, SP5A 4%, MVOL 2% | **7.01%** | **-0.43%** | +1.8% | **33%** | 5.1% | 7.0% [4.8%–8.8%] | 27% | 38% |
| 1 | **7.30** | GOVH 23%, SP5A 21%, IWMO 15%, XDWS 13%, GOLD 10%, BTOP50 6%, PRAM 4%, LGAP 3%, IWVL 1%, WRDA 1%, MVOL 1% | **7.07%** | **-0.60%** | +1.7% | **34%** | 5.0% | 7.1% [4.6%–9.2%] | 27% | 43% |

_Distanza minima tra le proposte: 22%. Proposte trovate: 4 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Fascia 7.2% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 (≥4.5) | **8.42** | IWMO 23%, XDWS 17%, MVOL 13%, BTOP50 12%, GOLD 9%, GOVH 8%, HPRD 7%, IWVL 4%, LGAP 3%, MWEQ 2%, WEBN 1% | **7.30%** | **-1.32%** | +1.2% | **39%** | 5.2% | 7.3% [4.5%–9.5%] | 31% | 41% |
| 1 | **7.17** | IWMO 28%, GOVH 18%, BTOP50 14%, IWVL 12%, LGAP 11%, GOLD 10%, MWEQ 3%, MVOL 1%, HPRD 1%, XDWS 1% | **7.27%** | **-0.80%** | +1.6% | **35%** | 5.0% | 7.0% [4.5%–9.3%] | 28% | 47% |

_Distanza minima tra le proposte: 35%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.5% – 7.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.19** | IWVL 19%, IWMO 15%, XDWS 12%, GOVH 10%, BTOP50 10%, GOLD 9%, SP5A 7%, HPRD 4%, LGAP 4%, MVOL 3%, EXUS 2%, PRAM 2%, WRDA 1% | **7.60%** | **-1.55%** | +1.3% | **41%** | 5.2% | 7.4% [4.5%–9.7%] | 33% | 27% |
| 2 (≥4.5) | **8.05** | IWMO 19%, HPRD 15%, IWVL 13%, XDWS 12%, BTOP50 12%, GOVH 11%, GOLD 9%, PRAM 8% | **7.52%** | **-1.53%** | +1.2% | **40%** | 5.2% | 7.2% [4.6%–9.7%] | 33% | 24% |

_Distanza minima tra le proposte: 23%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.8% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 (≥4) | **8.04** | IWMO 20%, IWVL 19%, BTOP50 11%, GOLD 10%, GOVH 10%, HPRD 9%, SP5A 7%, XDWS 5%, WEBN 4%, MWEQ 2%, MVOL 2% | **7.77%** | **-1.70%** | +1.1% | **42%** | 5.1% | 7.4% [4.4%–10.0%] | 34% | 35% |
| 4 (≥4.5) | **7.54** | IWMO 25%, IWVL 16%, MVOL 15%, HPRD 13%, BTOP50 13%, GOLD 9%, XDWS 4%, GOVH 3%, WEBN 2% | **7.80%** | **-2.34%** | +0.7% | **45%** | 5.2% | 7.7% [4.4%–10.1%] | 37% | 45% |
| 2 (≥3.5) | **6.74** | IWMO 30%, IWVL 20%, BTOP50 13%, GOVH 12%, GOLD 10%, PRAM 6%, WEBN 5%, XDWS 3% | **7.77%** | **-1.50%** | +1.3% | **41%** | 5.0% | 7.4% [4.6%–10.1%] | 32% | 44% |
| 1 | **5.45** | XDWS 30%, PRAM 20%, IWMO 20%, BTOP50 15%, GOLD 10%, IWVL 5% | **7.86%** | **-1.34%** | +1.4% | **41%** | 5.4% | 7.6% [5.0%–10.3%] | 33% | 46% |

_Distanza minima tra le proposte: 21%. Proposte trovate: 4 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4._

## Fascia 8.0% – 8.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **7.76** | IWVL 30%, IWMO 18%, XDWS 10%, BTOP50 10%, GOLD 10%, GOVH 6%, LGAP 6%, MVOL 2%, SP5A 2%, PRAM 2%, HPRD 1%, WEBN 1%, MWEQ 1%, EXUS 1% | **8.02%** | **-1.97%** | +1.1% | **44%** | 5.2% | 7.6% [4.6%–10.2%] | 36% | 37% |
| 2 (≥4) | **6.57** | IWMO 28%, XDWS 19%, HPRD 15%, IWVL 12%, BTOP50 11%, GOLD 10%, EXUS 2% | **8.03%** | **-2.25%** | +0.9% | **45%** | 5.4% | 7.9% [4.6%–10.4%] | 37% | 39% |

_Distanza minima tra le proposte: 35%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.2% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 (≥4) | **7.03** | IWVL 30%, HPRD 22%, IWMO 15%, GOLD 10%, BTOP50 6%, MVOL 5%, LGAP 4%, XDWS 4%, GOVH 2%, WEBN 1% | **8.29%** | **-3.42%** | +0.2% | **52%** | 5.3% | 7.7% [4.4%–10.8%] | 45% | 43% |
| 1 | **6.73** | IWVL 27%, XDWS 23%, IWMO 18%, GOLD 9%, PRAM 5%, SP5A 4%, BTOP50 4%, MWEQ 3%, GOVH 3% | **8.28%** | **-2.51%** | +0.8% | **48%** | 5.3% | 8.0% [4.7%–10.7%] | 40% | 35% |
| 2 (≥3.5) | **6.48** | IWMO 29%, IWVL 29%, BTOP50 11%, GOLD 10%, LGAP 8%, GOVH 5%, SP5A 3%, XDWS 2%, WEBN 2%, HPRD 2%, MVOL 1% | **8.29%** | **-2.32%** | +0.9% | **47%** | 5.1% | 7.9% [4.5%–10.7%] | 39% | 50% |

_Distanza minima tra le proposte: 28%. Proposte trovate: 3 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.5% – 8.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 (≥3.5) | **6.70** | IWMO 30%, IWVL 30%, GOLD 10%, BTOP50 7%, HPRD 6%, XDWS 4%, PRAM 3%, SP5A 2%, GOVH 2%, MVOL 2%, WEBN 1%, MWEQ 1% | **8.52%** | **-3.01%** | +0.5% | **51%** | 5.2% | 8.0% [4.3%–11.2%] | 43% | 42% |
| 1 | **6.36** | IWMO 29%, IWVL 23%, XDWS 15%, GOLD 10%, BTOP50 8%, SP5A 7%, PRAM 5%, LGAP 2%, WRDA 2% | **8.53%** | **-2.57%** | +0.8% | **49%** | 5.3% | 8.1% [4.5%–11.3%] | 40% | 40% |

_Distanza minima tra le proposte: 21%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.8% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **5.84** | IWMO 28%, SP5A 28%, PRAM 13%, GOLD 9%, XDWS 8%, IWVL 6%, MWEQ 3%, HPRD 2% | **8.78%** | **-3.78%** | -0.0% | **55%** | 5.3% | 8.7% [4.5%–12.2%] | 46% | 42% |
| 2 (≥3.5) | **5.80** | IWMO 29%, IWVL 29%, HPRD 12%, SP5A 11%, GOLD 10%, BTOP50 5%, MVOL 2%, XDWS 2% | **8.76%** | **-3.46%** | +0.3% | **53%** | 5.2% | 8.4% [4.3%–11.8%] | 45% | 48% |

_Distanza minima tra le proposte: 41%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): nessuna._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
