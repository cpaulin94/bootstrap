# Proposte per fascia di rendimento

_Generato 2026-11-25 16:14 · run `menu_p1_2026_11_oro5div`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤5%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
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
| 1 | **7.41** | GOVH 27%, XDWS 16%, IWMO 16%, BTOP50 15%, IWVL 8%, GOLD 4%, PRAM 3%, HPRD 2%, MWEQ 2%, WRDA 2% | **6.18%** | **-0.15%** | +1.7% | **28%** | 4.7% | 6.1% [4.3%–7.8%] | 22% | 40% |
| 2 | **6.98** | GOVH 30%, BTOP50 15%, IWVL 15%, MVOL 11%, SP5A 11%, LGAP 7%, GOLD 5%, XDWS 4% | **6.06%** | **-0.09%** | +1.8% | **27%** | 4.7% | 5.9% [4.1%–7.4%] | 21% | 60% |

_Distanza minima tra le proposte: 37%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **5.20** | GOVH 30%, IWMO 30%, SP5A 15%, BTOP50 13%, PRAM 5%, GOLD 5%, XDWS 2% | **6.56%** | **-0.56%** | +1.5% | **31%** | 4.7% | 6.6% [4.4%–8.5%] | 24% | 62% |
| 1 | **4.78** | GOVH 30%, IWVL 28%, IWMO 20%, BTOP50 15%, GOLD 5%, MVOL 2% | **6.53%** | **-0.35%** | +1.7% | **30%** | 4.5% | 6.2% [4.2%–8.0%] | 23% | 57% |

_Distanza minima tra le proposte: 32%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.10** | IWVL 21%, XDWS 17%, BTOP50 14%, GOVH 12%, PRAM 10%, SP5A 10%, MVOL 5%, GOLD 5%, LGAP 3%, WEBN 1% | **7.09%** | **-1.38%** | +1.2% | **39%** | 5.1% | 6.9% [4.5%–8.8%] | 32% | 43% |
| 2 | **6.83** | IWMO 25%, GOVH 19%, SP5A 18%, BTOP50 14%, IWVL 10%, GOLD 5%, MVOL 3%, MWEQ 2%, XDWS 2% | **7.09%** | **-1.33%** | +1.2% | **38%** | 4.9% | 7.1% [4.1%–9.1%] | 30% | 53% |

_Distanza minima tra le proposte: 41%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **7.82** | IWMO 30%, IWVL 14%, XDWS 12%, BTOP50 11%, GOVH 10%, MVOL 7%, GOLD 5%, LGAP 4%, SP5A 3%, PRAM 2%, MWEQ 2% | **7.56%** | **-1.98%** | +0.9% | **43%** | 5.0% | 7.4% [4.2%–10.1%] | 35% | 36% |
| 1 | **7.45** | XDWS 30%, PRAM 13%, SP5A 12%, IWMO 10%, IWVL 10%, BTOP50 9%, GOVH 6%, GOLD 5%, LGAP 3%, WEBN 1% | **7.54%** | **-1.89%** | +1.0% | **44%** | 5.2% | 7.5% [4.6%–9.8%] | 36% | 39% |

_Distanza minima tra le proposte: 38%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **6.42** | IWMO 26%, LGAP 24%, BTOP50 15%, IWVL 13%, SP5A 9%, XDWS 8%, GOLD 5% | **8.04%** | **-2.77%** | +0.5% | **49%** | 5.3% | 7.7% [4.4%–10.7%] | 41% | 54% |
| 1 | **6.21** | SP5A 30%, XDWS 17%, BTOP50 14%, IWMO 13%, IWVL 13%, PRAM 9%, GOLD 5% | **8.00%** | **-2.48%** | +0.7% | **47%** | 5.3% | 8.1% [4.4%–10.6%] | 39% | 47% |

_Distanza minima tra le proposte: 38%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.5% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **7.15** | IWMO 28%, IWVL 18%, LGAP 13%, SP5A 12%, XDWS 10%, GOLD 5%, MVOL 4%, PRAM 4%, WEBN 3%, HPRD 3% | **8.56%** | **-4.30%** | -0.4% | **57%** | 5.2% | 8.2% [4.2%–11.9%] | 49% | 44% |
| 1 | **5.51** | SP5A 29%, IWVL 23%, IWMO 22%, XDWS 13%, GOLD 5%, GOVH 2%, PRAM 2%, EXUS 1% | **8.49%** | **-3.86%** | -0.2% | **55%** | 5.1% | 8.2% [4.1%–11.5%] | 46% | 46% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): nessuna._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
