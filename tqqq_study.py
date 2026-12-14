"""TQQQ parameter and factor study. Run from this directory with Python 3.10+."""
import csv
import json
from datetime import date
from itertools import product
from statistics import mean, median, stdev
from execution_audit import prices, replay, ROOT, START, END

FIRST = "2011-01-03"
CUT = "2018-12-31"
MID = "2022-12-30"
OUT = ROOT / "results" / "tqqq_study"
GRID = [(180, 200, 220), (1.02, 1.04, 1.06), (.97, 1., 1.01),
        (0., .005), (.1, .4)]
FACTORS = ["plain", "slope", "momentum", "spy_trend", "vol25", "vol35exit"]
CONTROL = (200, 1.04, 1.01, 0., .1, "plain")
FIELDS = ["ma", "entry", "exit", "drop", "base", "factor"]


def make_filters(q, spy, threshold=.35):
    days = sorted(q)
    x = [q[d][1] for d in days]
    y = [spy[d][1] for d in days]
    ret = [0.] + [b/a-1 for a, b in zip(x, x[1:])]
    filters = {key: {} for key in FACTORS}
    for i, d in enumerate(days):
        if d < FIRST:
            continue
        vol = stdev(ret[i-19:i+1]) * 252**.5
        # SMA200 change over 20 sessions equals the scaled difference
        # between the incoming and outgoing 20 closes.
        gates = [True, sum(x[i-19:i+1]) > sum(x[i-219:i-199]),
                 x[i] > x[i-63], y[i] > mean(y[i-199:i+1]), vol <= .25, vol <= threshold]
        for key, allow in zip(FACTORS, gates, strict=True):
            filters[key][d] = (allow, key == "vol35exit" and not allow)
    return filters


def metrics(curve, start, end):
    years = (date.fromisoformat(end)-date.fromisoformat(start)).days/365.25
    growth = (curve[end]/curve[start])**(1/years)-1
    high = loss = 0.
    for d, v in curve.items():
        if start <= d <= end:
            high = max(high, v)
            loss = max(loss, 1-v/high)
    return growth, loss


def run(funds, filters, key, start=FIRST, timing="open", fee=.0005):
    ma, entry, exit_level, dip, base, factor = key
    rule = dict(entry_signal=entry, exit_signal=exit_level, drop_level=dip,
                alloc_base=base, buy_pct=1-base, alloc_x2=0., alloc_x3=1.)
    return replay(funds, {str(y): rule for y in range(2011, 2027)}, timing, fee,
                  start=start, window=ma, filters=filters[factor])


def select(train):
    # Use only development Calmar ratios. Change one parameter by one grid step.
    scores = {}
    for key in train:
        nearby = [train[key]]
        for i, axis in enumerate(GRID):
            for alt in axis:
                if abs(axis.index(alt)-axis.index(key[i])) == 1:
                    nearby.append(train[key[:i]+(alt,)+key[i+1:]])
        scores[key] = median(nearby)
    picks = {f: max((k for k in train if k[-1] == f),
                    key=lambda k: (scores[k], train[k])) for f in FACTORS}
    return scores, picks, max(picks.values(), key=lambda k: scores[k])


