import unittest

from adaptive_comparison import adaptive_gates, indicators
from adaptive_search import BASE, Data, candidates, neighbors, select
from recovery_study import simulate


class SearchTest(unittest.TestCase):
    def test_grid_has_no_duplicate_flat_controls(self):
        keys = set(candidates())
        self.assertEqual(len(keys), 1285)
        self.assertEqual(len(keys), len(list(candidates())))
        self.assertIn(BASE, keys)
        self.assertEqual(sum(k[1] is None for k in keys), 25)
        for key in keys:
            self.assertTrue(set(neighbors(key)) <= keys)
            self.assertEqual(key[1] is None, key[2] == key[3])

    def test_later_data_cannot_affect_training_choice(self):
        rows = {k:dict(train_cagr=0.15, train_dd=.20) for k in candidates()}
        rows[BASE]["train_cagr"] = .16
        self.assertEqual(select(rows), BASE)
        for k, row in rows.items():
            row["test_cagr"] = 0 if k == BASE else 1
        self.assertEqual(select(rows), BASE)

    def test_replay_matches_current_strategy_and_keeps_exit_trim_constant(self):
        from datetime import date, timedelta
        days = [(date(2011, 1, 3) + timedelta(days=i)).isoformat() for i in range(-205, 8)]
        base = dict.fromkeys(days, (100., 100.))
        base.update({days[-7]:(100., 120.), days[-6]:(120., 120.),
                     days[-5]:(120., 90.), days[-4]:(90., 90.)})
        data = Data([base]*3, *indicators(base))
        # Isolate sizing and exit handling from volatility on the artificial price jumps.
        data.vol = dict.fromkeys(data.ratio, .20)
        gates = adaptive_gates(data.ratio, data.vol, .35)
        curve, trades = data.run(BASE)
        self.assertEqual(trades, [(days[-6], "buy"), (days[-4], "exit")])
        self.assertEqual((curve, trades), simulate(data.funds, "recovery50", gates)[:2])
        # After sale at 90 the remaining QQQ has approximately half the account value.
        alternate, _ = data.run((4, 10, 60, 15))
        self.assertAlmostEqual(alternate[days[-3]]/alternate[days[-4]]-1, .5*(100/90-1), places=4)


if __name__ == "__main__":
    unittest.main()
