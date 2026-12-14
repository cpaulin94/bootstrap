# Data

**This public repository contains no market data.** The series below come from third-party
sources whose terms do not allow redistribution, so only the files that are this project's
own work are included:

| file | what it is |
|---|---|
| `TER_table.csv` | annual TER, asset type and raw-source currency per ticker |
| `diversity_sources.json` | fundamental exposure loadings used by the diversification measures |
| `fx/EURUSD.csv`, `fx/FRED_EXGEUS.csv` | month-end EUR/USD, built from public ECB and FRED series |

Two ways to fill `standard/`:

1. **Synthetic** (runs everything, meaningless as evidence):
   `uv run python scripts/make_synthetic_data.py`
2. **Real**: download the raw files yourself into the folders listed below (Curvo backtest
   CSV exports into `raw_curvo/`, the msci.com end-of-day xlsx export into `raw_msci/`, the
   BarclayHedge BTOP50 VAMI table, the ETF price histories into `raw_ext/`), then run
   `uv run scripts/preprocess.py`. `uv run python scripts/update_data.py` appends the recent
   months from public endpoints (ECB, MSCI end-of-day, justETF). All of these paths are
   git-ignored, so downloaded data never ends up in a commit.

The rest of this file documents how the real series are built.

---

# Data provenance

Every series in `standard/` is a **monthly EUR total-return series** for an investor
holding the (currency-unhedged) instrument in EUR. `scripts/preprocess.py` builds them
from the raw sources below; re-run it after changing anything here.

| ticker | raw source | raw currency | notes |
|---|---|---|---|
| EXUS, GOLD, GOVH, HPRD, IWMO, IWVL, LGAP, MVOL, MWEQ, PRAM, SP5A, WEBN, WRDA | `raw_curvo/*.csv` (Curvo backtest exports) | EUR | The header text inside each Curvo file is a copy-paste of the same ETF name and says nothing about the series; the tickers in the file names are authoritative. EUR verified 2026-09-23: GOLD matches the USD gold fix converted at ECB rates to 3 decimals (x4.692 from Dec-1999 to Dec-2019), and Oct-2008 returns of WRDA/SP5A/PRAM/EXUS match known USD index returns converted to EUR. |
| XDWS | `raw_msci/XDWS.xlsx`, the msci.com end-of-day export of *MSCI World Consumer Staples*, Net, monthly | **USD** (stated in the file) | Converted to EUR. The xlsx "Currency:" cell is checked against `TER_table.csv`. |
| BTOP50 | `BTOP50_Index_historical_data 3.csv` (BarclayHedge BTOP50, VAMI table) | **USD** | Proxy for iMGP DBi Managed Futures R EUR (LU2951555403, TER 0.75%), a EUR share class **without** currency hedging, so the right proxy is the USD index converted to EUR. TER is set to **0**: BTOP50 is already net of the underlying CTAs' fees (typically about 2% + 20%), which are larger than the replicator's 0.75%, so applying a TER on top would double-count costs (AUDIT.md §5.4). Before 1999 the FX rate is a synthetic euro (see `fx/`). |


## Extensions — `raw_ext/`
Series whose main source ends early are extended with the monthly RETURNS of a second source,
chained onto the main source's last level (`scripts/preprocess.py`: `_load_extension`,
`_chain_extension`). Each was checked on the overlap first:

