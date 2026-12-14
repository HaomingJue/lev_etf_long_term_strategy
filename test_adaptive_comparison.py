import unittest

from adaptive_comparison import adaptive_gates, fresh_accounts
from recovery_study import volatility20


class AdaptiveTest(unittest.TestCase):
    def test_twenty_returns_only(self):
        closes = [1.] + [100.]*20 + [110., 50.]
        self.assertAlmostEqual(volatility20(closes, 21), .1*(252/20)**.5)
        with self.assertRaises(ValueError):
            volatility20(closes, 19)

    def test_strict_cutoffs(self):
        ratio = {"a":1.10, "b":1.1001}
        vol = {"a":.35, "b":.3501}
        gates = adaptive_gates(ratio, vol, .35)
        self.assertEqual(gates["recovery50_cap"], {"a":.50, "b":.25})
        self.assertEqual(gates["recovery50"], {"a":(True, False), "b":(False, True)})
        self.assertNotIn("recovery50", adaptive_gates(ratio, vol))

    def test_high_volatility_blocks_fresh_entry(self):
        from datetime import date, timedelta
        dates = [(date(2026,4,30)-timedelta(days=n)).isoformat() for n in range(200,-1,-1)]
        b = dict.fromkeys(dates, (100., 100.))
        b.update({"2026-04-30":(110.,110.), "2026-05-01":(110.,110.),
                  "2026-05-04":(110.,110.), "2026-12-11":(110.,110.)})
        fx = dict.fromkeys(b, 1.)
        ratio = dict.fromkeys(b, 1.09)
        vol = dict.fromkeys(b, .20)
        vol["2026-04-30"] = .36
        for cutoff, expected in [(None,"2026-05-01"), (.35,"2026-05-04")]:
            gates = adaptive_gates(ratio, vol, cutoff)
            account = next(fresh_accounts([b,b,b], ratio, gates, fx))
            self.assertEqual(account["first_fill"], expected)
