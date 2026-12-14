"""Apply MA200 Adaptive unchanged to SPY/UPRO and QQQ/TQQQ. Research only."""
import csv
import json
from statistics import median

from execution_audit import END, ROOT, START, prices, replay
from recovery_study import FIRST, PRE, load_public, simulate, volatility20
from tqqq_study import metrics

OUT = ROOT / "results" / "adaptive_comparison"
FX_URL = ("https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json"
          "?start_date=2026-04-27&end_date=2026-12-11")
DEFAULT = ("open", .0005)
TRIALS = [DEFAULT, ("close", .0005), ("open", .002)]


def indicators(base):
    dates = sorted(base)
    closes = [base[d][1] for d in dates]
    first = dates.index(FIRST)
    if first < 200:
        raise ValueError("Incomplete MA200 warmup")
    ratio = {dates[i]: closes[i]/(sum(closes[i-199:i+1])/200)
             for i in range(first, len(dates))}
    vol = {dates[i]: volatility20(closes, i) for i in range(first, len(dates))}
    return ratio, vol


def adaptive_gates(ratio, vol, cutoff=None):
    gates = {"recovery50_cap": {d: .25 if r > 1.10 else .50 for d, r in ratio.items()}}
    if cutoff is not None:
        gates["recovery50"] = {d: (v <= cutoff, v > cutoff) for d, v in vol.items()}
    return gates


def summary(curve, benchmark, trades):
    row = {"trade_dates": len(trades)}
    for tag, start, end in [("full", FIRST, END), ("since2015", START, END),
                            ("early", FIRST, "2018-12-31"), ("later", "2018-12-31", PRE),
                            ("post2020", "2020-12-31", PRE)]:
        row[tag+"_cagr"], loss = metrics(curve, start, end)
        row[tag+"_dd"] = -loss
    row["ytd"] = curve[END]/curve[PRE]-1
    row["ytd_dd"] = -metrics(curve, PRE, END)[1]
    months = list({d[:7]:d for d in sorted(curve) if d <= PRE}.values())
    row["wins_3y"] = sum(curve[z]/curve[a] > benchmark[z]/benchmark[a]
                         for a, z in zip(months, months[36:]))
    row["windows_3y"] = len(months)-36
    return row


def fresh_accounts(funds, ratio, gates, fx):
    """Observe 41 possible funding dates. No forced buy below the entry threshold."""
    base = funds[0]
    days = sorted(base)
    for i, d in enumerate(days):
        if not "2026-05-01" <= d <= "2026-06-30":
            continue
        prev = days[i-1]
        if gates is None:
            initial = d
            path = {z: base[z][1]/base[d][0]/1.0005 for z in days[i:]}
        else:
            c, trades, *_ = simulate(funds, "recovery50", gates, start=prev,
                                     initial=prev if ratio[prev] > 1.04 else None)
            initial = trades[0][0] if trades else ""
            path = {z:c[z]/10000 for z in days[i:]}
        cad = {z:v*fx[z]/fx[d]-1 for z,v in path.items()}
        yield dict(funded=d, first_fill=initial, previous_ratio=ratio[prev],
                   usd_end=path[END]-1, cad_end=cad[END], worst_cad=min(cad.values()))


def collect(symbol, triple, fx_rates, tables):
    base, lev = prices(symbol, True), prices(triple, True)
    days = sorted(lev)
    if {d for d in base if d >= days[0]} != lev.keys():
        raise ValueError(f"Calendar mismatch for {symbol}/{triple}")
    b = {d:base[d] for d in days}
    funds = [b, b, lev]  # the tested rules never allocate to the 2x sleeve
    ratio, vol = indicators(b)
    fx = {d:fx_rates[max(z for z in fx_rates if z <= d)] for d in days if d >= "2026-05-01"}
    bench = {d:b[d][1] for d in days if d >= FIRST}
    prior = {d:days[i-1] for i,d in enumerate(days) if i}
    candidates = {"hold": None, "adaptive": None, "vol35": .35,
                  "vol20": .20, "vol25": .25, "vol30": .30, "vol40": .40,
                  "vol34": .34, "vol36": .36}
    if symbol == "SPY":
        candidates["struct"] = None
        schedule = json.loads((ROOT/"results/walkforward/SPY_param_schedule_gridv3_selstruct.json").read_text())
        if any(p["alloc_x2"] for p in schedule.values()):
            raise ValueError("The archived comparison requires a 2x fund")
    for name, cutoff in candidates.items():
        tag = {"symbol": symbol, "model": name}
        gates = None if name == "hold" else adaptive_gates(ratio, vol, cutoff)
        for timing, fee in ([DEFAULT] if name == "hold" else TRIALS):
            if name == "hold":
                curve, trades = bench, []
            elif name == "struct":
                curve, trades, *_ = replay(funds, schedule, timing, fee, start=FIRST)
            else:
                curve, trades, *_ = simulate(funds, "recovery50", gates, timing=timing, fee=fee)
            row = dict(tag, timing=timing, cost=fee, **summary(curve, bench, trades))
            tables["summary"].append(row)
            if (timing, fee) != DEFAULT:
                continue
            if name in ("hold", "adaptive", "vol35"):
                accounts = list(fresh_accounts(funds, ratio, gates, fx))
                tables["cad_starts"].extend(dict(tag, **a) for a in accounts)
                print(symbol, name, "CAD median and minimum ending return",
                      *(f"{fn(a['cad_end'] for a in accounts):.2%}" for fn in (median, min)))
            for d, side in trades:
                s = prior[d]
                tables["trades"].append(dict(tag, signal=s, fill=d, side=side,
                    ratio=ratio[s], vol=vol[s], equity_at_close=curve[d]))
            start = FIRST
            for y in range(2011, 2027):
                end = max(d for d in curve if d.startswith(str(y)))
                tables["annual"].append(dict(tag, year=y, growth=curve[end]/curve[start]-1,
                    benchmark=bench[end]/bench[start]-1, high_vol_days=sum(
                        d.startswith(str(y)) and v > .35 for d,v in vol.items())))
                start = end
            if name == "adaptive":
                reference = curve
            if name == "vol35":
                print(symbol, "sessions above 35% annualized vol", sum(v>.35 for v in vol.values()),
                      "identical curve", reference == curve)
            print(symbol, name, *(f"{row[k]:.2%}" for k in
                ("full_cagr", "full_dd", "ytd", "ytd_dd")), len(trades))


def main():
    observations = load_public("cad.json", FX_URL)["observations"]
    fx = {x["d"]: float(x["FXUSDCAD"]["v"]) for x in observations}
    if max(fx) != END:
        raise ValueError("Incomplete currency series")
    tables = {k:[] for k in ("summary", "trades", "annual", "cad_starts")}
    for symbol, triple in [("SPY", "UPRO"), ("QQQ", "TQQQ")]:
        collect(symbol, triple, fx, tables)
    OUT.mkdir(exist_ok=True, parents=True)
    for name, rows in tables.items():
        with (OUT/(name+".csv")).open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