| ticker | extension | overlap check (monthly returns) |
|---|---|---|
| GOVH | **the held ETF itself**, Amundi Core Global Government Bond EUR Hedged Acc (LU1708330235, JPM GBI Global EUR hedged, TER 0.22%), EUR prices from justETF, net of TER → grossed up. **Preferred from 12/2017 on** (`PREFER_EXTENSION`), not only appended. | The Curvo series is the FTSE WGBI (EUR hedged) index: corr 0.995 in 2018-19, but only 0.83 / 0.81 / 0.64 in 2020-21 / 2022-23 / 2024-25 (tracking error 2-4%/yr), so from 2020 on it no longer represents the held fund. A synthetic hedge of the unhedged FTSE WGBI with EUR/USD was also tested and rejected: out-of-sample R² only 0.61-0.67 and -2.5%/yr bias (the index also holds JPY, GBP, ... and hedging carry can't be rebuilt from EUR/USD alone). |
| LGAP | the held ETF, L&G Asia Pacific ex Japan Equity (IE00BFXR5W90, Solactive Core Developed Markets Pacific ex Japan: Australia, HK, Singapore, NZ; TER 0.10%), EUR prices from justETF, net of TER → grossed up; appended after 2026-01 | vs Curvo LGAP: corr 0.996-0.999, tracking error ~0.9%/yr (exchange-price noise). MSCI **AC** Asia Pacific ex Japan was tried as a proxy and rejected: it is mostly emerging Asia (China, Taiwan, Korea, India) and correlates only 0.92 / 0.82 / 0.63 with the ETF (tracking error 8-12%/yr). |
| MVOL | iShares MSCI World Min Vol (IE00B8FHGS14), justETF EUR prices, appended after 2026-01 | corr 1.000, TE 0.27%/yr (84 months) |
| WRDA | UBS Core MSCI World (IE00BD4TXV59), same | corr 1.000, TE 0.20%/yr (79 months) |
| EXUS | Xtrackers MSCI World ex USA (IE0006WW1TQ4), same | corr 0.998, TE 0.47%/yr (22 months) |
| SP5A | UBS Core S&P 500 (IE00BD4TXW66), same | corr 1.000 but only 5 overlapping months (justETF's EUR history for this class starts 08/2025) |
| GOLD | iShares Physical Gold ETC (IE00B4ND3602), same (any physical-gold ETC tracks the same metal) | corr 0.994, TE 1.37%/yr (84 months) |
| HPRD | H4Z7 ETF EUR prices, net of TER → grossed up by 0.24% (see below) | ±0.5%/month noise, 9 months |
| IWMO | Curvo backtest of the iShares MSCI World Momentum **ETF** (IE00BP3QZ825), net of TER → grossed up by 0.30% | corr 1.0000; the ETF series is exactly 0.30%/yr below the index in every sub-period, i.e. the ETF's TER. The TER table said 0.25% and was corrected to 0.30%. |
| MWEQ | MSCI World Equal Weighted, USD Net → EUR | corr 0.996, mean abs diff 0.07%/month |
| PRAM | MSCI EM, USD Net → EUR | corr 0.9999, 0.04%/month |
| WEBN | MSCI ACWI, USD Net → EUR (WEBN tracks FTSE All-World; the two are near-identical) | corr 0.9999, 0.05%/month |

`raw_curvo/IWVL.csv` was replaced by a newer Curvo export of the same index (identical over the
overlap, 6 more months).

## Automatic updates — `raw_update/`
`scripts/update_data.py` downloads everything after the hand-made exports above, without touching
them: it appends the ECB month-ends to `fx/EURUSD.csv` and writes `raw_update/<TICKER>.csv`
(`month,price,currency,net_of_ter`, from 2025-01 to the last COMPLETE month) plus
`raw_update/SOURCES.json` (what, where from, when). `preprocess.py` chains these returns LAST, after
any `raw_ext/` extension, and prints an overlap check for each series. Sources, all public:

| ticker | update source | why |
|---|---|---|
| XDWS, PRAM, WEBN | MSCI end-of-day service, USD Net (codes 106800, 891800, 892400) | same numbers as the msci.com xlsx exports, identical to the last digit on the overlap |
| MWEQ | justETF, Invesco MSCI World Equal Weight (IE000OEF25S1) | the index code is not in MSCI's public search |
| IWVL, IWMO | justETF, the iShares ETFs (IE00BP3QZB59, IE00BP3QZ825) | the held funds |
| EXUS, GOLD, GOVH, HPRD, LGAP, MVOL, WRDA, SP5A | justETF, the same ISINs as `raw_ext/` | same source as the extension |
| BTOP50 | justETF, **iMGP DBi Managed Futures R EUR (LU2951555403), the held fund** | BarclayHedge refuses automated downloads (HTTP 403) |

Overlap checks of the first run (2 Dec 2026, data to 2026-11), monthly returns: corr ≥ 0.998 and
tracking error ≤ 1.2%/yr for every series except BTOP50. **BTOP50 → DBi:** 15 months
(2025-04 → 2026-06), corr 0.85 with BTOP50 in EUR but only 0.62 with BTOP50 in USD, which confirms
the unhedged EUR conversion used for the index; DBi itself earned +21.8% against +6.0% for BTOP50 in
EUR over those months (a different replication strategy, tracking error 6%/yr), so from 07/2026 on
the series is the fund the investor actually holds. Its TER is in its price and BTOP50's table TER is
0, so nothing is grossed up or deducted. MSCI World Consumer Staples' +12.5% in 10/2026 was checked
against the Xtrackers ETF's own price (+12.6%).

## HPRD after April 2023 — `raw_ext/HPRD.csv`
The Curvo HPRD export stops at 2023-04. From 2023-05 on, the series continues with the
monthly returns of **HSBC FTSE EPRA NAREIT Developed UCITS ETF USD (Acc)** (ticker H4Z7,
IE000G6GSP88, TER 0.24%, unhedged, the accumulating class tracking the same index as HPRD).
Source: month-end EUR market prices from justETF's chart data (dividends included, since the
class accumulates), read 2026-09-23. `scripts/preprocess.py` chains these RETURNS onto the Curvo
level (`_chain_extension`), grossed up by the TER, because every raw source is treated as gross
and the TER is deducted afterwards. Over the 9 overlapping months (2022-08 → 2023-04) the two
sources' monthly returns differ by about ±0.5% a month with alternating sign (exchange prices vs
Curvo's month-end values), with no systematic gap measurable over that short span.

## `fx/EURUSD.csv`
Month-end USD per EUR, three segments (the `source` column says which one each row uses):

- **1999-01 onward:** ECB reference rate, series `EXR.M.USD.EUR.SP00.E` (end of period),
  downloaded 2026-09-23 from
  `https://data-api.ecb.europa.eu/service/data/EXR/M.USD.EUR.SP00.E?format=csvdata`.
- **1998-12:** the official ECU/USD rate of 31-Dec-1998, 1.16675 (the euro replaced the ECU 1:1).
- **1971-01 … 1998-11:** synthetic euro = `1.95583 / (DEM per USD)`, using the fixed DEM/EUR
  conversion rate. The source is `fx/FRED_EXGEUS.csv` (FRED `EXGEUS`, downloaded 2026-09-23),
  which only has MONTHLY AVERAGES because FRED no longer serves the daily `DEXGEUS`. The
  month-end rate is approximated by the geometric mean of this month's and next month's
  averages. Checked against ECB month-ends over 1999-2001: level error ≤ 2%, correlation of
  monthly FX returns 0.87, **FX volatility understated by about 30%** (averaging smooths it).
  Only USD series before 1999 are affected, i.e. BTOP50 1987-1998. The common window of the
  full search universe starts in 1999 and is not affected.

## `TER_table.csv`
`TICKER, TER (% p.a.), TYPE (asset class, used by effective_n_types), CURRENCY (raw source currency)`.
