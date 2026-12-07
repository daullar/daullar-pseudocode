"""Run the four listed-fund settlement acceptance cases with synthetic evidence."""

from datetime import date, datetime, timezone
from fractions import Fraction
import json

from .basket import ASSETS, Basket
from .brokerage import BrokerageReserve, SettlementCalendar


CLAIM = Fraction("5022.50")
ENTITLEMENTS = {"gold": Fraction("12.04"), "silver": Fraction("43.50"),
                "miners": Fraction("12.25")}
CLOSING_PRICES = {"gold": 250, "silver": 35, "miners": 40}
INITIAL_POSITIONS = {"gold": 1204, "silver": 4350, "miners": 1225}
PARTIAL_POSITIONS = {"gold": 1192, "silver": 4307, "miners": 1225}
FINAL_POSITIONS = PARTIAL_POSITIONS | {"miners": 1213}
AS_OF = datetime(2027, 1, 4, 22, tzinfo=timezone.utc)
EXPIRES = datetime(2027, 1, 5, 2, tzinfo=timezone.utc)
CALENDAR = SettlementCalendar("Illustrative New York settlement calendar", "Pilot resolution officer")


def partial_redemption():
    basket = Basket({asset: ENTITLEMENTS[asset] / CLAIM for asset in ASSETS})
    ledger = BrokerageReserve(basket, CALENDAR, {"holder": CLAIM, "others": 99 * CLAIM}, 100)
    quote = ledger.make_quote("redemption", CLAIM, CLOSING_PRICES, date(2027, 1, 4), EXPIRES)
    ledger.confirm_quote("redemption", "holder", AS_OF)
    ledger.confirm_share_movement("redemption", "gold-delivery", "gold", 12)
    ledger.confirm_share_movement("redemption", "silver-delivery", "silver", 43)
    return ledger, quote


def cases():
    results = {}
    for case in ("completion", "verified_unwind", "holder_make_good", "unexplained_shortfall"):
        ledger, quote = partial_redemption()
        before = ledger.reconcile(PARTIAL_POSITIONS, 100)
        if case == "completion":
            ledger.confirm_share_movement("redemption", "miners-delivery", "miners", 12)
            ledger.confirm_cash_movement("redemption", "remainder", "buffer", quote.remainder)
            state = ledger.close("redemption")
            observed = FINAL_POSITIONS
            observed_cash = "62.50"
        elif case == "verified_unwind":
            ledger.authorize_unwind("redemption")
            ledger.confirm_share_movement("redemption", "gold-return", "gold", 12, returned=True)
            ledger.confirm_share_movement("redemption", "silver-return", "silver", 43, returned=True)
            state = ledger.close("redemption")
            observed = INITIAL_POSITIONS
            observed_cash = "100.00"
        elif case == "holder_make_good":
            ledger.accept_make_good("redemption", "holder", "consent",
                                    shares={"gold": 0, "silver": 0, "miners": 12}, operator_cash=480)
            ledger.confirm_cash_movement("redemption", "substitution", "operator", 480)
            ledger.confirm_cash_movement("redemption", "remainder", "buffer", quote.remainder)
            state = ledger.close("redemption")
            observed = PARTIAL_POSITIONS
            observed_cash = "62.50"
        else:
            state = "open"
            observed = PARTIAL_POSITIONS | {"miners": PARTIAL_POSITIONS["miners"] - 1}
            observed_cash = "100.00"
        results[case] = {
            "before_resolution": before,
            "settlement_state": state,
            "outstanding_dau": ledger.supply,
            "expected_inventory": ledger.expected_inventory(),
            "observed_inventory": observed,
            "excess": ledger.excess_shares(),
            "buffer_cash": ledger.buffer_cash,
            "after_resolution": ledger.reconcile(observed, observed_cash),
        }
    return results


if __name__ == "__main__":
    print(json.dumps(cases(), default=str, indent=2))
