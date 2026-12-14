# Execution review | December 13, 2026

**Paper-test QQQ `calmar` first.** Its lower historical loss makes it easier to sustain than `maxdd50`. A loss exceeding 30% remains plausible. Keep SPY `struct` in research given its small historical advantage relative to drawdown. IWM was excluded based on the original study.

## Frozen annual rules, January 2, 2015 through December 11, 2026

Trades fill at the next session's open with an assumed 0.05% cost each way. Drawdown measures the largest decline from a previous closing portfolio high. The July column starts at the July 2 close to separate recent performance from most of the original study.

| Portfolio | Annualized return | Max drawdown | 2026 YTD | Since July 2 |
|---|---:|---:|---:|---:|
| QQQ | 17.39% | −35.12% | +4.63% | −10.01% |
| QQQ calmar | 25.02% | −30.18% | +0.23% | −10.47% |
| QQQ maxdd50 | 33.28% | −60.58% | −6.21% | −17.01% |
| TQQQ | 30.51% | −81.66% | −12.38% | −37.27% |
| SPY | 12.70% | −33.72% | +4.23% | −5.07% |
| SPY struct | 15.67% | −52.99% | −22.83% | −14.34% |

The maxdd50 decline ran from July 20, 2015 to June 27, 2016. Calendar-year losses obscure declines spanning two years. The selector filters training results and can change parameters each year. It cannot impose a future drawdown ceiling.

Changing fills to the next close with the same costs gave annualized returns of 24.27% for calmar, 31.49% for maxdd50 and 15.70% for struct. Their drawdowns were 30.10%, 63.66% and 49.74%. The historical QQQ advantage survived both timing assumptions. All three strategies trailed their unleveraged benchmarks since July 2. Five months is too short to settle whether the advantage persists.

## Model state at December 11

QQQ closed at $640.57 against an adjusted 200-session mean of $685.27. Both QQQ simulations exited leverage November 3. Calmar retained 18.96% QQQ and maxdd50 retained 9.42% QQQ, with the balance in cash. SPY closed at $705.29 against $733.24 and struct was all cash following its November 23 exit. No orders were pending. These weights reflect prior simulated positions.

For the rest of 2026 the QQQ rules require a flat or down adjusted close strictly above 1.04 times the updated mean to buy, and a close below 1.01 times that mean to exit leverage. Log the signal after the close and compare the following opening fill with the simulation. Avoid carrying these parameters into 2027 without a new review. Freeze the selection method before evaluating more data.

## Reproduction and limits

Run `python execution_audit.py --refresh` and `python -m unittest test_execution_audit` with Python 3.10+. The first command retrieves [Yahoo Finance historical prices](https://finance.yahoo.com/quote/QQQ/history/) for the fixed period. Omit the flag to reuse cached data. The audit uses 2014 warmup, adjusted closes and opens scaled by adjusted close divided by raw close. It checks all 33 complete strategy year-end balances against the same-close, zero-cost archives within 0.01%. Partial 2026 endpoints differ. The archived QQQ balance matches June 12 in this feed, one session after the ledger date.

The original optimizer and saved gridv3 schedules remain unchanged. Their selection used historical same-close simulations. Replaying them tests fill sensitivity and cannot eliminate selection bias. The USD simulation assumes fractional units, zero cash yield, no taxes or currency conversion and no extra gap slippage. Actual fills, intraday losses and future returns can differ. [QLD](https://www.proshares.com/our-etfs/leveraged-and-inverse/qld) and [TQQQ](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) target daily multiples. [The SEC explains](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-alerts/sec) how volatility and compounding affect longer holds.
