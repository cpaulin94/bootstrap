# Proposte per fascia di rendimento

_Generato 2026-11-26 15:19 · run `menu_p1_2026_11b_oro5`_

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

## Fascia 6.0% – 6.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **7.39** | GOVH 27%, XDWS 17%, IWMO 16%, BTOP50 15%, IWVL 9%, GOLD 4%, PRAM 3%, HPRD 2%, MWEQ 2%, WRDA 2%, MVOL 1% | **6.17%** | **-0.14%** | +1.7% | **28%** | 4.7% | 6.1% [4.3%–7.8%] | 22% | 40% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 6.2% – 6.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.29** | GOVH 28%, IWMO 15%, BTOP50 15%, IWVL 9%, GOLD 5%, XDWS 5%, PRAM 5%, LGAP 4%, WRDA 4%, MVOL 4%, SP5A 3%, HPRD 2%, MWEQ 1% | **6.29%** | **-0.31%** | +1.6% | **29%** | 4.7% | 6.1% [4.1%–7.9%] | 22% | 43% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 6.5% – 6.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **6.45** | GOVH 25%, IWMO 24%, XDWS 17%, BTOP50 12%, IWVL 8%, GOLD 5%, SP5A 4%, WEBN 2%, PRAM 2%, MWEQ 2% | **6.56%** | **-0.50%** | +1.6% | **31%** | 4.8% | 6.6% [4.3%–8.5%] | 25% | 46% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 6.8% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.94** | GOVH 17%, XDWS 16%, BTOP50 13%, IWVL 13%, IWMO 12%, PRAM 10%, LGAP 5%, GOLD 5%, WEBN 2%, MVOL 2%, WRDA 1% | **6.90%** | **-1.06%** | +1.4% | **36%** | 5.0% | 6.6% [4.4%–8.7%] | 28% | 32% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.0% – 7.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **7.74** | IWMO 26%, BTOP50 15%, GOVH 13%, XDWS 13%, IWVL 9%, SP5A 8%, PRAM 5%, GOLD 5%, HPRD 2%, MWEQ 1%, WEBN 1% | **7.24%** | **-1.39%** | +1.2% | **39%** | 5.0% | 7.2% [4.3%–9.5%] | 31% | 38% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.2% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.63** | IWMO 20%, XDWS 20%, BTOP50 14%, PRAM 11%, LGAP 8%, GOVH 6%, SP5A 4%, IWVL 4%, MWEQ 4%, GOLD 3%, MVOL 2%, HPRD 2% | **7.35%** | **-1.99%** | +0.8% | **43%** | 5.2% | 7.2% [4.4%–9.5%] | 35% | 37% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.5% – 7.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.83** | IWVL 22%, BTOP50 14%, PRAM 12%, XDWS 10%, IWMO 10%, GOVH 6%, LGAP 6%, SP5A 6%, WRDA 5%, GOLD 4%, MVOL 3%, EXUS 2% | **7.53%** | **-2.55%** | +0.6% | **46%** | 5.1% | 7.2% [4.2%–9.6%] | 39% | 35% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.8% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **6.07** | IWMO 29%, XDWS 25%, PRAM 17%, BTOP50 14%, GOLD 5%, IWVL 4%, SP5A 2%, GOVH 2% | **7.75%** | **-2.06%** | +0.9% | **45%** | 5.2% | 7.6% [4.6%–10.3%] | 36% | 45% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 8.0% – 8.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **6.22** | IWVL 30%, XDWS 21%, IWMO 20%, BTOP50 12%, PRAM 6%, GOLD 5%, SP5A 3%, EXUS 1%, HPRD 1% | **8.02%** | **-2.77%** | +0.5% | **49%** | 5.2% | 7.7% [4.5%–10.3%] | 40% | 43% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 8.2% – 8.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **5.53** | IWVL 29%, XDWS 28%, IWMO 23%, GOLD 5%, HPRD 4%, SP5A 3%, GOVH 3%, PRAM 3% | **8.26%** | **-3.39%** | +0.2% | **53%** | 5.2% | 8.1% [4.3%–11.1%] | 44% | 41% |
_Con drawdown inferiore all'attuale (51%): nessuna._

## Fascia 8.5% – 8.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **6.08** | SP5A 28%, IWVL 23%, IWMO 21%, PRAM 8%, BTOP50 6%, GOLD 5%, XDWS 4%, LGAP 1%, WEBN 1%, WRDA 1% | **8.55%** | **-3.91%** | -0.2% | **55%** | 5.2% | 8.2% [4.2%–11.3%] | 46% | 49% |
_Con drawdown inferiore all'attuale (51%): nessuna._

## Fascia 8.8% – 9.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **5.33** | SP5A 29%, IWMO 27%, IWVL 24%, PRAM 8%, GOLD 5%, BTOP50 3%, HPRD 2%, XDWS 1% | **8.77%** | **-4.46%** | -0.5% | **58%** | 5.1% | 8.4% [4.1%–11.8%] | 50% | 53% |
_Con drawdown inferiore all'attuale (51%): nessuna._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
