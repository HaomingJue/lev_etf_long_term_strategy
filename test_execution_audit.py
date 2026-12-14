import unittest
from datetime import date, timedelta

from execution_audit import START, replay


class TimingTest(unittest.TestCase):
    def setUp(self):
        base = {(date.fromisoformat(START)-timedelta(days=i)).isoformat(): (100, 100)
                for i in range(200, -1, -1)}
        base.update({"2015-01-05": (110, 110), "2015-01-06": (109, 109),
                     "2015-01-07": (108, 90), "2015-01-08": (85, 85)})
        lev = dict.fromkeys(base, (100, 100))
        lev.update({"2015-01-07": (120, 60), "2015-01-08": (48, 24)})
        self.funds = [base, base, lev]
        self.schedule = {"2015": dict(entry_signal=1.04, exit_signal=1.01,
                                     drop_level=0, buy_pct=1, alloc_base=0,
                                     alloc_x2=0, alloc_x3=1)}

    def test_volatility_exit_with_intact_trend(self):
        self.funds[0]["2015-01-07"] = (110, 110)
        gates = {d: (True, False) for d in self.funds[0]}
        gates["2015-01-07"] = (False, True)
        _, trades, *_ = replay(self.funds, self.schedule, filters=gates)
        self.assertEqual(trades, [("2015-01-07", "buy"), ("2015-01-08", "exit")])
        gates["2015-01-06"] = (False, False)
        self.assertFalse(replay(self.funds, self.schedule, filters=gates)[1])

    def test_gap_on_entry_and_exit(self):
        for mode, value in [("open", 4000), ("close", 4000), ("same", 6000)]:
            curve, trades, weights, _, pending = replay(self.funds, self.schedule, mode, 0)
            self.assertEqual(len(trades), 2)
            self.assertEqual(curve["2015-01-08"], value)
            if mode != "same":
                self.assertEqual(curve["2015-01-07"], 5000 if mode == "open" else 10000)
            self.assertFalse(any(weights))
            self.assertIsNone(pending)

    def test_last_signal_does_not_fill_early(self):
        funds = [{d: x for d, x in f.items() if d < "2015-01-08"} for f in self.funds]
        curve, trades, _, _, pending = replay(funds, self.schedule, fee=.01)
        self.assertEqual(trades, [("2015-01-07", "buy")])
        self.assertEqual(pending[0], "exit")
        self.assertAlmostEqual(curve["2015-01-07"], 5000/1.01)

    def test_late_entry_uses_prior_close_size_and_trims_on_exit(self):
        p = self.schedule["2015"]
        p.update(alloc_base=.5, buy_pct=.5, drop_level=-100)
        caps = {day:.5 for day in self.funds[0]}
        caps["2015-01-06"] = .25
        curve, trades, weights, _, _ = replay(
            self.funds, self.schedule, start="2015-01-06", fee=0,
            initial_order="2015-01-06", entry_cap=caps)
        self.assertEqual(trades, [("2015-01-07", "buy"), ("2015-01-08", "exit")])
        self.assertAlmostEqual(curve["2015-01-07"], 7500*90/108 + 2500*60/120)
        self.assertAlmostEqual(weights[0], .5)
        self.assertEqual(weights[2], 0.)

    def test_reentry_does_not_require_a_down_day(self):
        p = self.schedule["2015"]
        p.update(alloc_base=.5, buy_pct=.5, drop_level=-100)
        caps = {day:.5 for day in self.funds[0]}
        _, trades, *_ = replay(self.funds, self.schedule, entry_cap=caps)
        self.assertEqual(trades, [("2015-01-06", "buy"), ("2015-01-08", "exit")])
