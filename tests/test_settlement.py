from dataclasses import replace
from fractions import Fraction
import unittest

from daullar.basket import ASSETS, DEMO_BASKET
from daullar.feasibility import settlement_demo
from daullar.settlement import AtomicBasket, FinalReceipt, SettlementLab


class DenominationTest(unittest.TestCase):
    def test_exact_lot_and_quantities(self):
        basket = AtomicBasket(DEMO_BASKET, 18, dict.fromkeys(ASSETS, 18))
        self.assertEqual(basket.lot_atoms, 33000)
        self.assertEqual(basket.delivery(33000), {"gold": 9, "silver": 396, "miners": 22})
        for amount in (0, 32999, 33001, 33000.0, True):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                basket.delivery(amount)

    def test_mixed_precisions_remain_exact(self):
        basket = AtomicBasket(DEMO_BASKET, 18, {"gold": 18, "silver": 8, "miners": 6})
        quantity = basket.dau_quantity(basket.lot_atoms)
        for asset, amount in basket.delivery(basket.lot_atoms).items():
            self.assertEqual(Fraction(amount, 10 ** basket.asset_decimals[asset]),
                             DEMO_BASKET.units[asset] * quantity)


class SettlementTest(unittest.TestCase):
    def setUp(self):
        self.denomination = AtomicBasket(DEMO_BASKET, 18, dict.fromkeys(ASSETS, 18))
        self.lot = self.denomination.lot_atoms
        self.lab = SettlementLab(self.denomination, ("alice", "bob"))

    def receipt(self, order, tx, direction, account, lots):
        return FinalReceipt(tx, order, direction, account, True, "delivered",
                            self.denomination.delivery(lots * self.lot))

    def fund(self):
        self.lab.open_order("create", "create", "alice", 3 * self.lot)
        self.lab.submit("create")
        self.lab.apply_receipt(self.receipt("create", "tx-create", "create", "alice", 3))

    def test_creation_requires_finality_and_entire_basket(self):
        self.lab.open_order("new", "create", "alice", self.lot)
        self.lab.submit("new")
        receipt = self.receipt("new", "tx", "create", "alice", 1)
        with self.assertRaisesRegex(ValueError, "finality"):
            self.lab.apply_receipt(replace(receipt, finalized=False))
        self.assertEqual(self.lab.snapshot()["supply_dau"], 0)
        self.lab.apply_receipt(receipt)
        self.lab.apply_receipt(receipt)
        self.assertEqual(self.lab.snapshot()["supply_dau"], self.denomination.dau_quantity(self.lot))

    def test_receipt_is_bound_to_direction_account_and_instruction(self):
        self.fund()
        self.lab.open_order("new", "create", "bob", self.lot)
        self.lab.submit("new")
        with self.assertRaisesRegex(ValueError, "already bound"):
            self.lab.apply_receipt(self.receipt("new", "tx-create", "create", "bob", 1))
        for changes in ({"account": "alice"}, {"direction": "redeem"}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "direction and account"):
                self.lab.apply_receipt(replace(self.receipt("new", "tx-new", "create", "bob", 1), **changes))

    def test_transfer_retries_and_excludes_unapproved_recipient(self):
        self.fund()
        with self.assertRaisesRegex(ValueError, "eligible"):
            self.lab.transfer("pay", "alice", "unknown", self.lot)
        self.lab.transfer("pay", "alice", "bob", 2 * self.lot)
        self.lab.transfer("pay", "alice", "bob", 2 * self.lot)
        self.assertEqual(self.lab.spendable_atoms("bob"), 2 * self.lot)

    def test_outage_keeps_claim_pending_locked_and_cancellable(self):
        self.fund()
        self.lab.open_order("redeem", "redeem", "alice", 2 * self.lot)
        before = self.lab.snapshot()
        self.lab.set_unavailable(("miners",))
        with self.assertRaisesRegex(ValueError, "unavailable"):
            self.lab.submit("redeem")
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            self.lab.transfer("pay", "alice", "bob", 2 * self.lot)
        after = self.lab.snapshot()
        self.assertEqual(after["orders"]["redeem"], "pending")
        self.assertEqual(after["supply_dau"], before["supply_dau"])
        self.assertEqual(after["accounted_inventory"], before["accounted_inventory"])
        self.lab.cancel("redeem", "alice")
        self.assertEqual(self.lab.spendable_atoms("alice"), 3 * self.lot)

    def test_submitted_order_requires_proven_zero_delivery_to_unlock(self):
        self.fund()
        self.lab.open_order("redeem", "redeem", "alice", 2 * self.lot)
        self.lab.submit("redeem")
        with self.assertRaisesRegex(ValueError, "never been submitted"):
            self.lab.cancel("redeem", "alice")
        receipt = FinalReceipt("tx-r", "redeem", "redeem", "alice", True, "reverted",
                               dict.fromkeys(ASSETS, 0))
        order = self.lab.apply_receipt(receipt)
        self.assertEqual(order.state, "reverted")
        self.assertEqual(self.lab.spendable_atoms("alice"), 3 * self.lot)

    def test_partial_delivery_quarantines_and_records_inventory_discrepancy(self):
        self.fund()
        self.lab.open_order("redeem", "redeem", "alice", self.lot)
        before = self.lab.snapshot()
        self.lab.submit("redeem")
        receipt = self.receipt("redeem", "tx-redeem", "redeem", "alice", 1)
        partial = dict(receipt.delivered_atoms) | {"miners": 0}
        order = self.lab.apply_receipt(replace(receipt, delivered_atoms=partial))
        self.assertEqual(order.state, "quarantined")
        self.assertEqual(self.lab.snapshot()["supply_dau"], before["supply_dau"])
        self.assertEqual(self.lab.snapshot()["accounted_inventory"], before["accounted_inventory"])
        with self.assertRaisesRegex(ValueError, "suspended"):
            self.lab.transfer("pay", "alice", "bob", self.lot)
        amounts = self.denomination.delivery(3 * self.lot)
        observed = {asset: qty - partial[asset] for asset, qty in amounts.items()}
        self.assertEqual(self.lab.reconcile(observed)["gold"], Fraction(-9, 10**18))
        self.assertEqual(self.lab.reconcile(observed)["miners"], 0)
        with self.assertRaisesRegex(ValueError, "already bound"):
            self.lab.apply_receipt(receipt)

    def test_reconciliation_sticks_until_review_and_never_credits_surplus(self):
        self.fund()
        amounts = self.denomination.delivery(3 * self.lot)
        self.assertEqual(self.lab.reconcile(amounts | {"gold": amounts["gold"] + 1})["gold"],
                         Fraction(1, 10**18))
        self.assertIsNone(self.lab.snapshot()["incident"])
        self.lab.reconcile(amounts | {"silver": 0})
        self.lab.reconcile(amounts)
        self.assertIsNotNone(self.lab.snapshot()["incident"])
        self.assertEqual(self.lab.snapshot()["supply_dau"], self.denomination.dau_quantity(3 * self.lot))

    def test_demo_redemption_reconciles_before_the_incident(self):
        frames = settlement_demo()["scenarios"]
        self.assertTrue(all(qty == 0 for qty in frames["confirmed_redemption"]["inventory_differences"].values()))
        self.assertLess(frames["partial_receipt_incident"]["inventory_differences"]["silver"], 0)
