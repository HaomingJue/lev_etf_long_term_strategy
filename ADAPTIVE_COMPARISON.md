# MA200 Adaptive on SPY and QQQ

The SPY version beat SPY over the full period but trailed unleveraged QQQ. It also lost more than SPY in its worst drawdown. **The 35% volatility rule changed zero SPY trades.** On QQQ, the rule reduced the worst drawdown at a cost of 1.23 percentage points of annualized return. The QQQ alert service compares both versions, with the 35% filter shown first.

## Same rules on both markets

Use the adjusted closing price of SPY for [UPRO](https://www.proshares.com/our-etfs/leveraged-and-inverse/upro) or QQQ for [TQQQ](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq). Both leveraged funds target three times the respective index's daily return. Measure distance from the base fund's 200-session simple moving average including the current close.

1. Enter above 104% of the average. Allocate 50% to the 3× fund, reduced to 25% when the close exceeds 110% of the average. Invest the remainder in the base fund. Allow up days.
2. Exit the 3× fund below 101% of the average. Trim the base fund to 50% if overweight and keep the proceeds in USD cash. Allow holdings to drift between trades.
3. In the filtered runs only, also exit leverage and block new purchases when annualized volatility exceeds the cutoff. Use the sample standard deviation of the base fund's last 20 simple daily returns multiplied by √252. Normal entry criteria still apply after volatility subsides.

## Results in USD, January 3, 2011 through December 11, 2026

| Strategy | Annualized | Maximum drawdown | 2026 YTD | Trade dates |
|---|---:|---:|---:|---:|
| SPY | 13.30% | −33.72% | +4.23% | — |
| SPY Adaptive | 16.58% | −36.50% | −2.52% | 42 |
| SPY Adaptive with 35% cutoff | 16.58% | −36.50% | −2.52% | 42 |
| SPY Adaptive with 20% cutoff | 14.64% | −26.43% | +1.81% | 56 |
| SPY archived annual struct schedule | 18.66% | −52.99% | −22.83% | 39 |
| QQQ | 17.60% | −35.12% | +4.63% | — |
| QQQ Adaptive | 29.01% | −37.05% | +2.52% | 32 |
| QQQ Adaptive with 35% cutoff | 27.78% | −29.71% | +8.67% | 38 |

SPY Adaptive beat SPY in 7 of 15 calendar years through 2025 and 124 of 144 overlapping three-year windows ending by 2025. Results reflect a few very strong years. Annualized returns were 16.25% vs 11.06% in 2011–2018 and 19.85% vs 17.18% in 2019–2025. Starting the measurement in 2015 with positions carried forward gave 14.69% vs 12.70% through December 2026. Next-close fills yielded 17.00% over the full period. Raising costs to 0.20% per side at the next open yielded 16.33%.

## When did volatility matter?

SPY volatility exceeded 35% on 85 sessions, yet the filtered and unfiltered daily equity curves were identical. November 2026 illustrates the weakness. Both versions sold UPRO on November 6, re-entered November 12 and sold again November 18. Volatility at the three preceding closes was 20.08%, 22.38% and 23.06%. Lowering the cutoff to 20% reduced historical drawdown, but the resulting 2015–2026 annualized return was 12.64% against SPY's 12.70%.

QQQ volatility exceeded 35% on 231 sessions. During the 2020 decline the filtered strategy exited March 4 instead of March 10, then re-entered May 6 instead of April 15. The largest drawdown shifted from 2020 to 2024. In 2026, July 6 volatility hit 35.17%, prompting a July 7 sale. On July 7 volatility returned to 31.28% and QQQ was 11.76% above MA200, triggering a July 8 re-entry at only 25% TQQQ. Both versions exited November 3. A 36% cutoff also reduced full-period drawdown to 29.71% but erased the 2026 advantage. The July position reduction explains why the filter helped in autumn even though it did not flag the autumn decline early.

## Starting near the 2026 peak

Median ending returns in CAD from 41 possible May–June opening purchases through December 11 were −1.72% for SPY and −6.56% for either SPY Adaptive version. The worst SPY Adaptive start ended down 10.24%. Fourteen SPY starts and all 41 QQQ starts qualified for reduced leverage. The corresponding QQQ medians were −8.07% for buy and hold, −8.99% for Adaptive and −7.96% with the 35% rule. A new account did not benefit from the same July size reduction as a continuously invested account because it had already started at 25% TQQQ.

## Reproduction and limits

Run `python adaptive_comparison.py` and `python -m unittest test_execution_audit test_adaptive_comparison`. Use Python 3.10+ with the project files. [Summary and cutoff comparisons](results/adaptive_comparison/summary.csv), [yearly returns](results/adaptive_comparison/annual.csv), [signal and trade dates](results/adaptive_comparison/trades.csv), [CAD accounts](results/adaptive_comparison/cad_starts.csv). Figures are decimals. The archived SPY schedule uses its own annual parameters. All other strategy tests use fixed rules.

The [Yahoo Finance price series](https://finance.yahoo.com/quote/UPRO/history/) include 2010 warmup. Simulations start in cash, fill at the next adjusted open with 0.05% cost per side, and measure drawdown on closing equity. The full-period passive benchmarks start at the first close. CAD scenarios use opening purchases with the same trading cost, marking USD holdings at [Bank of Canada indicative daily rates](https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/) with the previous rate on holidays. No taxes, FX spreads or cash interest. This retrospective comparison reuses previously examined data. The cutoff sweep is exploratory and the samples overlap. No claim of statistical significance or protection against future losses follows from these tests.
