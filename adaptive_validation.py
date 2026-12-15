"""Fixed strategy sensitivity and expanding-window annual re-selection for QQQ."""
import csv
from dataclasses import dataclass, replace
from itertools import product
from statistics import median

from adaptive_search import BASE, CUT, Data, END, FIELDS, FIRST, PRE, ROOT, candidates, metrics, select
from execution_audit import replay

OUT = ROOT / "results" / "adaptive_validation"
FEE = .0005


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


@dataclass(frozen=True)
class Rule:
    entry: float = 4
    extension: float | None = 10
    normal: float = 50
    reduced: float = 25
    limit: float | None = 35
    exit: float = 1
    ma: int = 200

    def weight(self, ratio):
        if self.extension is not None and ratio > (100+self.extension)/100:
            return self.reduced / 100
        return self.normal / 100


CURRENT = Rule(*BASE)
MODELS = {"current": CURRENT, "higher": Rule(normal=60),
          "constant70": Rule(4, None, 70, 70), "plain": Rule(limit=None)}
HEAT = [
    ("entry", (3, 3.5, 4, 4.5, 5), "exit", (-1, 0, .5, 1, 1.5, 2, 2.5)),
    ("entry", (3, 3.5, 4, 4.5, 5), "limit", (30, 32, 34, 35, 36, 38, 40)),
    ("ma", (180, 190, 200, 210, 220), "limit", (30, 32, 34, 35, 36, 38, 40)),
    ("normal", (30, 40, 50, 60, 70), "reduced", (10, 15, 20, 25, 30, 35, 40)),
    ("extension", (8, 9, 10, 11, 12), "reduced", (10, 15, 20, 25, 30, 35, 40)),
]


def ratios(data, window):
    if window == 200:
        return data.ratio
    dates = sorted(data.funds[0])
    closes = [data.funds[0][d][1] for d in dates]
    if dates.index(FIRST) < window-1:
        raise ValueError("Insufficient moving average warm-up")
    return {d:closes[i]/(sum(closes[i-window+1:i+1])/window)
            for i,d in enumerate(dates) if d >= FIRST}


def run(data, rules, start=CUT, fee=FEE, timing="open"):
    """Parameter changes affect future signals only. A pending order retains its signal size."""
    windows = {rule.ma for rule in rules.values()}
    if len(windows) != 1:
        raise ValueError("Use one rolling average length per replay")
    window = windows.pop()
    ratio = ratios(data, window)
    schedule = {str(y):dict(entry_signal=(100+r.entry)/100, exit_signal=(100+r.exit)/100,
                            drop_level=-100, alloc_base=.5, buy_pct=r.normal/100,
                            alloc_x2=0, alloc_x3=1) for y,r in rules.items()}
    filters, caps = {}, {}
    for d,v in data.vol.items():
        if d <= start:
            continue
        r = rules[int(d[:4])]
        stop = r.limit is not None and v > r.limit/100
        filters[d] = (not stop, stop)
        caps[d] = r.weight(ratio[d])
    return replay(data.funds, schedule, timing, fee, start=start, window=window,
                  filters=filters, entry_cap=caps)[:2]


def fixed(rule):
    return dict.fromkeys(range(2011, 2027), rule)


def fit(windows):
    """Keep all per-fold scores local to that fold. No reading later performance."""
    schedule, records = {}, []
    for end, group in sorted(windows.items()):
        year = int(end[:4]) + 1
        pick = select(group)
        score = group[pick]["local_score"]
        schedule[year] = Rule(*pick)
        records.append(dict(zip(FIELDS,pick), training_end=end, signal_year=year,
                            score=score, ties=sum(abs(row["local_score"]-score)<1e-10
                                                  for row in group.values())))
    return schedule, records


def train(data):
    ends = {max(d for d in data.ratio if d.startswith(str(y))):{} for y in range(2018, 2026)}
    for key in candidates():
        # Each fixed path is causal. Only prefix metrics go to each training fold.
        curve, _ = data.run(key)
        for end, group in ends.items():
            cagr, dd = metrics(curve, FIRST, end)
            group[key] = dict(train_cagr=cagr, train_dd=dd)
    schedule, records = fit(ends)
    write("selection", records)
    return schedule


