"""Retrospective sizing study. Reuse the original next-open engine, never send alerts."""
import csv
from dataclasses import dataclass
from itertools import product
from statistics import median

from adaptive_comparison import FX_URL, indicators
from execution_audit import END, ROOT, prices, replay
from recovery_study import FIRST, PRE, load_public
from tqqq_study import metrics

OUT = ROOT / "results" / "adaptive_search"
AXES = (range(2, 7), range(8, 15), range(30, 71, 10), range(10, 51, 5))
FIELDS = ("entry", "extension", "normal", "reduced")
BASE = (4, 10, 50, 25)  # All inputs in percentage points
CUT = "2018-12-31"
MID = "2022-12-30"
PERIODS = {"train": (FIRST, CUT), "test": (CUT, PRE), "early_test": (CUT, MID),
           "late_test": (MID, PRE), "pre": (FIRST, PRE), "full": (FIRST, END)}


def candidates():
    for key in product(*AXES):
        if key[3] < key[2]:
            yield key
    # Include a single constant-size control per entry and normal size.
    for entry, normal in product(AXES[0], AXES[2]):
        yield (entry, None, normal, normal)


def neighbors(key):
    yield key
    for i, axis in enumerate(AXES):
        if key[1] is None and i in (1, 3):
            continue
        for j in (axis.index(key[i])-1, axis.index(key[i])+1):
            if 0 <= j < len(axis):
                new = list(key)
                new[i] = axis[j]
                if key[1] is None:
                    new[3] = new[2]
                if new[1] is None or new[3] < new[2]:
                    yield tuple(new)


@dataclass
class Data:
    funds: list
    ratio: dict
    vol: dict

    @classmethod
    def load(cls):
        q, t = prices("QQQ", True), prices("TQQQ", True)
        if {d for d in q if d >= min(t)} != t.keys():
            raise ValueError("ETF calendar mismatch")
        b = {d: q[d] for d in sorted(t)}
        return cls([b, b, t], *indicators(b))

    def run(self, key, *, limit=35, timing="open", fee=.0005, fresh=None):
        entry, extension, normal, reduced = key
        rule = dict(entry_signal=(100+entry)/100, exit_signal=1.01, drop_level=-100,
                    alloc_base=.50, buy_pct=normal/100, alloc_x2=0., alloc_x3=1.)
        # replay overrides the base allocation on entries. The exit trim stays at 50%.
        cap = {d: (reduced if extension is not None and r > (100+extension)/100
                   else normal)/100 for d, r in self.ratio.items()}
        filters = None if limit is None else {
            d: (v <= limit/100, v > limit/100) for d, v in self.vol.items()}
        initial = fresh if fresh and self.ratio[fresh] > rule["entry_signal"] else None
        return replay(self.funds, {str(y):rule for y in range(2011, 2027)}, timing, fee,
                      start=fresh or FIRST, filters=filters, entry_cap=cap, initial_order=initial)[:2]


def details(data, key, windows):
    curve, fills = data.run(key)
    days = list(curve)
    prev = dict(zip(days[1:], days))
    buys = [prev[d] for d, side in fills if side == "buy"]
    small = [s for s in buys if key[1] is not None and data.ratio[s] > (100+key[1])/100]
    row = dict(zip(FIELDS, key), buys=len(buys), reduced_buys=len(small),
               reduced_train=sum(s < CUT for s in small),
               reduced_pre=sum(s < PRE for s in small), trade_dates=len(fills))
    for name, (start, end) in PERIODS.items():
        row[name+"_cagr"], row[name+"_dd"] = metrics(curve, start, end)
    for end, group in windows.items():
        growth, loss = metrics(curve, FIRST, end)
        group[key] = dict(train_cagr=growth, train_dd=loss)
    row["ytd"] = curve[END]/curve[PRE]-1
    row["ytd_dd"] = metrics(curve, PRE, END)[1]
    return row


def select(rows):
    # Freeze scores at the end of 2018. Break exact ties by grid order only.
    for key, row in rows.items():
        group = [rows[k] for k in neighbors(key)]
        row["local_score"] = median(r["train_cagr"]/r["train_dd"] for r in group)
    return max(rows, key=lambda k: (rows[k]["local_score"],
                                   rows[k]["train_cagr"]/rows[k]["train_dd"]))


