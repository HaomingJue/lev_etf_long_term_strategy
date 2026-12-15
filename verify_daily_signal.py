"""Compare the sibling Daily Signal checkout with historical decisions and USD balances."""
import csv
import sys

from adaptive_validation import CUT, FIRST, MODELS, OUT, ROOT, Data, fixed, run


def main():
    src = ROOT.parent / "daily_signal" / "src"
    if not (src / "strategy_signal.py").is_file():
        raise SystemExit("Check out daily-signal as ../daily_signal to run this optional check")
    sys.path.insert(0, str(src))
    from strategy_signal import advance
    from performance import ledger

    data = Data.load()
    q, _, t = data.funds
    days = sorted(q)
    closes = [q[d][1] for d in days]
    for boundary in (FIRST, CUT):
        positions = dict.fromkeys(("filtered", "plain", "higher"), 0)
        records = [dict(date=boundary,positions=positions)]
        orders = {k:[] for k in positions}
        for i in range(days.index(boundary)+1, len(days)):
            _, signals, positions = advance(closes[i-199:i+1],positions)
            records.append(dict(date=days[i],positions=positions))
            for key,signal in signals.items():
                if signal.action in ("BUY","SELL") and i+1 < len(days):
                    orders[key].append((days[i+1],signal.action,signal.size))
        for key,actual in orders.items():
            rule = MODELS["current" if key=="filtered" else key]
            _, fills = run(data, fixed(rule), start=boundary)
            expected = [(d,"BUY",round(100*rule.weight(data.ratio[days[days.index(d)-1]])))
                        if side=="buy" else (d,"SELL",0) for d,side in fills]
            if actual != expected:
                raise ValueError(f"{boundary} order mismatch for {key}")
            print(boundary,key,len(actual),"matching trades")
    with (OUT/"equity.csv").open() as f:
        saved = list(csv.DictReader(f))
    accounts = ledger(records,q,t)
    for i,(row,record) in enumerate(zip(saved, records, strict=True)):
        if row["date"] != record["date"]:
            raise ValueError("Calendar mismatch")
        for name,history in accounts.items():
            ref = float(row["current" if name=="filtered" else name])
            if round(history[i][0],2) != round(ref,2):
                raise ValueError(f"Balance mismatch on {row['date']} for {name}")
    print(len(accounts),"paper accounts matched to the cent for",len(saved)-1,"sessions")


if __name__ == "__main__":
    main()
