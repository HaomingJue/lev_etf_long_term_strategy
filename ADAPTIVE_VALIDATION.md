# Should Daily Signal retune QQQ Adaptive every year?

**Keep the fixed 50% / 25% model with the 35% volatility filter as the primary alert.** Keep plain Adaptive for comparison. Annual selection added 0.04 percentage points of annualized return in the continuous replay through December 11, 2026 and increased the worst drawdown by 1.94 points. The higher-return 70% model was more exposed to sudden reversals. The historical evidence for the exact exit threshold is weaker than the evidence for moderate position sizing.

Treat this as a model to follow prospectively. A repeat of the earlier crises could produce losses around half the strategy allocation. If a loss of that size would force a sale, keep the strategy on paper. The 29.71% historical drawdown offers no floor for future account value.

## Daily Signal record

Evaluate adjusted QQQ prices after each regular close. Use the 200-session mean including that close, and annualize the sample standard deviation of the last 20 simple daily returns by multiplying by the square root of 252. Compare unrounded values. Orders are modeled at the next regular open.

| Situation | Model instruction |
|---|---|
| QQQ below 101% of MA200 or volatility above 35% | Exit TQQQ or remain out. On exit trim QQQ to 50% if overweight. Hold proceeds in USD cash. |
| Out of TQQQ, volatility at most 35%, QQQ above 104% through 110% of MA200 | Target 50% TQQQ and 50% QQQ. |
| Out of TQQQ, volatility at most 35%, QQQ above 110% of MA200 | Target 25% TQQQ and 75% QQQ. |
| Otherwise | Hold existing positions. Do not rebalance at January 1 or on a crossing of the 110% threshold. |

The allocations refer to capital assigned to this model. The separate plain model ignores volatility. The higher model uses 60% TQQQ for the normal entry, 25% for the extended entry and the primary model's exits. Never combine these allocations. Only the primary action is actionable in the daily alert. The monthly paper report compares all three models with QQQ.