def stability(windows):
    # Diagnose instability of the search as the training end changes.
    # These are separate fixed backtests, never splice them into a trading record.
    for end, group in windows.items():
        winner = select(group)
        score = group[winner]["local_score"]
        ties = [k for k, r in group.items() if abs(r["local_score"] - score) < 1e-10]
        yield dict(zip(FIELDS, winner), through=end, local_score=score,
                   tied_scores=len(ties), baseline_score=group[BASE]["local_score"])


def save(name, rows):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / (name+".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def stress(data, keys):
    for key in dict.fromkeys(keys):
        for vol, timing, fee in [(35, "open", .0005), (35, "close", .0005),
                                 (35, "open", .002), (34, "open", .0005),
                                 (36, "open", .0005), (None, "open", .0005)]:
            curve, fills = data.run(key, limit=vol, timing=timing, fee=fee)
            row = dict(zip(FIELDS, key), vol=vol, timing=timing, fee=fee, trades=len(fills))
            for name in ("test", "full"):
                row[name+"_cagr"], row[name+"_dd"] = metrics(curve, *PERIODS[name])
            row["ytd"] = curve[END]/curve[PRE]-1
            yield row


def fresh_starts(data, keys):
    """Common funding dates. USD month-end signals, then CAD May-June purchases."""
    days = sorted(data.ratio)
    months = set({d[:7]:d for d in days if d <= PRE}.values())
    rates = load_public("cad.json", FX_URL)["observations"]
    raw = {x["d"]:float(x["FXUSDCAD"]["v"]) for x in rates}
    if max(raw) != END:
        raise ValueError("Incomplete CAD series")
    fx = {d: raw[max(t for t in raw if t <= d)] for d in days if d >= "2026-05-01"}
    for i, signal in enumerate(days[:-1]):
        start = days[i+1]
        cad = "2026-05-01" <= start <= "2026-06-30"
        if cad:
            end = END
        elif (signal in months and i+126 < len(days) and days[i+126] <= PRE and data.ratio[signal] > 1.04
              and data.vol[signal] <= .35):
            end = days[i+126]
        else:
            continue
        for key in keys:
            if key is None:
                q = data.funds[0]
                path = {d: q[d][1]/q[start][0]/1.0005 for d in days[i+1:] if d <= end}
                fill = start
            else:
                curve, orders = data.run(key, fresh=signal)
                path = {d:v/10000 for d,v in curve.items() if start <= d <= end}
                fill = orders[0][0] if orders and orders[0][0] <= end else ""
            if cad:
                path = {d:v*fx[d]/fx[start] for d,v in path.items()}
            yield dict(zip(FIELDS, key or [None]*4), model="adaptive" if key else "QQQ",
                       currency="CAD" if cad else "USD", funded=start, filled=fill, end=end,
                       signal_ratio=data.ratio[signal], growth=path[end]-1,
                       low_vs_start=min(1., min(path.values()))-1)


def main():
    data = Data.load()
    windows = {max(d for d in data.ratio if d.startswith(str(y))):{} for y in range(2018, 2026)}
    rows = {key:details(data, key, windows) for key in candidates()}
    pick = select(rows)
    for key, row in rows.items():
        row["train_pick"] = key == pick
    save("grid", list(rows.values()))
    save("stability", list(stability(windows)))
    controls = [BASE, (4, None, 50, 50), (4, 10, 50, 15), (4, 10, 60, 25), pick]
    save("stress", list(stress(data, controls + [(e/4, 10, 50, 25) for e in range(12, 21)])))
    thresholds = [(4, e, 50, 25) for e in AXES[1] if e != 10]
    save("starts", list(fresh_starts(data, dict.fromkeys([None, *controls, *thresholds]))))
    for key in dict.fromkeys([BASE, pick, max(rows, key=lambda k:rows[k]["pre_cagr"])]):
        print(key, rows[key])


if __name__ == "__main__":
    main()
