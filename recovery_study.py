"""Fresh-entry, defensive positioning and rebound study. No live signal changes."""
import csv
import json
from datetime import datetime, timezone
from statistics import stdev
from urllib.request import urlopen

from execution_audit import CACHE, END, ROOT, prices, replay
from tqqq_study import FIRST, metrics

OUT = ROOT/"results"/"recovery"
CAPS = {"extended50":1.10, "cap08":1.08, "cap12":1.12, "recovery50":1.10}
MODELS = {"original90": .90, "core60": .60, "core50": .50, "core30": .30,
          "qqq_exit50": .50, "fast50": .50, "vol50": .50, "no_dip50": .50,
          **dict.fromkeys(CAPS,.50)}
EXIT = "2026-11-03"
PRE = "2025-12-31"


def load_public(name, url):
    path = CACHE/name
    if not path.exists():
        with urlopen(url, timeout=30) as response:
            data = response.read()
        json.loads(data)
        path.write_bytes(data)
    return json.loads(path.read_bytes())


def csv_rows(name, rows):
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT/(name+".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def episodes(q):
    # Non-overlapping declines from all-time closing highs. Troughs for evaluation only.
    peak = low = next(iter(q))
    rows = []
    for d in q:
        if q[d] >= q[peak] or d == END:
            if q[d] < q[low]:
                low = d
            if q[low] <= .90*q[peak]:
                rows.append(dict(peak=peak, trough=low, decline=q[low]/q[peak]-1,
                                 recovered=d if q[d] >= q[peak] else "open"))
            peak = low = d
        elif q[d] < q[low]:
            low = d
    return rows


def volatility20(closes, i):
    """Annualized sample deviation of the last 20 close-to-close returns."""
    if i < 20:
        raise ValueError("21 closing prices required")
    return stdev([closes[j]/closes[j-1]-1 for j in range(i-19,i+1)]) * 252**.5


def states(q):
    days = sorted(q)
    x = [q[d][1] for d in days]
    vol, fast, eligible, distance = {}, {}, {}, {}
    for i, d in enumerate(days):
        if d < FIRST:
            continue
        ratio = x[i]/(sum(x[i-199:i+1])/200)
        ma50 = sum(x[i-49:i+1])/50
        eligible[d] = ratio > 1.04 and x[i] <= x[i-1]
        distance[d] = ratio
        high = volatility20(x, i) > .35
        vol[d] = (not high, high)
        fast[d] = (x[i] > ma50, x[i] < .98*ma50)
    return {"fast50":fast, "vol50":vol}, eligible, distance


def simulate(funds, model, gates, start=FIRST, timing="open", fee=.0005, initial=None):
    weight = MODELS[model]
    rule = dict(entry_signal=1.04, exit_signal=1.01,
                drop_level=-100 if model in ("no_dip50","recovery50") else 0,
                alloc_base=1-weight, buy_pct=weight, alloc_x2=0, alloc_x3=1)
    return replay(funds, {str(y):rule for y in range(2011,2027)}, timing, fee,
                  start=start, filters=gates.get(model), initial_order=initial,
                  exit_to_base=model=="qqq_exit50",
                  entry_cap=gates.get(model+"_cap"))


def main():
    q, t = prices("QQQ", True), prices("TQQQ", True)
    b = {d:q[d] for d in sorted(t)}
    funds = [b,b,t]
    dates = sorted(t)
    gates, eligible, distance = states(q)
    for name, trigger in CAPS.items():
        gates[name+"_cap"] = {d:.25 if v > trigger else .50 for d,v in distance.items()}
    fxdata = load_public("cad.json","https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?start_date=2026-04-27&end_date=2026-12-11")
    fx = {r["d"]:float(r["FXUSDCAD"]["v"]) for r in fxdata["observations"]}
    def cad(d):
        return fx[max(k for k in fx if k <= d)]

    long = load_public("QQQ-1999.json","https://query1.finance.yahoo.com/v8/finance/chart/QQQ?period1=915148800&period2=1797120000&interval=1d")["chart"]["result"][0]
    history = {datetime.fromtimestamp(ts,timezone.utc).date().isoformat():p for ts,p in
               zip(long["timestamp"],long["indicators"]["adjclose"][0]["adjclose"],strict=True)}
    assert max(history)==END and all(v and v>0 for v in history.values())
    events = episodes(history)
    csv_rows("qqq_corrections",events)
    results, jumps, fresh, rolls, yearly, log = [], [], [], [], [], []
    for name in ["QQQ",*MODELS]:
        for timing, fee in [("open",.0005),("close",.0005),("open",.002)]:
            if name=="QQQ":
                curve, trades = {d:b[d][1] for d in dates if d >= FIRST}, []
            else:
                curve,trades,*_=simulate(funds,name,gates,timing=timing,fee=fee)
            row = dict(model=name, timing=timing, cost=fee, fills=len(trades))
            for label, a, z in [("pre",FIRST,PRE),("early",FIRST,"2018-12-31"),
                                ("later","2018-12-31",PRE),("full",FIRST,END)]:
                row[label+"_cagr"],row[label+"_loss"] = metrics(curve,a,z)
            row["ytd"] = curve[END]/curve[PRE]-1
            row["fall"] = curve[EXIT]/curve["2026-10-06"]-1
            results.append(row)
            if (timing,fee) != ("open",.0005):
                continue
            prev = FIRST
            for y in range(2011,2027):
                last = max(d for d in curve if d.startswith(str(y)))
                yearly.append(dict(model=name,year=y,growth=curve[last]/curve[prev]-1,
                                   qqq=b[last][1]/b[prev][1]-1))
                prev = last
            for d, side in trades:
                signal = dates[dates.index(d)-1]
                log.append(dict(model=name, signal=signal, fill=d, side=side,
                                qqq_to_ma200=distance[signal], equity_at_close=curve[d]))
            for e in events:
                d=e["trough"]
                if e["peak"]<FIRST:
                    continue
                j=dates.index(d)
                end=dates[min(j+20,len(dates)-1)]
                jumps.append(dict(model=name, peak=e["peak"], low=d, end=end,
                                  sessions=dates.index(end)-j, decline=curve[d]/curve[e["peak"]]-1,
                                  bounce=curve[end]/curve[d]-1))
            # Every month-end with 3 years of subsequent history before 2026.
            months = list({d[:7]:d for d in curve if d<=PRE}.values())
            changes = [curve[z]/curve[a] > b[z][1]/b[a][1] for a,z in zip(months,months[36:])]
            row["wins_3y"] = sum(changes)
            row["windows"] = len(changes)
            for i,d in enumerate(dates):
                if not "2026-05-01"<=d<="2026-06-30":
                    continue
                if name=="QQQ":
                    future={z:b[z][1]/b[d][0]/1.0005 for z in dates[i:]}
                else:
                    c, orders,*_=simulate(funds,name,gates,start=dates[i-1],initial=dates[i-1])
                    future={z:v/10000 for z,v in c.items() if z>=d}
                fresh.append(dict(model=name, entry=d, eligible=eligible[dates[i-1]],
                                  usd_exit=future[EXIT]-1, cad_exit=future[EXIT]*cad(EXIT)/cad(d)-1,
                                  cad_end=future[END]*cad(END)/cad(d)-1,
                                  worst_cad=min(v*cad(z)/cad(d) for z,v in future.items())-1))
            # Fresh entries on every qualifying signal, measured over 126 sessions.
            for i,d in enumerate(dates[:-126]):
                if not eligible.get(d) or dates[i+126]>PRE:
                    continue
                if name=="QQQ":
                    path=[b[z][1]/b[dates[i+1]][0]/1.0005 for z in dates[i+1:i+127]]
                else:
                    sub=[{z:f[z] for z in dates[i-199:i+127]} for f in funds]
                    c,_,*_=simulate(sub,name,gates,start=d,initial=d)
                    path=[v/10000 for v in list(c.values())[1:]]
                rolls.append(dict(model=name, signal=d, stretched=distance[d]>1.10,
                                  six_month=path[-1]-1, worst=min(path)-1))
    csv_rows("periods",results)
    csv_rows("calendar",yearly)
    csv_rows("trades",log)
    csv_rows("rebounds",jumps)
    csv_rows("fresh_cad",fresh)
    csv_rows("entry_history",rolls)


if __name__=="__main__":
    main()
