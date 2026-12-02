# Proposte per fascia di rendimento

_Generato 2026-11-25 16:00 · run `menu_p1_2026_11_oro10`_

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

## Fascia 6.0% – 6.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.00** | GOVH 29%, BTOP50 15%, XDWS 12%, IWMO 10%, GOLD 9%, SP5A 7%, LGAP 6%, IWVL 4%, HPRD 3%, MWEQ 2%, MVOL 1%, WEBN 1% | **6.23%** | **+0.49%** | +2.2% | **24%** | 4.8% | 6.1% [4.6%–7.7%] | 18% | 45% |
| 4 | **7.14** | GOVH 30%, XDWS 18%, PRAM 10%, GOLD 10%, BTOP50 8%, WEBN 7%, HPRD 6%, EXUS 3%, LGAP 2%, IWVL 2%, MWEQ 1%, WRDA 1% | **6.15%** | **-0.02%** | +1.8% | **28%** | 4.9% | 5.9% [4.3%–7.8%] | 21% | 44% |
| 5 | **6.66** | GOVH 29%, LGAP 25%, BTOP50 13%, GOLD 10%, MVOL 9%, XDWS 6%, PRAM 4%, IWVL 1% | **6.18%** | **+0.14%** | +1.9% | **26%** | 5.0% | 5.8% [4.5%–7.5%] | 20% | 65% |
| 6 | **6.19** | GOVH 30%, MWEQ 24%, BTOP50 15%, GOLD 10%, PRAM 7%, XDWS 6%, MVOL 5%, IWMO 2% | **6.02%** | **+0.43%** | +2.0% | **24%** | 4.8% | 5.8% [4.3%–7.4%] | 18% | 58% |
| 2 | **6.14** | GOVH 30%, IWVL 22%, BTOP50 15%, MVOL 13%, GOLD 10%, XDWS 5%, SP5A 3%, LGAP 1% | **6.16%** | **+0.51%** | +2.2% | **23%** | 4.7% | 5.9% [4.4%–7.4%] | 18% | 59% |
| 3 | **4.63** | GOVH 29%, XDWS 23%, SP5A 21%, BTOP50 12%, GOLD 10%, WRDA 3% | **6.07%** | **+0.50%** | +2.1% | **24%** | 4.9% | 6.3% [4.4%–7.9%] | 18% | 65% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 6 | **7.89** | GOVH 25%, IWVL 15%, BTOP50 12%, MVOL 11%, GOLD 10%, SP5A 9%, LGAP 9%, XDWS 2%, WRDA 2%, PRAM 2%, IWMO 1%, EXUS 1% | **6.62%** | **-0.20%** | +1.8% | **30%** | 4.9% | 6.4% [4.4%–8.1%] | 24% | 54% |
| 4 | **7.51** | XDWS 22%, GOVH 21%, BTOP50 15%, IWVL 13%, GOLD 10%, PRAM 9%, MVOL 3%, WEBN 1%, LGAP 1%, SP5A 1% | **6.52%** | **+0.25%** | +2.1% | **27%** | 5.0% | 6.3% [4.7%–8.1%] | 22% | 43% |
| 2 | **6.48** | GOVH 26%, IWMO 17%, XDWS 16%, BTOP50 13%, SP5A 11%, GOLD 10%, WRDA 3%, PRAM 2% | **6.50%** | **+0.22%** | +2.1% | **26%** | 4.9% | 6.6% [4.6%–8.6%] | 20% | 48% |
| 5 | **5.46** | GOVH 30%, SP5A 23%, PRAM 17%, XDWS 13%, GOLD 10%, BTOP50 8% | **6.60%** | **+0.10%** | +2.0% | **29%** | 5.0% | 6.6% [4.7%–8.3%] | 22% | 55% |
| 1 | **5.27** | GOVH 30%, IWVL 26%, BTOP50 15%, IWMO 15%, GOLD 10%, MVOL 3% | **6.59%** | **+0.33%** | +2.2% | **26%** | 4.6% | 6.3% [4.5%–8.0%] | 20% | 53% |
| 3 | **4.84** | GOVH 30%, IWMO 29%, BTOP50 15%, LGAP 15%, GOLD 10% | **6.54%** | **+0.21%** | +2.1% | **25%** | 4.8% | 6.4% [4.5%–8.4%] | 20% | 63% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 5 | **8.27** | GOVH 21%, XDWS 18%, PRAM 15%, IWVL 11%, GOLD 9%, SP5A 6%, BTOP50 6%, IWMO 5%, WRDA 2%, LGAP 2%, MVOL 1% | **7.02%** | **-0.82%** | +1.5% | **36%** | 5.0% | 6.8% [4.6%–8.9%] | 29% | 33% |
| 1 | **7.33** | XDWS 28%, IWVL 17%, BTOP50 14%, GOVH 11%, GOLD 10%, LGAP 6%, WEBN 3%, IWMO 3%, SP5A 2%, MWEQ 2%, HPRD 2% | **7.06%** | **-0.61%** | +1.7% | **35%** | 5.2% | 6.9% [4.9%–8.9%] | 28% | 43% |
| 4 | **7.08** | IWVL 26%, GOVH 20%, BTOP50 14%, IWMO 13%, GOLD 10%, MWEQ 9%, WRDA 2%, MVOL 2%, XDWS 1%, HPRD 1%, LGAP 1% | **7.10%** | **-0.77%** | +1.6% | **35%** | 4.9% | 6.8% [4.5%–8.7%] | 28% | 40% |
| 6 | **7.06** | SP5A 23%, GOVH 21%, XDWS 12%, GOLD 10%, BTOP50 9%, MWEQ 7%, IWMO 6%, LGAP 4%, IWVL 4%, HPRD 2% | **7.01%** | **-0.62%** | +1.7% | **34%** | 5.1% | 7.1% [4.6%–8.9%] | 27% | 44% |
| 2 | **6.99** | IWMO 27%, GOVH 18%, BTOP50 15%, XDWS 12%, IWVL 10%, GOLD 9%, HPRD 3%, SP5A 3%, MWEQ 2% | **7.08%** | **-0.51%** | +1.7% | **33%** | 5.0% | 7.0% [4.5%–9.2%] | 26% | 37% |
| 3 | **6.29** | GOVH 22%, IWVL 22%, SP5A 17%, BTOP50 14%, PRAM 12%, GOLD 9%, XDWS 4% | **7.02%** | **-0.40%** | +1.8% | **33%** | 4.9% | 6.7% [4.6%–8.5%] | 26% | 50% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | **8.63** | XDWS 26%, BTOP50 15%, IWMO 13%, GOLD 10%, IWVL 9%, PRAM 9%, GOVH 4%, HPRD 4%, WEBN 3%, LGAP 3%, SP5A 2%, MVOL 2% | **7.54%** | **-1.10%** | +1.5% | **39%** | 5.3% | 7.4% [4.8%–9.8%] | 32% | 34% |
| 6 | **6.53** | XDWS 30%, LGAP 26%, BTOP50 14%, GOLD 10%, IWMO 6%, SP5A 4%, IWVL 3%, PRAM 3%, MVOL 2% | **7.54%** | **-1.33%** | +1.3% | **40%** | 5.5% | 7.5% [5.0%–9.7%] | 33% | 60% |
| 4 | **6.52** | IWMO 29%, XDWS 20%, BTOP50 15%, LGAP 14%, GOLD 10%, GOVH 6%, HPRD 3%, SP5A 1%, EXUS 1% | **7.51%** | **-1.06%** | +1.5% | **38%** | 5.3% | 7.3% [4.7%–10.0%] | 31% | 50% |
| 5 | **6.28** | XDWS 26%, SP5A 26%, BTOP50 14%, GOLD 9%, IWVL 7%, MWEQ 5%, LGAP 5%, GOVH 3%, IWMO 1%, PRAM 1%, HPRD 1% | **7.54%** | **-1.29%** | +1.3% | **40%** | 5.4% | 7.7% [4.8%–9.7%] | 32% | 55% |
| 2 | **6.06** | SP5A 29%, IWVL 20%, BTOP50 15%, GOVH 14%, GOLD 10%, IWMO 9%, XDWS 2% | **7.54%** | **-0.98%** | +1.6% | **38%** | 5.1% | 7.4% [4.6%–9.5%] | 30% | 54% |
| 1 | **5.60** | IWMO 29%, IWVL 25%, BTOP50 15%, GOVH 14%, GOLD 10%, XDWS 6%, PRAM 1% | **7.57%** | **-0.86%** | +1.7% | **36%** | 4.9% | 7.3% [4.6%–9.7%] | 29% | 46% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **8.12** | IWMO 24%, XDWS 16%, SP5A 12%, IWVL 10%, GOLD 10%, BTOP50 9%, HPRD 5%, GOVH 4%, LGAP 3%, PRAM 3%, MWEQ 2%, WEBN 1% | **8.06%** | **-1.96%** | +1.1% | **45%** | 5.3% | 7.9% [4.7%–10.7%] | 36% | 36% |
| 5 | **7.89** | SP5A 24%, IWMO 17%, IWVL 13%, GOVH 11%, GOLD 10%, BTOP50 8%, PRAM 8%, LGAP 7%, HPRD 1%, XDWS 1% | **8.02%** | **-1.92%** | +1.1% | **44%** | 5.2% | 7.8% [4.7%–10.5%] | 35% | 40% |
| 4 | **7.50** | IWVL 22%, XDWS 13%, SP5A 13%, PRAM 11%, GOLD 10%, BTOP50 9%, MWEQ 8%, LGAP 6%, IWMO 3%, GOVH 3% | **8.10%** | **-2.33%** | +0.8% | **47%** | 5.3% | 7.8% [4.8%–10.3%] | 39% | 35% |
| 3 | **6.69** | SP5A 25%, PRAM 22%, BTOP50 14%, XDWS 12%, GOLD 10%, IWMO 7%, IWVL 5%, LGAP 3%, MWEQ 2% | **8.13%** | **-1.99%** | +1.0% | **45%** | 5.5% | 8.0% [4.8%–10.6%] | 37% | 48% |
| 1 | **5.96** | IWMO 30%, IWVL 29%, BTOP50 14%, GOLD 10%, GOVH 7%, PRAM 2%, MWEQ 2%, WEBN 2%, LGAP 1%, HPRD 1%, SP5A 1% | **8.10%** | **-1.95%** | +1.1% | **44%** | 5.0% | 7.7% [4.4%–10.4%] | 36% | 48% |
| 6 | **5.92** | IWMO 27%, SP5A 23%, BTOP50 14%, HPRD 13%, GOLD 10%, WEBN 4%, GOVH 3%, LGAP 2% | **8.02%** | **-2.29%** | +0.8% | **45%** | 5.4% | 8.0% [4.4%–10.7%] | 37% | 57% |

