# Starting near a peak and participating in a recovery

December 11, 2026 close · QQQ signals · TQQQ exposure

## A simple paper model

Use adjusted QQQ closing prices and the 200-session simple moving average including today's close. Calculate the signal after the close and trade at the next open. For an account following this model, use the same test for a fresh start and a re-entry.

| State | Action |
|---|---|
| No TQQQ, close above 1.04 × MA200 and at most 1.10 × MA200 | Target 50% TQQQ and 50% QQQ. An up day qualifies. |
| No TQQQ, close above 1.10 × MA200 | Target 25% TQQQ and 75% QQQ. This extra limit primarily affects people starting mid-trend. |
| Holding TQQQ, close below 1.01 × MA200 | Sell TQQQ. Trim QQQ to 50% of current equity if overweight. Hold proceeds as USD cash. |
| All other cases | Hold. A new account below the entry threshold stays in cash. |

Let weights drift. Crossing 1.10 while invested does not trigger a rebalance. A TQQQ position can grow above its initial weight. There is no daily stop or guaranteed loss limit. [TQQQ targets three times the Nasdaq-100's daily return](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq). A 50/50 entry gives roughly twice the index's initial daily exposure.

The continuous simulation exited leverage November 3. On December 11 it held 47.48% QQQ and the rest in cash. QQQ closed at $640.57 with a $685.27 MA200. No buy was pending. This describes simulated holdings, not a target for someone who already sold everything.

## Canadian-dollar experience for a new account

Each of 41 May and June trading days starts a separate CAD 10,000 account at the open. All preceding closes exceeded 1.10 × MA200. The old comparison assumes joining an existing position even on days without a fresh dip signal. The November 3 column measures the portfolio at the close on the original model's exit date. The December column assumes continued ownership of the remaining positions.

| Starting mix or strategy | Median Nov 3 return | Worst Nov 3 return | Median Dec 11 return |
|---|---:|---:|---:|
| QQQ | −4.2% | −8.7% | −8.1% |
| 90% TQQQ, original fixed rules | −19.2% | −28.2% | −17.5% |
| 50% TQQQ, original signals | −12.6% | −19.0% | −13.1% |
| Paper model, 25% TQQQ at these entries | −8.4% | −13.8% | −9.0% |

For the 18 openings following a qualifying down or flat day, median returns to November 3 were −18.8% for the original and −8.7% for the proposed model. This is an illustration. Account-level results require actual orders, exchange rates, charges and any cash flows. [Bank of Canada indicative daily averages](https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/) mark USD holdings including cash into CAD, carrying the last observation over holidays. No FX spread, tax, yield on cash or commissions beyond assumed trading costs.

## Longer comparison in USD

January 3, 2011 through December 11, 2026. Same 1.04 entry and 1.01 exit unless indicated. The original comparison applies the 2026 parameters backward. The annually changing schedule in the [execution audit](EXECUTION_AUDIT.md) starts in 2015 and has different results.

| Model in CSV | Change | Annualized | Max drawdown | 2026 YTD | Trade dates |
|---|---|---:|---:|---:|---:|
| QQQ | Buy and hold | 17.6% | −35.1% | +4.6% | — |
| original90 | 90% TQQQ, require flat/down day | 33.8% | −46.1% | −6.2% | 28 |
| core50 | Lower entry size to 50% | 27.8% | −36.8% | −2.0% | 28 |
| no_dip50 | Also allow up days | 28.8% | −36.9% | +2.5% | 32 |
| recovery50 | Also reduce size on extended entries | 29.0% | −37.0% | +2.5% | 32 |
| fast50 | core50 plus entry above MA50, exit below 98% of MA50 | 18.8% | −31.3% | +7.3% | 84 |
| vol50 | core50 plus 35% annualized 20-day volatility exit and gate | 27.1% | −31.2% | +0.4% | 32 |
| qqq_exit50 | core50 with all proceeds moved to QQQ on exit | 29.5% | −44.2% | −1.3% | 28 |

The proposed model beat QQQ in 12 of 15 calendar years through 2025. Its annualized returns were 24.2% in 2011–2018 and 39.0% in 2019–2025 against 14.9% and 22.6% for QQQ. It lagged QQQ in 2026. Moving all fills to the following close yielded 28.2% annualized. Quadrupling one-way costs from 0.05% to 0.20% yielded 28.8%. The tests use actual [historical ETF prices](https://finance.yahoo.com/quote/TQQQ/history/) with adjusted opens, fractional units and closing equity.

### What repeated

QQQ had 12 separate declines of at least 10% from all-time closing highs with peaks and troughs in 2015–2025, followed by three troughs in 2026. Each episode ends on recovery of the old high. This method groups nested selloffs, including 2008 inside the long drawdown from 2000. The October 6 to November 20 decline reached 19.9% and remains open. Dates describe observed price behavior. The study makes no election or geopolitical forecast.

Across the 12 prior episodes, median returns over the 20 sessions after the QQQ low were 11.0% for QQQ, 5.5% for original90 and 9.2% for recovery50. The lows are identified retrospectively for scoring only. After the November 20 low through December 11, QQQ gained 5.3% while recovery50 gained 2.4%. Remaining partly invested still misses some rebounds.

In 1,095 overlapping fresh-start simulations following the original qualifying signals with 126 subsequent sessions ending before 2026, original90 fell at least 20% below starting capital 182 times. Of these, 137 occurred among 497 entries over 10% above MA200. The other 45 occurred among 598 less extended entries. The proposed variant had 29 such losses overall. Overlapping dates are highly dependent. These counts are not independent odds. Strong trends could keep running. Among those 497 extended entries, cutting size can sacrifice substantial upside.

### Limits and follow-up

The 10% extension cutoff applied to only one of 16 buys for the continuously invested proposed simulation, at inception in 2011. The 2026 April 15 entry used 50%. The special cap did nothing for that existing investor in October. The proposed model still lost 20.4% from October 6 to November 3. The cap is primarily a precaution for new money. For sensitivity, cap08 and cap12 vary the original dip model's extension cutoff while extended50 uses 10%. Most of the risk change came from reducing the standard position.

These rules were explored after observing the losses, including 2026. Performance differences are descriptive. There is no untouched validation sample or demonstrated statistical significance. Freeze the rules for forward observation and compare with QQQ and no_dip50, recording actual fills and costs. The original pre-close alert method has been replaced by after-close evaluation. See the [current rule set](README.md).

## Reproduction

Run `python recovery_study.py` and `python -m unittest test_execution_audit` with Python 3.10+. [Results](results/recovery/) contain [individual CAD entries](results/recovery/fresh_cad.csv), [periods and costs](results/recovery/periods.csv), [calendar years](results/recovery/calendar.csv), [trades](results/recovery/trades.csv), [corrections](results/recovery/qqq_corrections.csv), [rebounds](results/recovery/rebounds.csv) and [fresh starts](results/recovery/entry_history.csv). Returns are decimals. Loss magnitudes in periods are positive. Three-year windows overlap and are reported for the default fills only.
