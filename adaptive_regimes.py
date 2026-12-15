"""Paired QQQ/TQQQ moving-block resamples and deliberately constructed stress paths."""
from datetime import date, datetime, timezone
import numpy as np

from adaptive_validation import Data, END, FEE, FIRST, PRE, MODELS, write
from recovery_study import load_public

SEED = 20261214
SCENARIOS = ("blocks20", "blocks63", "gap_rebound", "bear", "whipsaw", "bull", "blocks252")
N = 2000
WARM = 200


def observed(data):
    """Four gross relatives, each from the prior close, aligned by session."""
    dates = sorted(data.funds[0])
    return np.array([[a[d][j]/a[dates[i-1]][1] for a in data.funds[::2] for j in (0,1)]
                     for i,d in enumerate(dates) if FIRST <= d <= PRE])


def proxy(opens, closes, drag=.05):
    # Stylized 3x daily ETF. Drag accrues at the close.
    tape = np.stack((opens, closes, 1+3*(opens-1), 1+3*(closes-1)-drag/252), axis=-1)
    if not np.isfinite(tape).all() or np.any(tape <= 0):
        raise ValueError("Invalid move for daily leverage approximation")
    return tape


def generate(name, rng, n, joint):
    if name.startswith("blocks"):
        length = int(name[6:])
        span = WARM + 3*252
        offsets = rng.integers(0, len(joint)-length+1, (n, (span+length-1)//length))
        index = (offsets[:,:,None] + np.arange(length)).reshape(n,-1)[:, :span]
        return joint[index]
    # Same gentle uptrend before each experiment. The final warm-up close qualifies
    # for a normal entry. Overnight and full-day gross returns share the same gap.
    t = np.arange(252)
    vol = np.full(252, .14)
    if name == "gap_rebound":
        drift = np.full(252, .08/252)
        drift[21:30] = -.006
        drift[30:60] = .0061
        vol[21:60] = .27
    elif name == "bear":
        drift = np.full(252, np.log(.65)/252)
        vol[:] = .24
    elif name == "whipsaw":
        drift = np.diff(.065*np.sin(2*np.pi*np.arange(253)/42))
        vol[:] = .12
    elif name == "bull":
        drift = np.full(252, np.log(1.25)/252)
    else:
        raise ValueError(name)
    gap = rng.normal(size=(n,len(t))) * vol * np.sqrt(.30/252)
    close = gap + rng.normal(size=gap.shape) * vol * np.sqrt(.70/252) + drift
    if name == "gap_rebound":
        gap[:,20] = close[:,20] = np.log(.88)
    opens = np.exp(np.column_stack((np.zeros((n,WARM)), gap)))
    closes = np.exp(np.column_stack((np.full((n,WARM), .0006), close)))
    return proxy(opens, closes)


def paths(tape):
    """Rows are paths. All features end at yesterday's close before today's open."""
    qo, qc, to, tc = np.moveaxis(tape, 2, 0)
    def mean(a, size):
        sums = np.cumsum(np.column_stack((np.zeros(len(a)),a)), axis=1)
        return (sums[:,size:]-sums[:,:-size])/size
    full = np.cumprod(qc, axis=1)
    ratio = full[:,WARM-1:-1] / mean(full[:,:-1], WARM)
    daily = qc[:,WARM-20:-1]-1
    variance = (mean(daily**2,20)-mean(daily,20)**2)*20/19
    vol = np.sqrt(np.maximum(0.,variance)*252)
    def prices(op,cl):
        close = np.cumprod(cl[:,WARM:],axis=1)
        return op[:,WARM:]*np.column_stack((np.ones(len(cl)),close[:,:-1])),close
    return (*prices(qo,qc), *prices(to,tc), ratio, vol)


def play(inputs, rule):
    """Batched execution using the same orders and fees as execution_audit.replay."""
    qo,qc,to,tc,ratio,vol = inputs
    if rule is None:
        return 10000*qc/(qo[:,0:1]*(1+FEE)), np.ones(len(qc))
    if rule.ma != 200:
        raise ValueError("Scenarios only support MA200")
    cash = np.full(len(qo), 10000.)
    base, lev, trades = np.zeros((3,len(cash)))
    curve = np.empty_like(qc)
    for j in range(qo.shape[1]):
        q, t = qo[:,j], to[:,j]
        stop = ratio[:,j] < (100+rule.exit)/100
        if rule.limit is not None:
            stop |= vol[:,j] > rule.limit/100
        sell = stop & (lev>0)
        buy = ~stop & (lev==0) & (ratio[:,j] > (100+rule.entry)/100)
        trades += sell | buy
        if sell.any():
            cash[sell] += (lev*t)[sell]*(1-FEE)
            lev[sell] = 0
            excess = base*q - .5*(cash + base*q)
            trim = np.where(sell & (excess>.01), excess, 0.)
            base -= trim/q
            cash += trim*(1-FEE)
        if buy.any():
            extended = ratio[:,j] > (100+rule.extension)/100 if rule.extension else False
            target = 1-np.where(extended, rule.reduced, rule.normal)/100
            net = cash + base*q
            excess = base*q - target*net
            trim = np.where(buy & (excess>.01), excess, 0.)
            base -= trim/q
            cash += trim*(1-FEE)
            net -= trim*FEE
            add = np.minimum(cash/(1+FEE), target*net-base*q)
            add = np.where(buy & (add>.01), add, 0.)
            base += add/q
            cash -= add*(1+FEE)
            net -= add*FEE
            spend = np.minimum(cash/(1+FEE), net*(1-target))
            spend = np.where(buy & (spend>.01),spend,0.)
            lev += spend/t
            cash -= spend*(1+FEE)
        curve[:,j] = cash + base*qc[:,j] + lev*tc[:,j]
    return curve,trades


def evaluate(name, seed, joint, n=N, batch=500):
    rng = np.random.default_rng(seed)
    results = {k:[] for k in ("QQQ",*MODELS)}
    for i in range(0,n,batch):
        inputs = paths(generate(name,rng,min(n-i,batch),joint))
        for key in results:
            curve,trades = play(inputs,MODELS.get(key))
            peaks = np.maximum.accumulate(np.maximum(curve,10000),axis=1)
            dd = np.max(1-curve/peaks,axis=1)
            growth = (curve[:,-1]/10000)**(252/curve.shape[1])-1
            results[key].append(np.column_stack((growth,dd,trades)))
    benchmark = np.vstack(results["QQQ"])[:,0]
    for key,blocks in results.items():
        g,dd,nt = np.vstack(blocks).T
        yield dict(scenario=name,model=key,paths=n,sessions=inputs[0].shape[1],
                   growth_p05=np.quantile(g,.05),median_growth=np.median(g),
                   median_dd=np.median(dd),dd_p95=np.quantile(dd,.95),
                   drawdown_over30=np.mean(dd>.30),loss_fraction=np.mean(g<0),
                   beat_qqq=np.mean(g>benchmark) if key!="QQQ" else None,
                   median_fills=np.median(nt))


def history(data):
    result = load_public("QQQ-1999.json", "https://query1.finance.yahoo.com/v8/finance/chart/"
                         "QQQ?period1=915148800&period2=1797120000&interval=1d")["chart"]["result"][0]
    dates = [datetime.fromtimestamp(t,timezone.utc).date().isoformat() for t in result["timestamp"]]
    quote = result["indicators"]["quote"][0]
    close = np.array(result["indicators"]["adjclose"][0]["adjclose"])
    opens = close*np.array(quote["open"])/np.array(quote["close"])
    if result["meta"]["symbol"] != "QQQ" or dates[-1]!=END or dates!=sorted(set(dates)):
        raise ValueError("Unexpected extended QQQ coverage")
    def record(tape,start,end,source,drag):
        inputs = paths(tape)
        years = (date.fromisoformat(end)-date.fromisoformat(start)).days/365.25
        for key,rule in {"QQQ":None,**MODELS}.items():
            path,trades = play(inputs,rule)
            v = np.r_[10000.,path[0]]
            yield dict(start_close=start,end=end,source=source,drag=drag,model=key,
                       cagr=(v[-1]/10000)**(1/years)-1, total=v[-1]/10000-1,
                       dd=np.max(1-v/np.maximum.accumulate(v)),fills=int(trades[0]))
    for first,last in [(2000,2002),(2007,2009),(2000,2009),(2011,2025)]:
        i = next(i for i,d in enumerate(dates) if int(d[:4]) == first)
        j = max(i for i,d in enumerate(dates) if int(d[:4]) == last)
        if i <= WARM:
            raise ValueError("Missing QQQ history for warm-up")
        if first==2011:
            # Use the exact same underlying QQQ tape to check the proxy in the ETF era.
            days = sorted(data.funds[0])
            if dates[i-WARM-1:j+1] != [d for d in days if dates[i-WARM-1] <= d <= dates[j]]:
                raise ValueError("Calendar mismatch")
            levels = np.array([[p[d] for p in data.funds[::2]] for d in dates[i-WARM-1:j+1]])
            actual = (levels[1:]/levels[:-1,:,1:2]).reshape(1,-1,4)
            yield from record(actual,dates[i-1],dates[j],"ETF",None)
            op,cl = actual[:,:,0],actual[:,:,1]
        else:
            prior = close[i-WARM-1:j]
            op = (opens[i-WARM:j+1]/prior)[None,:]
            cl = (close[i-WARM:j+1]/prior)[None,:]
        for drag in (.02,.05,.08):
            yield from record(proxy(op,cl,drag),dates[i-1],dates[j],"proxy",drag)


if __name__ == "__main__":
    data = Data.load()
    write("history",list(history(data)))
    joint = observed(data)
    write("regimes", [row for i,name in enumerate(SCENARIOS)
                      for row in evaluate(name,SEED+i,joint)])
