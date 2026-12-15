# How much support do the four QQQ Adaptive parameters have?

**The 4% entry has the strongest support.** The precise size reduction has much weaker evidence. A 60% normal TQQQ allocation earned more historically, with larger losses. Keep the current 50% normal and 25% extended allocations as a comparison point for future observations. This research makes no changes to alerts or positions.

## Where the numbers came from

* **Entry at 4% above MA200.** The [original search](README_ARCHIVE.md) tested 61,200 settings for a different dip-buying model. Its [drawdown-constrained QQQ schedule](results/walkforward/QQQ_param_schedule_gridv3_selmaxdd50.json) used 4% entry and 1% exit from 2017 through 2026. The [648-setting follow-up](TQQQ_STUDY.md) selected these thresholds in all six filter families. Those tests required a flat or down day at the chosen setting. Adaptive allows up days.
* **Reduce size above 10%.** This was a precaution for money entering a mature trend after the [recovery study](RECOVERY_STUDY.md). That study compared 8%, 10% and 12% cutoffs on the dip model. It did not establish a best cutoff for the filtered Adaptive rules.
* **50% normal and 25% extended.** Risk choices used to cut the old 90% position, then halve the leveraged sleeve on extended entries. With the balance in QQQ, the initial daily Nasdaq-100 exposures are approximately 2× and 1.5×. [TQQQ targets three times the daily move](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq). Multi-day returns depend on the path of prices.

## Joint search

Run `python adaptive_search.py` and `python -m unittest test_execution_audit test_adaptive_comparison test_adaptive_search` from this directory with Python 3.10+. [Full grid](results/adaptive_search/grid.csv) · [Training choices](results/adaptive_search/stability.csv) · [Sensitivity](results/adaptive_search/stress.csv) · [Fresh starts](results/adaptive_search/starts.csv)

The 1,285 settings cover entry thresholds 2–6% and extension cutoffs 8–14% in one-point steps, normal TQQQ weights 30–70% in ten-point steps and reduced weights 10–50% in five-point steps below the normal size. An additional constant-size choice for each entry and normal size is included in the total. Blank extension denotes constant entry size. Position sizes only apply at entry. Each exit still trims QQQ to at most 50%. The 1% exit and 35% volatility rules stay fixed in the grid.

The simulation uses the same actual adjusted ETF series and [next-open replay](execution_audit.py) as the [original comparison](ADAPTIVE_COMPARISON.md). Signals use completed QQQ closes. The simulation starts in cash on January 3, 2011, with the first decision January 4. QQQ buy and hold starts at the January 3 close. Results use fractional shares and USD with 0.05% per side, no tax, cash interest or FX spread. Drawdowns use closing equity. The separate periods carry positions and restart the drawdown high at the boundary. In CSV output CAGR and returns are decimals and drawdown columns give positive loss magnitudes. The four parameter fields use percentage points.

### How the initial choice held up

Rank combinations using only 2011–2018 annualized return divided by maximum drawdown, taking the median across each combination and its one-step neighbors. Constant-size controls have neighbors in entry and size only. Break ties by own ratio then grid order. The first pick was 4% entry, 9% cutoff and 60%/15% sizing. Cutoffs from 9% through 13% tied on the local score. Compare the fixed pick with later years, reserving 2026 for a separate stress check. The history was already seen during strategy development, so this split cannot provide independent validation.

| Model | 2019–25 CAGR | 2019–25 max drawdown | 2026 to Dec 11 | 2011 to Dec 11, 2026 CAGR | Full max drawdown |
|---|---:|---:|---:|---:|---:|
| QQQ | 22.59% | −35.12% | +4.63% | 17.60% | −35.12% |
| Current 50%/25% | 34.82% | −29.71% | +8.67% | 27.78% | −29.71% |
| Training pick 60%/15%, cutoff 9% | 35.29% | −31.65% | +10.85% | 29.01% | −31.65% |
| 60%/25%, cutoff 10% | 36.37% | −31.65% | +9.47% | 29.32% | −31.65% |
| 50% every entry | 37.71% | −31.68% | +5.25% | 28.62% | −31.68% |
| 70% every entry | 43.37% | −33.35% | +5.19% | 32.41% | −33.35% |

All example strategies use a 4% entry. The 60%/25% row is a one-parameter comparison. The 70% constant weight was the highest-return choice through 2025 and sits at the upper boundary tested. Neither was selected by the original 2011–2018 score. The training pick trailed the current mix in 2019–2022 (25.68% vs 26.88% annualized) and led in 2023–2025 (49.23% vs 46.18%).

## What is stable?

* **Entry.** All eight expanding training samples ending in 2018 through 2025 picked 4%. They share most of their observations. A finer test with today's sizes gave 2019–2025 annualized returns of 34.79%, 34.82% and 34.34% at 3.75%, 4% and 4.25%, all with 29.71% maximum drawdown. Entering at 2% produced 36.14% with 34.26% drawdown.
* **Sizing.** The same expanding searches picked regular weights from 50% through 70% and sometimes skipped the reduction. Only four of the current model's 19 entries used the smaller size. Three occurred by 2025, including the initial purchase. Cutoffs of 9%, 10% and 11% gave identical daily equity curves. In 2026 the July 7 signal was 11.76% above MA200, so a 12% cutoff would have increased the next day's entry from 25% to 50% and lowered the year's return from 8.67% to 5.25%.
* **Execution and volatility.** The current mix returned 27.52% annualized at 0.20% per side and 27.05% at the next close. Moving the volatility limit from 35% to 36% changed its 2026 return from 8.67% to 2.52%. One event can make a cutoff look much better in hindsight.

## Funding an account near a peak

Across 124 eligible month-end signals with 126 subsequent sessions through 2025, 62 were over 10% above MA200. Each simulated account bought at the following open and followed the same rules thereafter. The table shows the 62 extended starts. The last column counts a closing value at least 20% below initial capital at any point in the 126 sessions.

| Normal / extended TQQQ | Median 126-session USD return | Worst drop from initial capital | Starts down at least 20% |
|---|---:|---:|---:|
| 50% / 15% | +12.99% | −21.50% | 1 of 62 |
| 50% / 25% | +14.06% | −22.71% | 2 of 62 |
| 50% / 50% | +17.92% | −25.74% | 7 of 62 |

The two losses for 50%/25% started in December 2021 and January 2022. Overlapping windows share market events and these counts cannot be interpreted as independent probabilities. Across all 124 starts, an 8% cutoff reduced 88 entries and had two such losses. A 10% cutoff reduced 62 and had four. A 12% cutoff reduced 35 and had five.

For all 41 May–June 2026 opening dates, median CAD returns to December 11 were −6.53% for 50%/15%, −7.96% for 50%/25%, −11.58% for 50%/50% and −8.07% for QQQ. The worst drops from starting capital were −14.06%, −15.87%, −20.62% and −17.01% respectively. These accounts use the study's [Bank of Canada daily exchange rates](https://www.bankofcanada.ca/rates/exchange/daily-exchange-rates/) with the last rate on holidays. They illustrate one shared episode and do not reconstruct individual fills.