_Distanza minima tra le proposte: 31%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3, #4, #5, #6._

## Fascia 8.5% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | **7.42** | SP5A 24%, IWMO 22%, IWVL 13%, PRAM 11%, GOLD 9%, BTOP50 7%, XDWS 6%, HPRD 3%, MVOL 1%, GOVH 1%, WRDA 1% | **8.51%** | **-3.12%** | +0.4% | **51%** | 5.3% | 8.2% [4.6%–11.4%] | 42% | 38% |
| 6 | **6.93** | IWVL 28%, LGAP 17%, SP5A 13%, XDWS 11%, GOLD 10%, IWMO 10%, WEBN 4%, BTOP50 3%, PRAM 2%, MVOL 1% | **8.54%** | **-3.18%** | +0.4% | **52%** | 5.3% | 8.2% [4.5%–11.2%] | 45% | 49% |
| 5 | **6.88** | IWMO 30%, SP5A 13%, LGAP 12%, IWVL 10%, GOLD 10%, HPRD 8%, BTOP50 5%, WEBN 4%, MWEQ 4%, MVOL 1%, XDWS 1% | **8.52%** | **-3.49%** | +0.2% | **53%** | 5.4% | 8.3% [4.4%–11.6%] | 45% | 47% |
| 3 | **4.91** | IWMO 29%, XDWS 29%, PRAM 16%, SP5A 14%, GOLD 10% | **8.52%** | **-2.79%** | +0.6% | **51%** | 5.4% | 8.4% [5.0%–11.6%] | 42% | 48% |
| 1 | **4.76** | IWVL 30%, IWMO 30%, BTOP50 15%, SP5A 15%, GOLD 10% | **8.54%** | **-2.42%** | +0.8% | **48%** | 5.1% | 8.2% [4.3%–11.0%] | 39% | 60% |
| 2 | **4.15** | IWMO 30%, XDWS 29%, IWVL 29%, GOLD 10% | **8.59%** | **-2.72%** | +0.7% | **50%** | 5.3% | 8.4% [4.6%–11.6%] | 42% | 50% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 6 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
