"""Synthetic listed-fund redemption ledger with independently reported custody positions."""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping
from zoneinfo import ZoneInfo

from .basket import ASSETS, Basket, mark, number, vector


def _cents(amount):
    amount = number(amount)
    if amount < 0 or (amount * 100).denominator != 1:
        raise ValueError("Cash amounts must be nonnegative whole cents")
    return amount


def _aware(stamp):
    if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
        raise ValueError("Use a timezone-aware timestamp")


@dataclass(frozen=True)
class SettlementCalendar:
    name: str
    authority: str
    holidays: frozenset[date] = frozenset()
    timezone: str = "America/New_York"

    def local_date(self, stamp):
        _aware(stamp)
        return stamp.astimezone(ZoneInfo(self.timezone)).date()

    def eligible(self, day):
        return day.weekday() < 5 and day not in self.holidays

    def after(self, day, business_days):
        for _ in range(business_days):
            day += timedelta(days=1)
            while not self.eligible(day):
                day += timedelta(days=1)
        return day


@dataclass(frozen=True)
class Quote:
    dau: Fraction
    shares: Mapping[str, int]
    prices: Mapping[str, Fraction]
    remainder: Fraction
    priced_on: date
    valid_until: datetime


@dataclass
class Redemption:
    holder: str
    quote: Quote
    completion_day: date
    resolution_day: date
    delivered: dict[str, int] = field(default_factory=lambda: dict.fromkeys(ASSETS, 0))
    original_cash_paid: bool = False
    operator_cash_paid: Fraction = Fraction()
    substituted: dict[str, int] = field(default_factory=dict)
    state: str = "open"
    path: str = "original"
    notified: bool = False
    referred: bool = False


