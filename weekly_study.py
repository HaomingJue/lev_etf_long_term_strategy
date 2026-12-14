from datetime import date
from statistics import mean
from tqqq_study import prices, replay, metrics, ROOT, START, END, CUT, json, save, OUT


def weekly(q):
    days = sorted(q)
    closes = []
    result = {}
    for i, day in enumerate(days):
        stamp = date.fromisoformat(day)
        # Last trading day of each completed ISO week, including holiday weeks.
        if i+1 < len(days):
            complete = stamp.isocalendar()[:2] != date.fromisoformat(days[i+1]).isocalendar()[:2]
        else:
            complete = stamp.weekday() == 4
        if complete:
            closes.append(q[day][1])
        if len(closes) >= 200:
            result[day] = (closes[-1], mean(closes[-50:]), mean(closes[-200:]))
    return result


def main():
    q, t = prices("QQQ", True), prices("TQQQ", True)
    b = {d:q[d] for d in sorted(t)}
    weeks = weekly(q)
    print("Last weekly close, SMA50, SMA200", weeks[END])
    annual = json.loads((ROOT/"results/walkforward/QQQ_param_schedule_gridv3_selmaxdd50.json").read_text())
    rows = []
    for model, schedule in [("annual", annual), ("fixed", {y:annual["2026"] for y in annual})]:
        for signal in ["none", "50w", "200w", "50w>200w"]:
            state = {d: {"none":True, "50w":p>a, "200w":p>z, "50w>200w":a>z}[signal]
                     for d,(p,a,z) in weeks.items() if d >= START}
            for mode in (["baseline"] if signal=="none" else ["gate","gate_exit","replace"]):
                rules = schedule
                if mode=="replace":
                    # The last completed weekly state alone determines exposure.
                    rules = {y:dict(p,entry_signal=0,exit_signal=0,drop_level=-100)
                             for y,p in schedule.items()}
                gates = {d:(ok, not ok and mode in ("gate_exit","replace")) for d,ok in state.items()}
                curve,trades,*_ = replay([b,b,t],rules,filters=gates)
                if signal=="none":
                    reference = trades
                g,loss = metrics(curve,START,END)
                g2,loss2 = metrics(curve,CUT,END)
                rows.append(dict(model=model,signal=signal,mode=mode,cagr=g,drawdown=-loss,
                                 later_cagr=g2,later_drawdown=-loss2,fills=len(trades),
                                 same_trades=trades==reference,blocked_sessions=sum(not x for x in state.values())))
                print(model,signal,mode,*(round(v*100,2) for v in (g,loss,g2,loss2)),len(trades),trades==reference,rows[-1]["blocked_sessions"])
    OUT.mkdir(exist_ok=True, parents=True)
    save("weekly.csv",rows)


if __name__=="__main__":
    main()
