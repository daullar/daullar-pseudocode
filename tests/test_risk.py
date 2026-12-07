from fractions import Fraction as Q
from io import StringIO
import unittest

from daullar.__main__ import credit_demo, grid_demo, rebalance_demo
from daullar.basket import DEMO_BASKET, DEMO_PRICES
from daullar.replay import replay
from daullar.risk import assess_credit


class RiskTest(unittest.TestCase):
    def test_collateral_and_reference_can_diverge(self):
        prices = DEMO_PRICES | {"silver": 100}
        row = assess_credit(DEMO_BASKET, {"gold": Q(10, 11)}, 1000, prices)
        self.assertEqual(row["reference_usd"], Q(19, 10))
        self.assertEqual(row["collateral_ratio"], Q(20, 19))
        self.assertEqual(row["status"], "closed")
        self.assertEqual(row["buyer_burn_dau"], 1000)
        self.assertEqual(row["returned"]["gold"], 0)

    def test_matching_basket_shock_preserves_ratio_and_gold_only_liquidates(self):
        rows = credit_demo()
        self.assertEqual(rows["complete_basket"]["collateral_ratio"], 2)
        self.assertEqual(rows["gold_only"]["collateral_ratio"], Q(10, 7))
        self.assertEqual(rows["gold_only"]["status"], "closed")

    def test_immature_auction_exhausts_depth_before_drawing_buffer(self):
        collateral = {"gold": 1, "silver": 10, "miners": 1}
        debt = 4000
        depth = {"gold": Q(1, 2), "silver": 5, "miners": 0}
        first = assess_credit(DEMO_BASKET, collateral, debt, DEMO_PRICES, depth=depth, buffer_dau=100)
        self.assertEqual(first["status"], "auctioning")
        self.assertEqual(first["sold"], depth)
        self.assertEqual(first["buffer_burn_dau"], 0)
        second = assess_credit(DEMO_BASKET, first["unsold"], first["active_debt_dau"],
                               DEMO_PRICES, existing=True, buffer_dau=first["buffer_remaining_dau"])
        self.assertEqual(second["status"], "bad_debt")
        self.assertEqual(second["buffer_burn_dau"], 100)
        self.assertEqual(second["bad_debt_dau"], 1430)

    def test_stale_reference_prevents_the_auction_continuing(self):
        row = assess_credit(DEMO_BASKET, {"gold": 1}, 4000, DEMO_PRICES,
                            stale=("miners",), existing=True, buffer_dau=100)
        self.assertEqual(row["status"], "stale")
        self.assertIsNone(row["reference_usd"])
        self.assertEqual(row["active_debt_dau"], 4000)
        self.assertEqual(row["buffer_remaining_dau"], 100)

    def test_grid_counts_and_worst_debt_are_reproducible(self):
        results = grid_demo()
        self.assertEqual(sum(row["cases"] for row in results.values()), 324)
        self.assertEqual([row["bad_debt_cases"] for row in results.values()], [0, 12, 19, 23])
        self.assertEqual(results["miners"]["worst_bad_debt_dau"], Q(4150, 7))

    def test_rebalance_is_continuous_and_depth_and_fee_gates_are_independent(self):
        results = rebalance_demo()
        ok = results["adequate_depth_and_funding"]
        self.assertEqual(ok["reference_before_usd"], ok["reference_after_usd"])
        self.assertEqual(ok["two_way_turnover_usd"], 360)
        self.assertEqual(ok["fee_usd"], Q(9, 10))
        self.assertTrue(ok["eligible_in_model"])
        self.assertFalse(results["miner_market_unavailable"]["eligible_in_model"])
        self.assertEqual(results["miner_market_unavailable"]["insufficient_depth"], ["miners"])
        self.assertFalse(results["no_fee_funding"]["eligible_in_model"])
        self.assertEqual(results["no_fee_funding"]["fee_shortfall_usd"], Q(9, 10))

    def test_replay_quarterly_reset_preserves_level_at_transition(self):
        prices = StringIO("date,gold,silver,miners\n2024-03-28,2200,25,150\n"
                          "2024-04-01,3300,20,90\n2024-04-02,3500,20,90\n")
        _, reset, final = replay(prices)
        self.assertTrue(reset["quarterly_reset"])
        self.assertEqual(reset["fixed_usd"], reset["quarterly_usd"])
        self.assertNotEqual(final["fixed_usd"], final["quarterly_usd"])

    def test_replay_rejects_bad_order_and_missing_series(self):
        for body in ("", "2024-02-01,1,2,3\n2024-01-01,1,2,3\n", "2024-02-01,1,,3"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                replay(StringIO("date,gold,silver,miners\n" + body))