The [parity check](verify_daily_signal.py) against [Daily Signal a791370](https://github.com/HaomingJue/daily-signal/commit/a791370cc53df309160331bbc5cac0b07780325e) matched all 38 primary and 32 comparison orders in the full historical run, including sizes. From the 2018 closing boundary it reproduced all four simulated accounts to the cent on each of 1,998 sessions. This is a historical code check. It does not represent live fills. Run `python verify_daily_signal.py` with the private service checked out as `../daily_signal`. No messaging or brokerage credentials are used.

## Heatmaps

![Five heatmaps of annualized return divided by worst drawdown](results/adaptive_validation/heatmap_full.png)

Each cell varies exactly two inputs. The others stay fixed at today's values. The outlined cell is the current rule. The display uses the same color scale for the [2019–2025 maps](results/adaptive_validation/heatmap_later.png). The underlying [cell data](results/adaptive_validation/heatmaps.csv) give both return and drawdown. The full series begins in cash on January 3, 2011. Measurement in 2019–2025 carries in the existing portfolio to match the prior search.

For a descriptive plateau check, compare the eight adjacent cells including diagonals. Count a cell if it retains at least 90% of the current return-to-drawdown ratio and its drawdown worsens by at most three percentage points. These are judgment calls. The counts are correlated and do not measure statistical significance.

| Pair | 2011–18 | 2019–25 | Full through Dec 11, 2026 |
|---|---:|---:|---:|
| Normal and extended TQQQ weight | 8/8 | 8/8 | 8/8 |
| Extension threshold and reduced weight | 8/8 | 8/8 | 8/8 |
| Entry and volatility | 5/8 | 5/8 | 5/8 |
| MA length and volatility | 5/8 | 5/8 | 5/8 |
| Entry and exit | 1/8 | 4/8 | 3/8 |

Sizing shows a plateau. Timing is much less forgiving. Lowering the exit from 1% above MA200 to 0.5% above MA200 with everything else fixed cut full-period CAGR from 27.78% to 25.03% and deepened drawdown from 29.71% to 36.04%. Only four of 19 historical entries used the reduced weight, so the flat region around the 10% extension trigger provides little independent evidence for that exact value. [Neighborhood statistics](results/adaptive_validation/neighbors.csv)

## Continuous walk-forward

Train on the 1,285 settings in the [previous study](ADAPTIVE_SEARCH.md) from January 2011 through the end of 2018. Expand the training window one year at a time through 2025. Each fold uses only earlier observations to select an entry, extension and two starting weights. The score is the median annualized return divided by drawdown across a candidate and its one-step neighbors, with own ratio then grid order breaking ties. MA200, the 1% exit and 35% volatility remain fixed throughout this selection exercise.

Start all accounts with USD 10,000 at the December 2018 closing boundary. Buy passive QQQ at the first 2019 open. Evaluate each strategy from the first 2019 close, keep its holdings, cash and pending orders across year boundaries, and apply each new selection only to signals during its year. This common cash start explains differences from the earlier study's 2019–2025 figures. All comparisons use adjusted prices and 0.05% cost per side, USD, zero cash yield, fractional shares, closing drawdowns and no tax or FX.

![Continuous equity and drawdown curves](results/adaptive_validation/walk_forward.png)

| Model | 2019–25 CAGR | 2026 to Dec 11 | 2019 to Dec 11, 2026 CAGR | Worst drawdown |
|---|---:|---:|---:|---:|
| QQQ | 22.96% | +4.63% | 20.66% | −35.12% |
| Fixed 50% / 25% | 33.85% | +8.67% | 30.65% | −29.71% |
| Annual selection | 34.52% | +5.19% | 30.69% | −31.65% |
| Fixed 60% / 25% | 35.63% | +9.47% | 32.30% | −31.65% |
| 70% every entry | 42.82% | +5.19% | 37.77% | −33.35% |
| Plain 50% / 25% | 37.96% | +2.52% | 33.20% | −37.05% |

At 0.20% trading cost per side, both annual selection and fixed 50% / 25% produced 30.36% annualized. Delaying trades to the next close gave 29.45% and 29.52% respectively. All eight selections favored a 4% entry. Only 20 buy or exit dates occurred in the annual replay, and a setting can change without ever being traded. For example, there were no 2021 entries. In July 2026 annual selection re-entered at 70% and the primary model re-entered at 25%.

The historical observations had already influenced the design, including the volatility filter. Walk-forward checks the annual selection procedure. It cannot erase earlier research decisions or prove prospective outperformance. See [Bailey et al. on backtest overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf).

[Selections](results/adaptive_validation/selection.csv) · [Yearly returns](results/adaptive_validation/annual.csv) · [Orders](results/adaptive_validation/orders.csv) · [Daily balances](results/adaptive_validation/equity.csv) · [Execution sensitivity](results/adaptive_validation/summary.csv)

## Stress tests

Each of seven experiments uses 2,000 paths shared by every model. Fractions apply only to those generated paths. Changing the recipe changes the results. [All regime results](results/adaptive_validation/regimes.csv)

### Reordering observed markets

Sample consecutive blocks with replacement from 2011–2025, keeping QQQ and TQQQ open and close relatives together. Use 200 warm-up sessions, then trade for 756 sessions from cash with the first decision at the last warm-up close. Short blocks break up long trends. Long blocks preserve more of the observed bull markets and offer fewer distinct episodes.

| Block size | Median fixed CAGR | Median QQQ CAGR | Fixed beats QQQ | Fixed drawdown exceeds 30% |
|---|---:|---:|---:|---:|
| 20 sessions | 18.79% | 18.76% | 55.7% | 69.2% |
| 63 sessions | 18.52% | 18.67% | 52.5% | 69.1% |
| 252 sessions | 25.89% | 20.10% | 71.0% | 45.7% |

The apparent advantage shrinks when sustained trends are disrupted. With 63-session blocks the median drawdown was 33.8% for the current strategy, 36.2% for 60% / 25%, 40.4% for 70% and 22.6% for QQQ.

### Constructed one-year markets

Every simulation starts with a gentle 200-session uptrend that qualifies for the standard allocation. Daily log returns use independent normal shocks with 30% of variance overnight. Both the open gap and the close return are measured from the preceding close. The stylized daily leveraged fund uses three times the simple QQQ return less 5% annual drag divided by 252 at each close. This approximates [TQQQ's daily objective](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) and omits real tracking, spread and financing variation.

| Constructed QQQ path | Median QQQ return | Median fixed return | Median fixed drawdown |
|---|---:|---:|---:|
| 12% overnight fall followed by recovery | +6.88% | −9.94% | −29.84% |
| Six sideways cycles with noisy reversals | ~0% | −20.64% | −35.76% |
| Sustained bear market | −34.65% | −27.86% | −34.43% |
| Steady rally | +24.28% | +38.86% | −17.48% |

The shock hits day 21 at both open and close, then nine sessions have −0.6% mean log return and 30 have +0.61% at 27% annualized volatility. Other sessions use 8% annual log drift and 14% volatility. The sideways path adds a 42-session sinusoid with 6.5% log amplitude to 12% annual noise. The bear and bull paths target −35% and +25% compounded drift at 24% and 14% volatility. These scenarios deliberately test failures. A next-open strategy absorbs overnight gaps and can miss the early rebound while its filters still block leverage.

### Earlier historical crises

Apply the same daily leveraged proxy to actual [QQQ history](https://finance.yahoo.com/quote/QQQ/history/) for the years before TQQQ traded. Each period starts independently in cash with prior QQQ observations for the first signal. The 2000–2009 simulation is a separate continuous path. [All proxy results and drag sensitivity](results/adaptive_validation/history.csv)

| Years | QQQ drawdown | Fixed 50% / 25% drawdown | Plain 50% / 25% drawdown |
|---|---:|---:|---:|
| 2000–02 | −82.96% | −50.62% | −77.09% |
| 2007–09 | −53.40% | −48.42% | −48.42% |
| 2000–09 | −82.96% | −53.79% | −77.54% |

Changing the annual proxy drag from 2% to 8% moved the 2000–2009 fixed drawdown from 53.74% to 53.84%. On the same 2011–2025 signals, the 5% proxy produced 29.08% annualized and 29.95% drawdown, versus 29.06% and 29.71% with actual ETFs. This cross-check does not establish how an unavailable fund would have traded earlier.

## Reproduction

Use Python 3.10+ with NumPy and Matplotlib. Run the following from the research repository. The first run uses the project's dated Yahoo Finance files or downloads them if absent. Regime simulations use seed 20261214 plus scenario index and batches of 500. Drawdown columns in the CSVs are positive loss magnitudes. All returns are decimals.

```sh
python adaptive_validation.py
python adaptive_regimes.py
python validation_charts.py
python -m unittest discover
```

For the next review, save each signal before the next session, record the actual fill and costs if traded, and keep a same-currency QQQ comparison. Review returns, drawdowns, missed rebounds and execution differences on a fixed calendar. Preserve the original record if any rule changes.