def walk(data, schedule):
    q = data.funds[0]
    dates = sorted(d for d in q if d >= CUT)
    previous = dict(zip(dates[1:], dates))
    # All accounts have $10,000 at the previous year-end. Passive buys the first open.
    benchmark = {CUT:10000., **{d:10000*q[d][1]/q[dates[1]][0]/(1+FEE) for d in dates[1:]}}
    annual, panels, log = [], [], []
    curves = {"QQQ":benchmark}
    models = {k:fixed(v) for k,v in MODELS.items()}
    models["annual"] = schedule
    for name in ["QQQ", *models]:
        for timing,fee in ([("open",FEE)] if name=="QQQ" else
                           [("open",FEE), ("open",.002), ("close",FEE)]):
            if name == "QQQ":
                curve, fills = benchmark, [(dates[1],"buy")]
            else:
                curve, fills = run(data, models[name], fee=fee, timing=timing)
            row = dict(model=name, timing=timing, fee=fee, fills=len(fills))
            for label,end in [("complete",PRE), ("all",END)]:
                row[label+"_cagr"], row[label+"_dd"] = metrics(curve, CUT, end)
            row["ytd"] = curve[END]/curve[PRE]-1
            panels.append(row)
            if (timing, fee) != ("open", FEE):
                continue
            curves[name] = curve
            begin = CUT
            for year in range(2019,2027):
                end = max(d for d in dates if d.startswith(str(year)))
                annual.append(dict(model=name, year=year, end=end, growth=curve[end]/curve[begin]-1,
                                   dd=metrics(curve,begin,end)[1],
                                   fills=sum(begin < d <= end for d,_ in fills)))
                begin = end
            if name != "QQQ":
                for d,side in fills:
                    s = previous[d]
                    rule = models[name][int(s[:4])]
                    log.append(dict(model=name, signal=s, fill=d, side=side,
                                    tqqq=rule.weight(data.ratio[s]) if side=="buy" else 0.,
                                    ratio=data.ratio[s], vol=data.vol[s]))
    write("summary", panels)
    write("annual", annual)
    write("orders", log)
    write("equity", [dict(date=d, **{k:v[d] for k,v in curves.items()}) for d in dates])


def heatmaps(data):
    # Direct slices. A bad or duplicated result still counts and stays visible.
    rows, local, memo = [], [], {}
    for x, xs, y, ys in HEAT:
        for period, start, end in [("development",FIRST,CUT), ("later",CUT,PRE),
                                    ("full",FIRST,END)]:
            cells = []
            for i,j in product(range(len(xs)),range(len(ys))):
                rule = replace(CURRENT, **{x:xs[i], y:ys[j]})
                if rule.normal < rule.reduced:
                    continue
                if rule not in memo:
                    memo[rule] = run(data, fixed(rule), start=FIRST)
                curve, fills = memo[rule]
                growth, dd = metrics(curve, start, end)
                offset = max(abs(i-xs.index(getattr(CURRENT,x))), abs(j-ys.index(getattr(CURRENT,y))))
                row = dict(period=period, x=x, y=y, xv=xs[i], yv=ys[j], steps=offset,
                           cagr=growth, dd=dd, ratio=growth/dd,
                           fills=sum(start < d <= end for d,_ in fills))
                cells.append(row)
                rows.append(row)
            center = next(r for r in cells if r["steps"]==0)
            ring = [r for r in cells if r["steps"]==1]
            near = [r for r in ring if r["ratio"] >= .90*center["ratio"] and r["dd"]<=center["dd"]+.03]
            local.append(dict(period=period, x=x, y=y, center=center["ratio"], near=len(near),
                              neighbors=len(ring), median=median(r["ratio"] for r in ring),
                              **{key+"_"+stat:fn(r[key] for r in ring) for key in ("cagr","dd","ratio")
                                 for stat,fn in [("min",min),("max",max)]}))
    write("heatmaps", rows)
    write("neighbors", local)


if __name__ == "__main__":
    market = Data.load()
    walk(market, train(market))
    heatmaps(market)
