import unittest
from datetime import date,timedelta

import numpy as np

from adaptive_regimes import generate, paths, play, proxy, WARM
from adaptive_validation import Data, CURRENT, fit, MODELS, run, candidates
from execution_audit import replay


class ValidationTest(unittest.TestCase):
    def test_selection_uses_only_previous_years(self):
        def group(pick):
            return {k:dict(train_cagr=.21 if k==pick else .2,train_dd=.2) for k in candidates()}
        a, b = (4,10,50,25), (5,None,70,70)
        windows = {"2018-12-31":group(a),"2019-12-31":group(b)}
        sched, _ = fit(windows)
        self.assertEqual(sched[2019],CURRENT)
        self.assertEqual(sched[2020].normal,70)
        windows["2019-12-31"] = group(a)
        self.assertEqual(fit(windows)[0][2019],sched[2019])

    def test_order_and_holdings_survive_annual_parameter_change(self):
        start = "2019-12-30"
        dates = [(date.fromisoformat(start)+timedelta(days=i)).isoformat() for i in range(-201,4)]
        q = dict.fromkeys(dates,(100,100))
        q.update({dates[-3]:(100,106),dates[-2]:(106,106),dates[-1]:(106,106)})
        t = dict.fromkeys(dates,(100,100))
        t[dates[-1]]=(100,120)
        data = Data([q,q,t],dict.fromkeys(dates,1.06),dict.fromkeys(dates,0.))
        curve,fills = run(data,{2019:CURRENT,2020:MODELS["constant70"]},start=start,fee=0)
        self.assertEqual(fills,[(dates[-2],"buy")])
        self.assertAlmostEqual(curve[dates[-1]],11000.)

    def test_scenario_engine_matches_original_replay_including_costs(self):
        tape = generate("whipsaw",np.random.default_rng(7),1,None)
        dates = [(date(2018,1,1)+timedelta(days=i)).isoformat() for i in range(tape.shape[1])]
        def fund(cols):
            o,c = tape[0,:,cols],tape[0,:,cols+1]
            cumulative = np.cumprod(c)
            return dict(zip(dates,zip(o*np.r_[1,cumulative[:-1]], cumulative)))
        q,t = fund(0),fund(2)
        inputs = paths(tape)
        for rule in MODELS.values():
            alloc = dict(buy_pct=rule.normal/100, alloc_base=.5, drop_level=-100,
                         entry_signal=1.04,exit_signal=1.01,alloc_x2=0,alloc_x3=1)
            caps = {d:rule.weight(r) for d,r in zip(dates[WARM-1:],inputs[4][0])}
            gates = {d:(v<=.35,v>.35) for d,v in zip(dates[WARM-1:],inputs[5][0])}
            caps[dates[-1]], gates[dates[-1]] = .25,(True,False)
            curve,orders,*_ = replay([q,q,t],{"2018":alloc,"2019":alloc},start=dates[WARM-1],
                                      initial_order=dates[WARM-1],entry_cap=caps,
                                      filters=gates if rule.limit else None)
            v,count = play(inputs,rule)
            self.assertGreater(len(orders),1)
            self.assertEqual(len(orders),count[0])
            np.testing.assert_allclose(v[0],list(curve.values())[1:],atol=1e-7,rtol=0)

    def test_close_cannot_avoid_overnight_loss(self):
        tape = generate("gap_rebound",np.random.default_rng(10),2,None)
        # Keep the account invested before the shock. Random pre-shock losses
        # can otherwise generate a perfectly valid earlier exit.
        tape[:,WARM:WARM+20,:] = 1.
        inputs = paths(tape)
        self.assertTrue(np.all(inputs[-2][:,0]>1.04))
        self.assertTrue(np.all(inputs[-2][:,0]<1.10))
        altered = tape.copy()
        altered[:,WARM+20:,:] = 1.
        a, _ = play(inputs,CURRENT)
        b, _ = play(paths(altered),CURRENT)
        np.testing.assert_allclose(a[:,:20],b[:,:20])
        self.assertTrue((a[:,20]<b[:,20]*.87).all())
        with self.assertRaises(ValueError):
            proxy(np.ones(1),np.array([.6]))


if __name__ == "__main__":
    unittest.main()
