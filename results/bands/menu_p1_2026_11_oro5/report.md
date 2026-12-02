# Proposte per fascia di rendimento

_Generato 2026-11-25 12:27 · run `menu_p1_2026_11_oro5`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS≤30%, GOLD≤5%, GOVH≤30%, HPRD≤30%, IWMO≤30%, IWVL≤30%, LGAP≤30%, MVOL≤30%, MWEQ≤30%, PRAM≤30%, SP5A≤30%, WEBN≤30%, WRDA≤30%, XDWS≤30%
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
| 2 | **7.57** | GOVH 30%, BTOP50 15%, SP5A 13%, LGAP 8%, IWMO 7%, IWVL 6%, WEBN 5%, XDWS 5%, GOLD 5%, MVOL 5%, PRAM 1% | **6.10%** | **-0.05%** | +1.8% | **27%** | 4.7% | 6.1% [4.1%–7.7%] | 21% | 61% |
| 1 | **7.53** | GOVH 29%, XDWS 19%, BTOP50 14%, IWVL 12%, PRAM 7%, GOLD 4%, MWEQ 4%, LGAP 4%, IWMO 2%, HPRD 2%, WRDA 2% | **6.02%** | **-0.06%** | +1.7% | **28%** | 4.8% | 5.7% [4.4%–7.2%] | 21% | 41% |

_Distanza minima tra le proposte: 33%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 6.5% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **6.82** | GOVH 30%, IWVL 20%, XDWS 12%, IWMO 10%, PRAM 8%, BTOP50 8%, LGAP 7%, GOLD 5% | **6.56%** | **-0.60%** | +1.6% | **33%** | 4.7% | 6.2% [4.3%–8.1%] | 26% | 38% |
| 1 | **5.40** | GOVH 30%, IWMO 20%, IWVL 16%, BTOP50 15%, SP5A 14%, GOLD 5% | **6.54%** | **-0.29%** | +1.7% | **29%** | 4.6% | 6.4% [4.1%–8.1%] | 23% | 55% |

_Distanza minima tra le proposte: 32%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.0% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.80** | GOVH 17%, SP5A 16%, IWMO 13%, XDWS 13%, BTOP50 12%, IWVL 9%, PRAM 6%, GOLD 5%, LGAP 3%, MVOL 3%, MWEQ 1%, WRDA 1% | **7.05%** | **-1.29%** | +1.2% | **38%** | 5.0% | 7.1% [4.3%–9.2%] | 30% | 37% |
| 2 | **5.14** | IWMO 29%, SP5A 26%, GOVH 21%, BTOP50 14%, GOLD 5%, IWVL 3% | **7.10%** | **-1.35%** | +1.1% | **37%** | 4.9% | 7.2% [4.1%–9.4%] | 30% | 65% |

_Distanza minima tra le proposte: 33%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 7.5% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **7.45** | XDWS 30%, PRAM 13%, SP5A 12%, IWMO 10%, IWVL 10%, BTOP50 10%, GOVH 6%, GOLD 5%, LGAP 3%, WEBN 1% | **7.53%** | **-1.88%** | +1.0% | **44%** | 5.2% | 7.5% [4.6%–9.7%] | 36% | 39% |
| 2 | **6.70** | XDWS 24%, IWMO 24%, SP5A 16%, BTOP50 14%, LGAP 6%, GOLD 5%, GOVH 3%, WRDA 3%, MVOL 2%, PRAM 2%, IWVL 1% | **7.51%** | **-1.91%** | +0.9% | **43%** | 5.2% | 7.7% [4.5%–10.0%] | 35% | 55% |

_Distanza minima tra le proposte: 30%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.0% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **6.19** | IWMO 26%, XDWS 22%, SP5A 22%, PRAM 9%, BTOP50 6%, GOLD 5%, GOVH 3%, MWEQ 3%, LGAP 3% | **8.02%** | **-2.78%** | +0.4% | **49%** | 5.3% | 8.2% [4.5%–10.9%] | 40% | 48% |
| 1 | **6.11** | SP5A 29%, IWVL 18%, XDWS 18%, PRAM 16%, BTOP50 9%, GOLD 5%, IWMO 3%, GOVH 2% | **8.06%** | **-2.86%** | +0.5% | **50%** | 5.3% | 8.0% [4.5%–10.4%] | 41% | 49% |

_Distanza minima tra le proposte: 36%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.5% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 2 | **7.23** | IWMO 26%, LGAP 16%, IWVL 15%, SP5A 15%, XDWS 9%, PRAM 5%, GOLD 5%, BTOP50 3%, WEBN 3%, HPRD 3% | **8.51%** | **-4.08%** | -0.3% | **56%** | 5.3% | 8.1% [4.3%–11.6%] | 48% | 45% |
| 1 | **6.47** | SP5A 28%, IWMO 19%, PRAM 17%, XDWS 13%, IWVL 11%, GOLD 5%, MVOL 4%, BTOP50 2% | **8.50%** | **-4.00%** | -0.3% | **56%** | 5.3% | 8.2% [4.4%–11.8%] | 47% | 41% |

_Distanza minima tra le proposte: 33%. Proposte trovate: 2 di 2 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): nessuna._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
