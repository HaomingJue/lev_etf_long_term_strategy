"""Replay frozen MA200 schedules with real ETF prices. No optimization or orders."""
from datetime import datetime, timezone
import csv
import json
import math
from pathlib import Path
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent
# Frozen Yahoo prices behind the published results. Yahoo revises its history, so a
# fresh download no longer matches to the cent. Keep this folder when moving the project.
CACHE = ROOT / "price_cache"
START = "2015-01-02"
END = "2026-12-11"


def prices(symbol, extended=False):
    path = CACHE / (symbol + ("-long.json" if extended else ".json"))
    since = 1262304000 if extended else 1388534400
    if not path.exists() or "--refresh" in sys.argv:
        url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
               f"{symbol}?period1={since}&period2=1797120000&interval=1d")
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
    else:
        data = path.read_bytes()
    result = json.loads(data)["chart"]["result"][0]
    quote = result["indicators"]["quote"][0]
    closes = result["indicators"]["adjclose"][0]["adjclose"]
    rows = {}
    for stamp, op, raw, adj in zip(result["timestamp"], quote["open"],
                                   quote["close"], closes, strict=True):
        day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        if day in rows or not all(x and math.isfinite(x) and x > 0 for x in (op, raw, adj)):
            raise ValueError((symbol, day))
        rows[day] = (op * adj / raw, adj)
    if result["meta"]["symbol"] != symbol or max(rows) != END or START not in rows:
        raise ValueError(f"Unexpected coverage for {symbol}")
    CACHE.mkdir(exist_ok=True)
    path.write_bytes(data)
    return rows


def replay(funds, schedule, timing="open", fee=0.0005, *,
           start=START, window=200, filters=None, initial_order=None,
           exit_to_base=False, entry_cap=None):
    # Base, 2x, 3x. SPY schedules only use 3x.
    days = sorted(funds[0])
    first = days.index(start)
    if first < window - 1 or any(f.keys() != funds[0].keys() for f in funds):
        raise ValueError("Missing warmup or mismatched ETF dates")
    close = [funds[0][day][1] for day in days]
    cash, units = 10000., [0., 0., 0.]
    curve, trades = {start: cash}, []
    def buy_order(day, p):
        if entry_cap is not None:
            weight = min(entry_cap[day], p["buy_pct"])
            p = dict(p, buy_pct=weight, alloc_base=1-weight)
        return ("buy", p)

    pending = None
    if initial_order is not None:
        # Fresh account joining a position at the following open.
        if initial_order != start or timing != "open":
            raise ValueError("Initial order requires the start close and next open")
        if filters is None or filters[start] == (True, False):
            pending = buy_order(start, schedule[start[:4]])
    for i in range(first + 1, len(days)):
        day = days[i]
        p = schedule[day[:4]]
        ma = sum(close[i-window+1:i+1]) / window
        allow, force_exit = filters[day] if filters is not None else (True, False)
        def decide():
            if (force_exit or close[i] < ma * p["exit_signal"]) and any(units[1:]):
                return ("exit", p)
            can_buy = not any(units[1:]) if exit_to_base or entry_cap is not None else cash > .01
            if (allow and not force_exit and can_buy and close[i] > ma * p["entry_signal"]
                    and (close[i-1]-close[i])/close[i-1] >= p["drop_level"]):
                return buy_order(day, p)
            return None

        # Delayed fills retain the original signal year's parameters.
        order = decide() if timing == "same" else pending
        if order:
            action, rule = order
            px = [f[day][0 if timing == "open" else 1] for f in funds]
            base = rule["alloc_base"]
            if action == "exit":
                cash += sum(units[j]*px[j] for j in (1, 2)) * (1-fee)
                units[1:] = [0., 0.]
                value = units[0]*px[0]
                excess = value - base*(value+cash)
                if exit_to_base:
                    units[0] += cash/(1+fee)/px[0]
                    cash = 0.
                elif base and excess > .01:
                    units[0] -= excess/px[0]
                    cash += excess*(1-fee)
            else:
                total = cash + sum(u*x for u, x in zip(units, px))
                excess = units[0]*px[0] - base*total
                if (exit_to_base or entry_cap is not None) and excess > .01:
                    units[0] -= excess/px[0]
                    cash += excess*(1-fee)
                    total -= excess*fee
                top = min(cash/(1+fee), base*total - units[0]*px[0])
                if top > .01:
                    units[0] += top/px[0]
                    cash -= top*(1+fee)
                    total -= top*fee
                spend = min(cash/(1+fee), total*min(1-base, rule["buy_pct"]))
                if spend > .01:
                    for j in (1, 2):
                        units[j] += spend*rule[f"alloc_x{j+1}"]/px[j]
                    cash -= spend*(1+fee)
            trades.append((day, action))
        curve[day] = cash + sum(u*f[day][1] for u, f in zip(units, funds))
        if timing != "same":
            pending = decide()
    return curve, trades, [u*f[day][1]/curve[day] for u, f in zip(units, funds)], ma, pending


def report(label, curve):
    years = (datetime.fromisoformat(END)-datetime.fromisoformat(START)).days/365.25
    peak = dd = 0.
    for v in curve.values():
        peak = max(peak, v)
        dd = min(dd, v/peak-1)
    cagr = (curve[END]/curve[START])**(1/years)-1
    print(f"{label:25} {cagr:7.2%} {dd:8.2%} {curve[END]/curve['2025-12-31']-1:8.2%}"
          f" {curve[END]/curve['2026-07-02']-1:8.2%}")


if __name__ == "__main__":
    for ticker, double, triple, variants in [
        ("QQQ", "QLD", "TQQQ", ["maxdd50", "calmar"]),
        ("SPY", None, "UPRO", ["struct"]),
    ]:
        base = prices(ticker)
        funds = [base, prices(double) if double else base, prices(triple)]
        print("                            CAGR       DD      YTD   Jul2+")
        for name, f in [(ticker, base), (triple, funds[2])]:
            report(name, {d: x[1] for d, x in sorted(f.items()) if d >= START})
        for variant in variants:
            path = ROOT/"results"/"walkforward"/f"{ticker}_param_schedule_gridv3_sel{variant}.json"
            schedule = json.loads(path.read_text())
            if not double and any(p["alloc_x2"] for p in schedule.values()):
                raise ValueError("Missing 2x fund")
            for mode, cost in [("same", 0), ("close", .0005), ("open", .0005)]:
                curve, trades, weights, ma, pending = replay(funds, schedule, mode, cost)
                report(f"{variant} {mode}", curve)
                if mode == "same":
                    archived = path.with_name(path.stem.replace("param_schedule", "walkforward_2015-2026") + "_yearly.csv")
                    with archived.open(encoding="utf-8-sig") as stream:
                        for row in csv.DictReader(stream):
                            year = row["Year"]
                            if year == "2026":  # partial year, changed endpoint
                                continue
                            last = max(d for d in curve if d.startswith(year))
                            if not math.isclose(curve[last], float(row["Strategy Value"]), rel_tol=.0001):
                                raise ValueError(f"Archive mismatch: {variant} {year}")
                if mode == "open":
                    print("  last fills", trades[-3:], "weights", [round(w, 4) for w in weights],
                          "price/MA", round(base[END][1], 2), round(ma, 2), "pending", pending)