def save(name, rows):
    with (OUT/name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    q, lev, spy = [prices(t, True) for t in ("QQQ", "TQQQ", "SPY")]
    if q.keys() != spy.keys() or {d for d in q if d >= min(lev)} != lev.keys():
        raise ValueError("ETF calendar mismatch")
    base = {d:q[d] for d in sorted(lev)}
    funds = [base, base, lev]
    filters = make_filters(q, spy)
    rows, train = {}, {}
    for key in product(*GRID, FACTORS):
        curve, trades, *_ = run(funds, filters, key)
        row = dict(zip(FIELDS, key))
        for label, a, b in [("train", FIRST, CUT), ("early", CUT, MID),
                            ("late", MID, END), ("test", CUT, END)]:
            g, dd = metrics(curve, a, b)
            row[label+"_cagr"], row[label+"_loss"] = g, dd
        train[key] = row["train_cagr"]/row["train_loss"]
        row["test_fills"] = sum(d > CUT for d, _ in trades)
        rows[key] = row
    scores, picks, winner = select(train)
    for k, row in rows.items():
        row["local_train_score"] = scores[k]
        row["family_pick"] = k == picks[k[-1]]
        row["winner"] = k == winner
    save("grid.csv", list(rows.values()))
    print("Development selection", winner)
    for k in [CONTROL, *picks.values()]:
        print(k, *(round(v*100, 2) for v in list(rows[k].values())[6:14]), rows[k]["test_fills"])
    for f in FACTORS:
        pairs = [(r, rows[k[:-1]+("plain",)]) for k,r in rows.items() if k[-1]==f]
        print(f, "paired CAGR and loss deltas (pp)", *[round(100*median(a[m]-b[m] for a,b in pairs),2)
              for m in ("test_cagr","test_loss")])
    schedule = json.loads((ROOT/"results/walkforward/QQQ_param_schedule_gridv3_selmaxdd50.json").read_text())
    # Exploratory sensitivity after reviewing the original validation results.
    risk = []
    for threshold in (.30, .325, .35, .375, .40):
        gates = make_filters(q, spy, threshold)
        for weight in (.1, .4):
            key = (200, 1.04, 1.01, 0., weight, "vol35exit")
            for mode, fee in [("open", .0005), ("close", .0005), ("open", .002)]:
                curve, trades, weights, ma, pending = run(funds, gates, key, timing=mode, fee=fee)
                rec = dict(limit=threshold, base=weight, timing=mode, cost=fee)
                for name, start, end in [("train", FIRST, CUT), ("test", CUT, END),
                                         ("full", FIRST, END)]:
                    rec[name+"_cagr"], rec[name+"_loss"] = metrics(curve, start, end)
                risk.append(rec)
                if threshold == .35 and mode=="open" and fee==.0005 and weight==.4:
                    save("risk_fills.csv", [dict(date=t, action=action, equity_at_close=curve[t])
                                             for t, action in trades])
                    save("risk_annual.csv", [dict(year=y, growth=curve[max(d for d in curve if d[:4]==str(y))]/
                         curve[max(d for d in curve if d[:4]==str(y-1))]-1) for y in range(2012,2027)])
                    print("risk", weights, ma, pending, trades[-4:])
    save("risk.csv", risk)
    summary = []
    for label, key in [("annual",None), ("fixed",CONTROL),
                       ("risk40",(200,1.04,1.01,0.,.4,"vol35exit")),
                       ("risk10",(200,1.04,1.01,0.,.1,"vol35exit")), ("selected",winner),
                       ("selected_plain",winner[:-1]+("plain",)),
                       ("original_plus_factor",CONTROL[:-1]+(winner[-1],))]:
        for timing, fee in [("open",.0005), ("close",.0005), ("open",.002)]:
            args = dict(start=START, timing=timing, fee=fee)
            curve, trades, weights, ma, pending = (run(funds, filters, key, **args) if key
                else replay(funds, schedule, **args))
            a,b = metrics(curve, START, END)
            c,d = metrics(curve, CUT, END)
            summary.append(dict(model=label,timing=timing,fee=fee,cagr=a,loss=b,
                                test_cagr=c,test_loss=d,ytd=curve[END]/curve["2025-12-31"]-1))
            print(label,timing,fee,*(round(v*100,2) for v in (a,b,c,d,summary[-1]["ytd"])))
            if label=="selected" and timing=="open" and fee==.0005:
                print(weights, ma, pending, trades[-3:])
                save("fills.csv", [dict(date=t, action=action, equity_at_close=curve[t]) for t, action in trades])
                save("annual.csv", [dict(year=y, growth=curve[max(d for d in curve if d[:4]==str(y))]/
                    curve[max(d for d in curve if d[:4]==str(y-1))]-1) for y in range(2019,2027)])
    save("sensitivity.csv", summary)
    for t, series in [("QQQ",q),("TQQQ",lev)]:
        print(t,metrics({d:series[d][1] for d in sorted(series)},CUT,END))


if __name__ == "__main__":
    main()
