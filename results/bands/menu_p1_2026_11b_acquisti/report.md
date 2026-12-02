# Proposte per fascia di rendimento

_Generato 2026-11-26 15:13 · run `menu_p1_2026_11b_acquisti`_

## Impostazioni

- Universo: BTOP50≤15%, EXUS 1.3%–30%, GOLD 5.7%–10%, GOVH 6.3%–30%, HPRD 7.0%–30%, IWMO 9.7%–30%, IWVL 9.3%–30%, LGAP 2.0%–30%, MVOL≤30%, MWEQ 6.0%–30%, PRAM 8.7%–30%, SP5A 1.3%–30%, WEBN≤30%, WRDA 1.3%–30%, XDWS 8.0%–30% (pesi minimi: raggiungibile da `real_love_corr` senza vendere con nuova liquidità pari a 0.5× il suo valore)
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

## Fascia 6.5% – 6.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.20** | GOVH 30%, GOLD 10%, IWMO 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, MWEQ 6%, BTOP50 5%, LGAP 2%, EXUS 1%, SP5A 1%, WRDA 1% | **6.66%** | **-0.45%** | +1.6% | **32%** | 4.9% | 6.3% [4.4%–8.5%] | 25% | 27% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 6.8% – 7.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.98** | GOVH 20%, BTOP50 15%, GOLD 10%, IWMO 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, MWEQ 6%, LGAP 2%, EXUS 1%, SP5A 1%, WRDA 1% | **6.81%** | **-0.37%** | +1.8% | **32%** | 5.0% | 6.5% [4.5%–8.6%] | 24% | 27% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.0% – 7.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.75** | GOVH 15%, BTOP50 15%, IWMO 10%, GOLD 10%, IWVL 10%, PRAM 9%, XDWS 9%, HPRD 8%, MWEQ 6%, LGAP 3%, WRDA 2%, EXUS 2%, SP5A 2%, MVOL 1% | **7.08%** | **-0.91%** | +1.5% | **36%** | 5.1% | 6.8% [4.5%–9.0%] | 28% | 23% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.2% – 7.5%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.72** | BTOP50 15%, XDWS 13%, GOVH 11%, IWMO 10%, GOLD 10%, IWVL 10%, PRAM 9%, HPRD 7%, MWEQ 7%, LGAP 2%, WRDA 2%, EXUS 1%, SP5A 1%, MVOL 1% | **7.26%** | **-1.04%** | +1.4% | **37%** | 5.2% | 7.0% [4.6%–9.3%] | 29% | 20% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.5% – 7.8%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.42** | BTOP50 15%, IWMO 14%, XDWS 13%, PRAM 11%, IWVL 10%, GOLD 10%, HPRD 7%, GOVH 7%, MWEQ 6%, LGAP 3%, SP5A 2%, EXUS 1%, WRDA 1% | **7.58%** | **-1.45%** | +1.3% | **41%** | 5.3% | 7.4% [4.6%–9.8%] | 33% | 17% |
_Con drawdown inferiore all'attuale (51%): #1._

## Fascia 7.8% – 8.0%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **9.07** | XDWS 19%, PRAM 12%, IWMO 12%, IWVL 12%, GOLD 10%, GOVH 8%, MWEQ 8%, HPRD 7%, BTOP50 6%, LGAP 2%, SP5A 2%, WRDA 1%, EXUS 1% | **7.78%** | **-2.06%** | +0.9% | **45%** | 5.3% | 7.5% [4.7%–10.1%] | 37% | 14% |
| 2 (≥4) | **8.72** | IWMO 24%, BTOP50 14%, GOLD 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, GOVH 6%, MWEQ 6%, LGAP 2%, WRDA 1%, EXUS 1%, SP5A 1% | **7.73%** | **-1.63%** | +1.2% | **42%** | 5.2% | 7.5% [4.5%–10.1%] | 34% | 25% |

_Distanza minima tra le proposte: 21%. Proposte trovate: 2 di 6 (se meno: nessun'altra alternativa abbastanza diversa trovata dopo 3 tentativi con budget crescente)._
_Con drawdown inferiore all'attuale (51%): #1, #2._

## Fascia 8.0% – 8.2%

| #R | tipi eff. | portafoglio | mediano | 1% peggiore | 5% peggiore | drawdown 2% peggiore | mediano se medie neutre | storie alt.: mediano [10–90%] | storie alt.: drawdown | da attuale |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **8.35** | IWMO 29%, GOLD 10%, BTOP50 10%, IWVL 9%, PRAM 9%, XDWS 8%, HPRD 7%, GOVH 6%, MWEQ 6%, LGAP 2%, SP5A 2%, WRDA 1%, EXUS 1% | **7.99%** | **-2.20%** | +0.9% | **45%** | 5.3% | 7.7% [4.5%–10.5%] | 37% | 25% |
_Con drawdown inferiore all'attuale (51%): #1._

## Avvertenze

- ⚠ = alla misura finale (seed nuovo, più simulazioni) il mediano esce di poco dalla fascia.
- Il rendimento storico mediano è la metrica meno affidabile (vedi PLAN_RESEARCH_BOT.md, F3): confrontalo sempre con la colonna delle medie neutre.
- Rendimenti nominali in EUR, al netto del TER, ribilanciamento mensile senza costi né tasse.
