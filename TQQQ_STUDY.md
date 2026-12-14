# QQQ signals and TQQQ execution

## Candidate for a forward paper test

Keep the 2026 QQQ MA200 thresholds. Test a volatility exit alongside the original rule. Use the 60% TQQQ version to study smaller drawdowns and keep 90% as a comparison. This earlier experiment predates the [current comparison](ADAPTIVE_COMPARISON.md).

1. After each close, use adjusted QQQ prices including today. Compute the 200-session simple mean and the sample standard deviation of 20 daily simple returns multiplied by √252.
2. When QQQ closes strictly below 1.01 times its mean **or** volatility exceeds 35%, sell all TQQQ at the next open. Trim QQQ to 40% of portfolio value if overweight. Hold remaining proceeds in cash.
3. When QQQ closes flat or down, strictly above 1.04 times its mean, with volatility at or below 35%, top up QQQ toward 40% and invest available cash up to 60% of equity in TQQQ at the next open. The aggressive comparison uses 10% and 90%. Weights drift between trades.
4. Otherwise hold. There is no cooldown. A July 7, 2026 sale reversed on July 8. Record actual spreads, order timing and missed fills before assessing the paper test.

On December 11 QQQ closed at $640.57, MA200 was $685.27 and volatility was 41.97%. Both conditions favored zero leverage. The simulated 60% model held 38.42% QQQ and the balance in cash. The last TQQQ exit filled November 3.

## Comparison from the December 2018 close through December 11, 2026

| Model | Annualized return | Worst drawdown |
|---|---:|---:|
| QQQ | 20.34% | −35.12% |
| TQQQ | 34.34% | −81.66% |
| Original annual maxdd50 | 39.62% | −48.23% |
| Fixed 2026 rules, 90% TQQQ | 38.92% | −46.05% |
| Fixed 90% with volatility exit | 37.97% | −40.67% |
| Fixed 60% | 33.93% | −38.86% |
| Fixed 60% with volatility exit | 32.59% | −33.75% |
| Training winner, 60% with SPY trend | 31.28% | −38.86% |

Most of the improvement over the annual schedule comes from changing sizing and using fixed parameters. Compare each volatility variant with its own fixed control. The 60% volatility version earned 29.92% annualized in 2019–2022 and 35.36% in 2023–2026. It lost 23.90% in 2022. The later period ends December 11. Across the entire 2011–2026 simulation it earned 28.78% annualized with a 33.75% drawdown.

## Research design

Use actual [Yahoo Finance ETF history](https://finance.yahoo.com/quote/TQQQ/history/) from 2010 for warmup. Begin in cash January 3, 2011. Use adjusted opening fills, 0.05% costs per side, USD fractional units, zero cash yield, no taxes or FX. The original annual schedule starts January 2015. Measure losses using closing equity with a new high-water mark at each evaluation boundary. Positions carry across boundaries. [TQQQ targets 3× daily Nasdaq-100 performance](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq). Long-term results depend on the path of returns.

Test MA lengths 180/200/220, entry multiples 1.02/1.04/1.06, exits 0.97/1/1.01, dips 0/0.5%, QQQ weights 10/40%, and six alternatives. The alternatives are no filter, rising MA200 over 20 sessions, positive 63-session QQQ return, SPY above MA200, volatility at most 25% for entry, and the 35% entry and exit rule. Only the last changes exits.

Rank by 2011–2018 median annualized return divided by drawdown across each configuration and its one-step neighbors within a factor family. Use own ratio to break ties within families. All six family leaders used MA200, 1.04/1.01, zero dip and 40% QQQ. SPY confirmation won training and underperformed its plain control later. The 35% exit was identified after inspecting later results, so it needs prospective validation. The existing project's research already used much of this period. Fixed 2026 rules applied backward also have hindsight bias.

Across 108 matched pairs the volatility exit reduced median drawdown by 3.80 percentage points at a 0.90 point median annual return cost. The rising MA filter added 0.38 points of median annual return with zero median drawdown improvement. Momentum, SPY confirmation and the 25% entry gate each cost over three points of median annual return. These overlapping tests share market history.

At 60% sizing the 35% rule had 18 trade dates in the later period. Next-close execution yielded 32.40% annualized and 35.04% drawdown. Raising opening costs to 0.20% gave 32.30% and 33.86%. Exploratory volatility thresholds from 30% through 40% gave 31.95–36.34% annualized and 31.86–38.86% drawdown. At 40% the drawdown benefit disappeared. No threshold guarantees a loss limit.

## Reproduce

Run `python tqqq_study.py --refresh` with Python 3.10+ or omit the flag to reuse cached data. Run `python -m unittest test_execution_audit`. The [results folder](results/tqqq_study/) contains decimal returns and positive loss magnitudes. See [grid](results/tqqq_study/grid.csv), [execution comparisons](results/tqqq_study/sensitivity.csv), [threshold checks](results/tqqq_study/risk.csv), [60% volatility model trades](results/tqqq_study/risk_fills.csv) and [annual returns](results/tqqq_study/risk_annual.csv). Unprefixed fills and annual files refer to the SPY training winner.
