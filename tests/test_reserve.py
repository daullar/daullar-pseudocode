from fractions import Fraction as Q
import unittest

from daullar.basket import DEMO_BASKET, DEMO_PRICES, WEIGHTS, Basket
from daullar.reserve import Reserve


class ReserveTest(unittest.TestCase):
    def setUp(self):
        self.reserve = Reserve(DEMO_BASKET)

    def mint(self, dau=100):
        self.reserve.mint("deposit", "alice", dau, DEMO_BASKET.in_kind(dau))

    def test_reference_units_are_positive_and_weights_exact(self):
        self.assertEqual(DEMO_BASKET.reference(DEMO_PRICES), 1)
        self.assertEqual(
            {a: q * DEMO_PRICES[a] for a, q in DEMO_BASKET.units.items()}, WEIGHTS,
        )
        self.assertEqual(DEMO_BASKET.reference(DEMO_PRICES | {"miners": 45}), Q(93, 100))

    def test_mint_transfer_and_full_redemption_reconcile(self):
        self.mint()
        self.reserve.transfer("pay", "alice", "bill", 25)
        self.assertEqual(self.reserve.redeem("redeem-b", "bill", 25), DEMO_BASKET.in_kind(25))
        self.assertEqual(self.reserve.supply, 75)
        self.reserve.redeem("redeem-a", "alice", 75)
        self.assertEqual(self.reserve.supply, 0)
        self.assertEqual(self.reserve.inventory, DEMO_BASKET.in_kind(0))

    def test_every_command_retry_is_idempotent(self):
        self.mint()
        self.mint()
        for _ in range(2):
            self.reserve.transfer("pay", "alice", "bill", 25)
            self.assertEqual(self.reserve.redeem("out", "bill", 25), DEMO_BASKET.in_kind(25))
        self.assertEqual(self.reserve.balance("alice"), 75)
        self.assertEqual(self.reserve.balance("bill"), 0)
        self.assertEqual(self.reserve.supply, 75)

    def test_duplicate_receipt_cannot_issue_again_under_changed_terms(self):
        self.mint()
        with self.assertRaisesRegex(ValueError, "Event ID reused"):
            self.reserve.mint("deposit", "bill", 100, DEMO_BASKET.in_kind(100))
        self.assertEqual(self.reserve.balance("bill"), 0)
        self.assertEqual(self.reserve.supply, 100)

    def test_mismatched_deposit_and_overspend_do_not_mutate(self):
        with self.assertRaises(ValueError):
            self.reserve.mint("deposit", "alice", 100, DEMO_BASKET.in_kind(99))
        self.assertEqual(self.reserve.supply, 0)
        self.mint()
        for operation in (
            lambda: self.reserve.transfer("bad", "alice", "bill", 101),
            lambda: self.reserve.redeem("bad", "alice", 101),
        ):
            with self.assertRaisesRegex(ValueError, "Insufficient DAU"):
                operation()
        self.assertEqual(self.reserve.inventory, DEMO_BASKET.in_kind(100))
        self.assertEqual(self.reserve.balance("alice"), 100)

    def test_short_inventory_stops_settlement_and_never_credits_excess(self):
        self.mint()
        observed = self.reserve.inventory
        observed["silver"] -= Q(1, 100)
        observed["gold"] += 1
        self.assertEqual(self.reserve.reconcile(observed)["silver"], Q(-1, 100))
        self.assertEqual(self.reserve.paused_assets, {"silver"})
        with self.assertRaisesRegex(ValueError, "settlement paused"):
            self.reserve.redeem("out", "alice", 25)
        with self.assertRaisesRegex(ValueError, "settlement paused"):
            self.reserve.mint("new", "bill", 25, DEMO_BASKET.in_kind(25))
        self.reserve.transfer("pay", "alice", "bill", 25)
        self.assertEqual(self.reserve.supply, 100)
        self.assertEqual(self.reserve.inventory, DEMO_BASKET.in_kind(100))
        self.reserve.reconcile(self.reserve.inventory)
        self.reserve.redeem("out", "bill", 25)
        self.assertEqual(self.reserve.supply, 75)

    def test_unavailable_constituent_blocks_entire_redemption(self):
        self.mint()
        self.reserve.block_settlement(("miners",))
        with self.assertRaisesRegex(ValueError, "miners"):
            self.reserve.redeem("out", "alice", 20)
        self.assertEqual(self.reserve.inventory, DEMO_BASKET.in_kind(100))
        self.reserve.block_settlement(())
        self.reserve.redeem("out", "alice", 20)
        self.assertEqual(self.reserve.supply, 80)

    def test_self_transfer_has_no_effect(self):
        self.mint()
        self.reserve.transfer("self", "alice", "alice", 100)
        self.assertEqual(self.reserve.balance("alice"), 100)

    def test_invalid_numeric_inputs_are_rejected_before_state_changes(self):
        with self.assertRaises(ValueError):
            self.reserve.mint("deposit", "alice", 1.0, DEMO_BASKET.in_kind(1))
        with self.assertRaises(ValueError):
            Basket.at_level(DEMO_PRICES | {"miners": 0})
        self.assertEqual(self.reserve.supply, 0)

    def test_epoch_quantities_cannot_be_mutated(self):
        with self.assertRaises(TypeError):
            DEMO_BASKET.units["gold"] = 0
        with self.assertRaises(AttributeError):
            self.reserve.basket = Basket.at_level(DEMO_PRICES, 2)
