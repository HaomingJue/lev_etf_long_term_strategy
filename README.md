# QQQ Adaptive · long-term leveraged ETF research

Two models use QQQ's 200-session moving average to decide when to hold TQQQ. **Adaptive + 35% volatility** is the primary model. **Adaptive** runs alongside it to measure what the volatility rule adds. A separate notification service reports each model after the close. It places no trades.

[Full comparison](ADAPTIVE_COMPARISON.md) · [Trade log](results/adaptive_comparison/trades.csv) · [Annual results](results/adaptive_comparison/annual.csv) · [Original long-form paper](README_ARCHIVE.md)

## Trading rules

Calculate indicators from adjusted QQQ closes including the latest completed regular session. The model assumes orders fill at the following trading day's open. Use each model independently.

| Current state | Condition at the close | Next open |
|---|---|---|
| Out of TQQQ | QQQ above 110% of MA200 | BUY · 25% TQQQ and 75% QQQ |
| Out of TQQQ | QQQ above 104% and at most 110% of MA200 | BUY · 50% TQQQ and 50% QQQ |
| Holding TQQQ | QQQ below 101% of MA200 | SELL · Exit TQQQ. Trim QQQ to 50% only if overweight. Keep proceeds in cash. |
| Otherwise | No change | HOLD an existing position or WAIT out of leverage |

**The primary model also exits TQQQ and blocks entries whenever QQQ volatility exceeds 35%.** This condition takes priority over an entry. Calculate volatility as the sample standard deviation of the last 20 simple daily returns times √252. The comparison model ignores it.

No down day is required. Let weights drift between trades. A move through 110% while already invested does not resize the position. A fresh account below the entry threshold waits in cash. An account that previously exited can retain QQQ. The fixed rules use rolling history across year boundaries and require no January optimization.

## Historical comparison

January 3, 2011 through December 11, 2026 · USD · actual ETF history · next opening prices · assumed 0.05% trading cost per side.

| Strategy | Annualized return | Worst drawdown | 2026 through Dec 11 | Trade dates |
|---|---:|---:|---:|---:|
| QQQ buy and hold | 17.60% | −35.12% | +4.63% | — |
| Adaptive | 29.01% | −37.05% | +2.52% | 32 |
| Adaptive + 35% volatility | 27.78% | −29.71% | +8.67% | 38 |

The filter reduced the historical drawdown by 7.34 percentage points at an annualized return cost of 1.23 points. A July 2026 volatility reading of 35.17% led to a sale and a smaller re-entry the next day. Raising the cutoff to 36% erased the 2026 advantage. That sensitivity is one reason to keep both models under observation.

The same rules on SPY/UPRO earned 16.58% annualized versus 13.30% for SPY with a deeper drawdown. The 35% filter changed no SPY trades. SPY stays in the research comparison and is excluded from the daily alerts.

**Limits.** These are retrospective tests on previously examined data. [TQQQ](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) targets three times the Nasdaq-100's daily performance. Compounding, gaps and real fills can change the outcome. Maximum historical drawdown is no loss limit. The full-period simulations exclude cash interest, taxes, currency conversion and broker-specific slippage. The separate CAD scenarios include indicative exchange rates.

## Reproduce the research

Python 3.10+ with the standard library is sufficient for the following commands. Run them from the repository root. The first data run downloads public prices and CAD rates. Later runs reuse cached files. Raw quotes and credentials are excluded from Git.

```bash
python -m unittest test_execution_audit test_adaptive_comparison
python adaptive_comparison.py
```

The [comparison script](adaptive_comparison.py) writes [summary and sensitivity results](results/adaptive_comparison/summary.csv), [annual returns](results/adaptive_comparison/annual.csv), [trades](results/adaptive_comparison/trades.csv) and [May–June CAD starts](results/adaptive_comparison/cad_starts.csv). The endpoint is fixed for reproducibility. The daily service uses fresh market data.

| Study | Command | Purpose |
|---|---|---|
| [Starting near a peak](RECOVERY_STUDY.md) | `python recovery_study.py` | Position sizing, late entries and rebound participation |
| [Parameter study](TQQQ_STUDY.md) | `python tqqq_study.py` | 648 combinations and volatility sensitivity |
| [Weekly averages](results/tqqq_study/weekly.csv) | `python weekly_study.py` | 50-week and 200-week alternatives |
| [Execution audit](EXECUTION_AUDIT.md) | `python execution_audit.py` | Archived annual schedules with delayed fills |

## Archive

The [original paper](README_ARCHIVE.md) preserves the pre-Adaptive README and its links to historical results. The old optimizer, backtester, walkthrough and annual schedules remain available for replication. References in that paper to live parameters and annual retuning describe the earlier model.
