from datetime import date, datetime, timezone
from fractions import Fraction as Q
import unittest

from daullar.basket import ASSETS
from daullar.brokerage import SettlementCalendar
from daullar.brokerage_demo import (AS_OF, CLAIM, CLOSING_PRICES, EXPIRES, FINAL_POSITIONS,
                                     INITIAL_POSITIONS, PARTIAL_POSITIONS, cases, partial_redemption)


class BrokerageTest(unittest.TestCase):
    def test_four_acceptance_cases_start_with_same_clean_partial_delivery(self):
        outcomes = cases()
        for result in outcomes.values():
            self.assertEqual(result["before_resolution"],
                             {"shares": dict.fromkeys(ASSETS, 0), "buffer_cash": 0, "paused": False})

    def test_completion_records_rounding_and_preserves_expected_inventory(self):
        result = cases()["completion"]
        self.assertEqual(result["settlement_state"], "completed")
        self.assertEqual(result["outstanding_dau"], 99 * CLAIM)
        self.assertEqual(result["excess"]["rounding"], {
            "gold": Q("0.04"), "silver": Q("0.50"), "miners": Q("0.25"),
        })
        self.assertEqual(result["excess"]["substitution"]["miners"], 0)
        self.assertEqual(result["expected_inventory"], FINAL_POSITIONS)
        self.assertEqual(result["after_resolution"]["shares"], dict.fromkeys(ASSETS, 0))
        self.assertEqual(result["buffer_cash"], Q("62.50"))
        self.assertFalse(result["after_resolution"]["paused"])

    def test_verified_unwind_restores_original_inventory_and_no_excess(self):
        result = cases()["verified_unwind"]
        self.assertEqual(result["settlement_state"], "unwound")
        self.assertEqual(result["outstanding_dau"], 100 * CLAIM)
        self.assertEqual(result["expected_inventory"], INITIAL_POSITIONS)
        self.assertEqual(result["excess"]["rounding"], dict.fromkeys(ASSETS, 0))
        self.assertEqual(result["excess"]["substitution"], dict.fromkeys(ASSETS, 0))
        self.assertFalse(result["after_resolution"]["paused"])

    def test_make_good_reclassifies_twelve_shares_only_at_closure(self):
        ledger, quote = partial_redemption()
        ledger.accept_make_good("redemption", "holder", "consent",
                                    shares={"gold": 0, "silver": 0, "miners": 12}, operator_cash=480)
        self.assertEqual(ledger.excess_shares()["substitution"]["miners"], 0)
        self.assertEqual(ledger.supply, 100 * CLAIM)
        with self.assertRaisesRegex(ValueError, "requires every"):
            ledger.close("redemption")
        with self.assertRaisesRegex(ValueError, "original path is closed"):
            ledger.confirm_share_movement("redemption", "late", "miners", 1)
        with self.assertRaisesRegex(ValueError, "Unauthorized"):
            ledger.confirm_cash_movement("redemption", "wrong-source", "buffer", 480)
        ledger.confirm_cash_movement("redemption", "make-good", "operator", 480)
        with self.assertRaisesRegex(ValueError, "requires every"):
            ledger.close("redemption")
        ledger.confirm_cash_movement("redemption", "remainder", "buffer", quote.remainder)
        self.assertEqual(ledger.close("redemption"), "made_good")
        self.assertEqual(ledger.excess_shares()["substitution"]["miners"], 12)
        self.assertEqual(ledger.excess_shares()["rounding"]["miners"], Q(".25"))
        self.assertEqual(ledger.expected_inventory(), PARTIAL_POSITIONS)
        self.assertEqual(ledger.expected_inventory()["miners"] - ledger.basket.in_kind(ledger.supply)["miners"], Q("12.25"))
        self.assertFalse(ledger.reconcile(PARTIAL_POSITIONS, "62.50")["paused"])

    def test_unconfirmed_missing_share_pauses_even_after_consent(self):
        ledger, _ = partial_redemption()
        ledger.accept_make_good("redemption", "holder", "consent",
                                    shares={"gold": 0, "silver": 0, "miners": 12}, operator_cash=480)
        observed = PARTIAL_POSITIONS | {"miners": 1224}
        result = ledger.reconcile(observed, 100)
        self.assertEqual(result["shares"]["miners"], -1)
        self.assertTrue(result["paused"])
        ledger.make_quote("later", CLAIM, CLOSING_PRICES, AS_OF.date(), EXPIRES)
        with self.assertRaisesRegex(ValueError, "paused"):
            ledger.confirm_quote("later", "others", AS_OF)
        self.assertTrue(ledger.reconcile(PARTIAL_POSITIONS, 100)["paused"])

    def test_stale_consent_cannot_substitute_already_delivered_shares(self):
        ledger, _ = partial_redemption()
        ledger.confirm_share_movement("redemption", "additional-mining", "miners", 1)
        with self.assertRaisesRegex(ValueError, "does not match"):
            ledger.accept_make_good("redemption", "holder", "consent",
                                    shares={"gold": 0, "silver": 0, "miners": 12}, operator_cash=480)
        ledger.accept_make_good("redemption", "holder", "revised-consent",
                                shares={"gold": 0, "silver": 0, "miners": 11}, operator_cash=440)

    def test_unwind_requires_verified_cash_return_if_already_paid(self):
        ledger, quote = partial_redemption()
        ledger.confirm_cash_movement("redemption", "pay", "buffer", quote.remainder)
        ledger.authorize_unwind("redemption")
        ledger.confirm_share_movement("redemption", "gold-return", "gold", 12, returned=True)
        ledger.confirm_share_movement("redemption", "silver-return", "silver", 43, returned=True)
        with self.assertRaisesRegex(ValueError, "unreturned"):
            ledger.close("redemption")
        ledger.confirm_cash_movement("redemption", "refund", "buffer", quote.remainder, returned=True)
        self.assertEqual(ledger.close("redemption"), "unwound")
        self.assertEqual(ledger.buffer_cash, 100)

    def test_expiry_halt_and_local_calendar(self):
        ledger, _ = partial_redemption()
        with self.assertRaisesRegex(ValueError, "Defer"):
            ledger.make_quote("halted", CLAIM, CLOSING_PRICES, AS_OF.date(), EXPIRES,
                              unavailable=("miners",))
        ledger.make_quote("late", CLAIM, CLOSING_PRICES, AS_OF.date(), EXPIRES)
        later = datetime(2027, 1, 5, 3, tzinfo=timezone.utc)
        with self.assertRaisesRegex(ValueError, "window"):
            ledger.confirm_quote("late", "others", later)
        calendar = SettlementCalendar("Exercise calendar", "officer", frozenset({date(2027, 1, 6)}))
        self.assertEqual(calendar.after(date(2027, 1, 4), 5), date(2027, 1, 12))
        self.assertEqual(calendar.local_date(EXPIRES), date(2027, 1, 4))

    def test_deadlines_send_once_and_consent_without_payment_does_not_close(self):
        ledger, _ = partial_redemption()
        self.assertEqual(ledger.deadline_actions(date(2027, 1, 8)), [])
        first, = ledger.deadline_actions(date(2027, 1, 11))
        self.assertEqual(first["action"], "holder_notice")
        self.assertEqual(first["undelivered_quoted_shares"], {"gold": 0, "silver": 0, "miners": 12})
        self.assertEqual(first["original_cash_still_due"], Q("37.50"))
        self.assertEqual(ledger.deadline_actions(date(2027, 1, 11)), [])
        ledger.accept_make_good("redemption", "holder", "consent",
                                    shares={"gold": 0, "silver": 0, "miners": 12}, operator_cash=480)
        later, = ledger.deadline_actions(date(2027, 1, 18))
        self.assertEqual(later["action"], "authority_referral")
        self.assertEqual(later["accepted_substitution_cash_still_due"], 480)
        self.assertEqual(ledger.supply, CLAIM * 100)
        self.assertEqual(ledger.deadline_actions(date(2027, 1, 18)), [])

    def test_duplicate_evidence_does_not_count_twice(self):
        ledger, _ = partial_redemption()
        ledger.confirm_share_movement("redemption", "gold-delivery", "gold", 12)
        self.assertEqual(ledger.expected_inventory(), PARTIAL_POSITIONS)
        with self.assertRaisesRegex(ValueError, "already bound"):
            ledger.confirm_share_movement("redemption", "gold-delivery", "gold", 1)

    def test_concurrent_orders_reserve_original_cash_and_count_prior_excess(self):
        ledger, quote = partial_redemption()
        ledger.make_quote("second", CLAIM, CLOSING_PRICES, AS_OF.date(), EXPIRES)
        ledger.confirm_quote("second", "others", AS_OF)
        ledger.make_quote("third", CLAIM, CLOSING_PRICES, AS_OF.date(), EXPIRES)
        with self.assertRaisesRegex(ValueError, "Cash buffer"):
            ledger.confirm_quote("third", "others", AS_OF)
        ledger.confirm_share_movement("redemption", "miners-delivery", "miners", 12)
        ledger.confirm_cash_movement("redemption", "cash", "buffer", quote.remainder)
        self.assertEqual(ledger.close("redemption"), "completed")
        self.assertFalse(ledger.reconcile(FINAL_POSITIONS, "62.50")["paused"])
        ledger.confirm_share_movement("second", "second-gold", "gold", 12)
        self.assertEqual(ledger.expected_inventory(), FINAL_POSITIONS | {"gold": 1180})