class BrokerageReserve:
    """One synchronous research ledger. A trusted adapter supplies confirmations."""

    def __init__(self, basket: Basket, calendar: SettlementCalendar, balances, buffer_cash):
        self._basket = basket
        self.calendar = calendar
        self._balances = {account: number(amount) for account, amount in balances.items()}
        if any(amount < 0 for amount in self._balances.values()):
            raise ValueError("Starting balances cannot be negative")
        self._buffer = _cents(buffer_cash)
        self._rounding = vector({}, partial=True)
        self._substitution = vector({}, partial=True)
        self._orders: dict[str, Redemption] = {}
        self._quotes: dict[str, Quote] = {}
        self._evidence = {}
        self._paused = False

    @property
    def basket(self):
        return self._basket

    @property
    def supply(self):
        return sum(self._balances.values(), Fraction())

    @property
    def buffer_cash(self):
        return self._buffer

    @property
    def paused(self):
        return self._paused

    def make_quote(self, quote_id, dau, prices, priced_on, valid_until, *, unavailable=()):
        """Use prices already validated as official closes from the same date."""
        if (not self.calendar.eligible(priced_on) or self.calendar.local_date(valid_until) < priced_on
                or unavailable):
            raise ValueError("Defer until every sleeve has a valid close on the same eligible day")
        dau = number(dau)
        if dau <= 0:
            raise ValueError("DAU must be positive")
        prices = vector(prices, positive=True)
        basket = self.basket.in_kind(dau)
        shares = {asset: int(qty) for asset, qty in basket.items()}
        remainders = {asset: basket[asset] - shares[asset] for asset in ASSETS}
        cash = _cents(mark(remainders, prices))
        quote = Quote(dau, MappingProxyType(shares), MappingProxyType(prices), cash,
                      priced_on, valid_until)
        if quote_id in self._quotes and self._quotes[quote_id] != quote:
            raise ValueError("Quote ID reused with different terms")
        self._quotes[quote_id] = quote
        return quote

    def confirm_quote(self, quote_id, holder, confirmed_at):
        """Lock the DAU and reserve the original cash remainder."""
        day = self.calendar.local_date(confirmed_at)
        quote = self._quotes[quote_id]
        if quote_id in self._orders:
            if holder != self._orders[quote_id].holder:
                raise ValueError("Quote already accepted by another holder")
            return
        if self._paused:
            raise ValueError("New issuance and redemption are paused")
        if not self.calendar.eligible(day):
            raise ValueError("Confirmation requires a settlement business day")
        if day < quote.priced_on or confirmed_at > quote.valid_until:
            raise ValueError("Quote is outside its confirmation window")
        locked = sum(o.quote.dau for o in self._open_orders() if o.holder == holder)
        if self._balances.get(holder, Fraction()) - locked < quote.dau:
            raise ValueError("Insufficient available DAU")
        earmarked = sum(o.quote.remainder for o in self._open_orders() if not o.original_cash_paid)
        if self._buffer - earmarked < quote.remainder:
            raise ValueError("Cash buffer cannot cover this quote")
        completion = self.calendar.after(day, 5)
        self._orders[quote_id] = Redemption(holder, quote, completion, self.calendar.after(completion, 5))

    def confirm_share_movement(self, order_id, evidence_id, asset, shares, *, returned=False):
        """Record a finalized delivery or the confirmed return of delivered shares."""
        if asset not in ASSETS or type(shares) is not int or shares <= 0:
            raise ValueError("Movements require one known asset and a positive whole share count")
        evidence = order_id, "return" if returned else "delivery", asset, shares
        if self._already_recorded(evidence_id, evidence):
            return
        order = self._open(order_id)
        if returned:
            if order.path != "unwind" or shares > order.delivered[asset]:
                raise ValueError("Return exceeds verified deliveries or unwind is unauthorized")
            order.delivered[asset] -= shares
        else:
            if order.path != "original" or order.delivered[asset] + shares > order.quote.shares[asset]:
                raise ValueError("Delivery exceeds quoted shares or the original path is closed")
            order.delivered[asset] += shares
        self._evidence[evidence_id] = evidence

    def confirm_cash_movement(self, order_id, evidence_id, source, amount, *, returned=False):
        """Keep the original remainder and operator-funded substitution distinct."""
        amount = _cents(amount)
        evidence = order_id, "cash_return" if returned else "cash_payment", source, amount
        if self._already_recorded(evidence_id, evidence):
            return
        order = self._open(order_id)
        if amount == 0:
            raise ValueError("Cash evidence requires a positive movement")
        if source == "buffer" and amount == order.quote.remainder:
            if returned and order.path == "unwind" and order.original_cash_paid:
                order.original_cash_paid = False
                self._buffer += amount
            elif not returned and order.path != "unwind" and not order.original_cash_paid:
                order.original_cash_paid = True
                self._buffer -= amount
            else:
                raise ValueError("Cash remainder already paid or return unauthorized")
        elif source == "operator" and not returned and order.path == "make_good":
            if order.operator_cash_paid or amount != mark(order.substituted, order.quote.prices):
                raise ValueError("Payment must equal the accepted quote value of substituted shares")
            order.operator_cash_paid = amount
        else:
            raise ValueError("Unauthorized cash amount or funding source")
        self._evidence[evidence_id] = evidence

    def authorize_unwind(self, order_id):
        """The simulator assumes the designated authority has cleared pending instructions."""
        order = self._open(order_id)
        if order.path not in ("original", "unwind"):
            raise ValueError("The alternative path is already authorized")
        order.path = "unwind"

    def accept_make_good(self, order_id, holder, consent_id, *, shares, operator_cash):
        """Bind consent to the outstanding whole shares at the original quote prices."""
        if set(shares) != set(ASSETS) or any(type(qty) is not int for qty in shares.values()):
            raise ValueError("Consent must name a whole share count for each asset")
        operator_cash = _cents(operator_cash)
        evidence = order_id, "consent", holder, tuple(shares[asset] for asset in ASSETS), operator_cash
        if self._already_recorded(consent_id, evidence):
            return
        order = self._open(order_id)
        if holder != order.holder or order.path != "original":
            raise ValueError("Make-good requires the locked holder's explicit consent")
        substituted = {asset: order.quote.shares[asset] - order.delivered[asset] for asset in ASSETS}
        if not any(substituted.values()):
            raise ValueError("There are no undelivered whole shares to substitute")
        if shares != substituted or operator_cash != mark(substituted, order.quote.prices):
            raise ValueError("Consent does not match the remaining shares and original quote")
        order.substituted = substituted
        order.path = "make_good"
        self._evidence[consent_id] = evidence

    def close(self, order_id):
        """Unlock after verified unwind, or retire and book excess in the same transition."""
        order = self._orders[order_id]
        if order.state != "open":
            return order.state
        if order.path == "unwind":
            if any(order.delivered.values()) or order.original_cash_paid:
                raise ValueError("Unwind still has unreturned shares or cash")
            order.state = "unwound"
            return order.state

        paid_remainder = not order.quote.remainder or order.original_cash_paid
        if order.path == "make_good":
            ready = order.operator_cash_paid == mark(order.substituted, order.quote.prices)
        else:
            ready = order.delivered == order.quote.shares
        if not ready or not paid_remainder:
            raise ValueError("Retirement requires every original or agreed replacement leg")

        before = self.expected_inventory()
        for asset, qty in self.basket.in_kind(order.quote.dau).items():
            self._rounding[asset] += qty - order.quote.shares[asset]
            self._substitution[asset] += order.substituted.get(asset, 0)
        self._balances[order.holder] -= order.quote.dau
        order.state = "made_good" if order.path == "make_good" else "completed"
        if self.expected_inventory() != before:
            raise RuntimeError("Closure must preserve expected custody inventory")
        return order.state

    def expected_inventory(self):
        """Outstanding entitlements plus booked excess minus verified net open deliveries."""
        due = self.basket.in_kind(self.supply)
        open_orders = list(self._open_orders())
        return {
            asset: due[asset] + self._rounding[asset] + self._substitution[asset]
            - sum(order.delivered[asset] for order in open_orders)
            for asset in ASSETS
        }

    def reconcile(self, custody_positions, buffer_cash):
        """Latch a pause on any independently observed security or cash shortage."""
        observed = vector(custody_positions)
        expected = self.expected_inventory()
        difference = {asset: observed[asset] - expected[asset] for asset in ASSETS}
        cash_difference = _cents(buffer_cash) - self._buffer
        self._paused = self._paused or cash_difference < 0 or any(delta < 0 for delta in difference.values())
        return {"shares": difference, "buffer_cash": cash_difference, "paused": self._paused}

    def deadline_actions(self, settlement_close):
        """Build one notice or referral at each applicable close. Never settle by timeout."""
        if not self.calendar.eligible(settlement_close):
            raise ValueError("Run the deadline review after an eligible settlement-day close")
        actions = []
        for order_id, order in self._orders.items():
            if order.state != "open":
                continue
            if settlement_close >= order.completion_day and not order.notified:
                actions.append(self._deadline_record(order_id, order, "holder_notice"))
                order.notified = True
            if settlement_close >= order.resolution_day and not order.referred:
                actions.append(self._deadline_record(order_id, order, "authority_referral"))
                order.referred = True
        return actions

    def excess_shares(self):
        return {"rounding": self._rounding.copy(), "substitution": self._substitution.copy()}

    def _deadline_record(self, order_id, order, action):
        return {
            "action": action,
            "order_id": order_id,
            "holder": order.holder,
            "authority": self.calendar.authority,
            "resolution_day": order.resolution_day.isoformat(),
            "path": order.path,
            "net_delivered_shares": order.delivered.copy(),
            "undelivered_quoted_shares": {
                asset: order.quote.shares[asset] - order.delivered[asset] for asset in ASSETS
            },
            "shares_to_return_on_unwind": order.delivered.copy() if order.path == "unwind" else {},
            "original_cash_still_due": (
                order.quote.remainder if order.path != "unwind" and not order.original_cash_paid else Fraction()
            ),
            "buffer_cash_to_return_on_unwind": (
                order.quote.remainder if order.path == "unwind" and order.original_cash_paid else Fraction()
            ),
            "accepted_substitution_cash_still_due": (
                mark(order.substituted, order.quote.prices) - order.operator_cash_paid
                if order.path == "make_good" else Fraction()
            ),
        }

    def _open_orders(self):
        return (order for order in self._orders.values() if order.state == "open")

    def _open(self, order_id):
        order = self._orders[order_id]
        if order.state != "open":
            raise ValueError("Redemption already closed")
        return order

    def _already_recorded(self, evidence_id, terms):
        if not isinstance(evidence_id, str) or not evidence_id.strip():
            raise ValueError("Confirmation evidence needs a nonempty unique ID")
        if evidence_id in self._evidence:
            if self._evidence[evidence_id] != terms:
                raise ValueError("Evidence already bound to different terms")
            return True
        return False
