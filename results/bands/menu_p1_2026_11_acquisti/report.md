# Proposte per fascia di rendimento

_Generato 2026-11-25 16:09 · run `menu_p1_2026_11_acquisti`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS 1.3%–30%, GOLD 5.7%–10%, GOVH 6.3%–30%, HPRD 7.0%–30%, IWMO 9.7%–30%, IWVL 9.3%–30%, LGAP 2.0%–30%, MVOL≤30%, MWEQ 6.0%–30%, PRAM 8.7%–30%, SP5A 1.3%–30%, WEBN≤30%, WRDA 1.3%–30%, XDWS 8.0%–30% (pesi minimi: raggiungibile da `real_love_corr` senza vendere con nuova liquidità pari a 0.5× il suo valore)
- Finestra storica: 1999-01 → 2026-06 (330 mesi)
- Rendimento = CAGR **mediano** a 10 anni nella simulazione sulla storia reale (block bootstrap 12 mesi). Rischio minimizzato: **CAGR a 10 anni dell'1% peggiore** (massimizzato)
- Proposte nella stessa fascia distanti almeno **15%** (quota di portafoglio da spostare per passare dall'una all'altra)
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
| 1 | **8.62** | GOVH 24%, BTOP50 15%, IWMO 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, GOLD 6%, MWEQ 6%, LGAP 2%, WRDA 1%, SP5A 1%, EXUS 1% | **6.49%** | **-0.56%** | +1.5% | **32%** | 4.9% | 6.2% [4.2%–8.1%] | 25% | 30% |
| 2 | **7.29** | GOVH 30%, EXUS 10%, IWMO 10%, IWVL 9%, XDWS 9%, PRAM 9%, HPRD 7%, MWEQ 6%, GOLD 6%, LGAP 2%, WRDA 1%, SP5A 1% | **6.50%** | **-1.86%** | +0.7% | **40%** | 4.8% | 6.1% [3.8%–8.3%] | 34% | 29% |

_Distanza minima tra le proposte: 15%. Proposte trovate: 2 di 3 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | **9.48** | GOVH 19%, XDWS 17%, IWMO 10%, IWVL 10%, PRAM 9%, HPRD 7%, MWEQ 7%, GOLD 6%, BTOP50 6%, MVOL 3%, LGAP 2%, SP5A 2%, EXUS 1%, WRDA 1% | **7.00%** | **-1.63%** | +1.0% | **40%** | 5.0% | 6.8% [4.2%–8.9%] | 33% | 22% |
| 1 | **8.98** | GOVH 20%, BTOP50 15%, GOLD 10%, IWMO 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, MWEQ 6%, LGAP 2%, EXUS 1%, SP5A 1%, WRDA 1% | **6.81%** | **-0.37%** | +1.8% | **32%** | 5.0% | 6.5% [4.5%–8.6%] | 24% | 27% |
| 2 | **7.67** | GOVH 30%, XDWS 11%, IWVL 10%, GOLD 10%, IWMO 10%, PRAM 9%, HPRD 7%, MWEQ 6%, LGAP 2%, WRDA 2%, SP5A 1%, EXUS 1% | **6.81%** | **-0.96%** | +1.4% | **36%** | 4.9% | 6.4% [4.4%–8.8%] | 29% | 23% |

_Distanza minima tra le proposte: 15%. Proposte trovate: 3 di 3 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.53** | GOVH 15%, BTOP50 15%, IWMO 10%, IWVL 10%, GOLD 10%, XDWS 9%, PRAM 9%, HPRD 7%, MWEQ 6%, LGAP 4%, EXUS 2%, WRDA 1%, SP5A 1% | **7.04%** | **-0.85%** | +1.5% | **35%** | 5.1% | 6.7% [4.5%–9.0%] | 28% | 23% |
| 2 | **8.82** | XDWS 24%, BTOP50 12%, IWMO 10%, GOLD 10%, IWVL 9%, PRAM 9%, HPRD 7%, GOVH 6%, MWEQ 6%, LGAP 2%, WRDA 2%, SP5A 1%, EXUS 1% | **7.48%** | **-1.34%** | +1.3% | **40%** | 5.3% | 7.2% [4.8%–9.6%] | 32% | 26% |
| 3 | **8.55** | GOVH 24%, IWMO 10%, PRAM 10%, IWVL 10%, GOLD 9%, XDWS 9%, HPRD 9%, MWEQ 7%, BTOP50 3%, SP5A 2%, LGAP 2%, WRDA 2%, EXUS 1% | **7.00%** | **-1.28%** | +1.2% | **38%** | 5.0% | 6.6% [4.4%–9.0%] | 32% | 21% |

_Distanza minima tra le proposte: 15%. Proposte trovate: 3 di 3 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 3 | **9.50** | IWMO 17%, GOVH 12%, PRAM 11%, GOLD 10%, IWVL 9%, XDWS 9%, HPRD 9%, BTOP50 8%, MWEQ 7%, LGAP 2%, EXUS 2%, WRDA 2%, SP5A 1% | **7.57%** | **-1.85%** | +1.0% | **43%** | 5.2% | 7.2% [4.5%–9.9%] | 36% | 14% |
| 2 | **9.18** | BTOP50 15%, IWVL 13%, IWMO 10%, GOLD 10%, PRAM 10%, GOVH 9%, XDWS 8%, HPRD 7%, SP5A 6%, MWEQ 6%, LGAP 2%, WRDA 2%, EXUS 1% | **7.51%** | **-1.39%** | +1.3% | **40%** | 5.2% | 7.3% [4.5%–9.6%] | 32% | 21% |
| 1 | **9.13** | XDWS 20%, IWMO 12%, BTOP50 12%, GOLD 10%, IWVL 9%, PRAM 9%, HPRD 7%, GOVH 7%, MWEQ 6%, LGAP 2%, SP5A 2%, EXUS 1%, WRDA 1% | **7.51%** | **-1.42%** | +1.3% | **40%** | 5.3% | 7.3% [4.8%–9.7%] | 32% | 22% |

_Distanza minima tra le proposte: 15%. Proposte trovate: 3 di 3 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.74** | IWMO 24%, IWVL 12%, GOLD 10%, PRAM 9%, XDWS 8%, BTOP50 8%, HPRD 7%, GOVH 6%, MWEQ 6%, SP5A 4%, LGAP 2%, EXUS 2%, WRDA 1% | **8.03%** | **-2.35%** | +0.8% | **47%** | 5.3% | 7.7% [4.4%–10.6%] | 39% | 21% |
| 2 | **8.59** | IWVL 26%, IWMO 12%, PRAM 10%, GOLD 10%, XDWS 8%, BTOP50 8%, HPRD 7%, GOVH 6%, MWEQ 6%, LGAP 2%, EXUS 1%, SP5A 1%, WRDA 1% | **8.00%** | **-2.37%** | +0.8% | **47%** | 5.2% | 7.5% [4.5%–10.2%] | 40% | 22% |
| 3 | **8.39** | XDWS 16%, IWMO 16%, IWVL 14%, GOLD 10%, PRAM 9%, GOVH 9%, MWEQ 7%, HPRD 7%, SP5A 5%, LGAP 2%, WRDA 2%, EXUS 1% | **8.00%** | **-2.61%** | +0.7% | **48%** | 5.3% | 7.7% [4.5%–10.7%] | 40% | 11% |

_Distanza minima tra le proposte: 16%. Proposte trovate: 3 di 3 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2, #3._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
