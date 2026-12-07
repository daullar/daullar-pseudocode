"""Synthetic single-rail settlement and fixed-point feasibility checks."""

from dataclasses import dataclass, replace
from fractions import Fraction
from math import lcm
from types import MappingProxyType
from typing import Mapping

from .basket import ASSETS, Basket, vector
from .reserve import Reserve


@dataclass(frozen=True)
class AtomicBasket:
    basket: Basket
    dau_decimals: int
    asset_decimals: Mapping[str, int]

    def __post_init__(self):
        decimals = dict(self.asset_decimals)
        if set(decimals) != set(ASSETS):
            raise ValueError("Decimals must cover all three assets")
        for places in (self.dau_decimals, *decimals.values()):
            if type(places) is not int or not 0 <= places <= 36:
                raise ValueError("Decimal places must be integers from 0 to 36")
        object.__setattr__(self, "asset_decimals", MappingProxyType(decimals))

    def _asset_atoms_per_dau_atom(self, asset):
        return self.basket.units[asset] * Fraction(
            10 ** self.asset_decimals[asset], 10 ** self.dau_decimals,
        )

    @property
    def lot_atoms(self):
        return lcm(*(self._asset_atoms_per_dau_atom(asset).denominator for asset in ASSETS))

    def delivery(self, dau_atoms):
        if type(dau_atoms) is not int or dau_atoms <= 0 or dau_atoms % self.lot_atoms:
            raise ValueError(f"DAU amount must be a positive multiple of {self.lot_atoms} atoms")
        return {asset: int(dau_atoms * self._asset_atoms_per_dau_atom(asset)) for asset in ASSETS}

    def dau_quantity(self, atoms):
        return Fraction(atoms, 10 ** self.dau_decimals)


@dataclass(frozen=True)
class Order:
    direction: str
    account: str
    dau_atoms: int
    state: str = "pending"


@dataclass(frozen=True)
class FinalReceipt:
    """Evidence supplied by the trusted simulator fixture for one finalized outcome."""

    tx_id: str
    order_id: str
    direction: str
    account: str
    finalized: bool
    outcome: str
    delivered_atoms: Mapping[str, int]


@dataclass(frozen=True)
class AcceptedReceipt:
    order_id: str
    direction: str
    account: str
    outcome: str
    atoms: tuple[int, ...]


class SettlementLab:
    """Single-writer model. An adapter authenticates account and receipt evidence."""

    def __init__(self, denomination: AtomicBasket, eligible):
        self.denomination = denomination
        self._reserve = Reserve(denomination.basket)
        self._eligible = frozenset(eligible)
        self._orders: dict[str, Order] = {}
        self._receipts: dict[str, AcceptedReceipt] = {}
        self._transfers: dict[str, tuple[str, str, int]] = {}
        self._unavailable = frozenset()
        self._incident = None

    def set_unavailable(self, assets):
        assets = frozenset(assets)
        self._reserve.block_settlement(assets)
        self._unavailable = assets

    def open_order(self, order_id, direction, account, dau_atoms):
        self._identifier(order_id)
        self._require_eligible(account)
        if direction not in ("create", "redeem"):
            raise ValueError("Unsupported direction")
        self.denomination.delivery(dau_atoms)
        candidate = Order(direction, account, dau_atoms)
        if order_id in self._orders:
            current = self._orders[order_id]
            if replace(current, state="pending") != candidate:
                raise ValueError("Order ID reused with different terms")
            return current
        if direction == "redeem" and dau_atoms > self.spendable_atoms(account):
            raise ValueError("Insufficient spendable DAU")
        self._orders[order_id] = candidate
        return candidate

    def submit(self, order_id):
        order = self._orders[order_id]
        if order.state == "submitted":
            return order
        if order.state != "pending":
            raise ValueError("Order cannot be submitted")
        if self._incident or self._unavailable:
            raise ValueError("A basket leg is unavailable or settlement is suspended")
        return self._set_state(order_id, "submitted")

    def cancel(self, order_id, account):
        order = self._orders[order_id]
        if order.account != account:
            raise ValueError("Only the order holder can cancel")
        if order.state == "cancelled":
            return order
        if order.state != "pending":
            raise ValueError("Cancellation requires an order that has never been submitted")
        return self._set_state(order_id, "cancelled")

    def transfer(self, transfer_id, sender, recipient, atoms):
        self._identifier(transfer_id)
        self._require_eligible(sender)
        self._require_eligible(recipient)
        self.denomination.delivery(atoms)
        terms = sender, recipient, atoms
        if transfer_id in self._transfers:
            if self._transfers[transfer_id] != terms:
                raise ValueError("Transfer ID reused with different terms")
            return
        if self._incident:
            raise ValueError("Transfers suspended pending inventory reconciliation")
        if atoms > self.spendable_atoms(sender):
            raise ValueError("Insufficient spendable DAU")
        self._reserve.transfer("transfer:" + transfer_id, sender, recipient,
                               self.denomination.dau_quantity(atoms))
        self._transfers[transfer_id] = terms

    def apply_receipt(self, receipt: FinalReceipt):
        self._identifier(receipt.tx_id)
        if receipt.finalized is not True:
            raise ValueError("Receipt lacks finality")
        if receipt.outcome not in ("delivered", "reverted"):
            raise ValueError("Unknown receipt outcome")
        atoms = self._receipt_atoms(receipt.delivered_atoms)
        evidence = AcceptedReceipt(receipt.order_id, receipt.direction, receipt.account,
                                   receipt.outcome, tuple(atoms.values()))
        if receipt.tx_id in self._receipts:
            if self._receipts[receipt.tx_id] != evidence:
                raise ValueError("Receipt already bound to another instruction or terms")
            return self._orders[receipt.order_id]
        order = self._orders[receipt.order_id]
        if (receipt.direction, receipt.account) != (order.direction, order.account):
            raise ValueError("Receipt does not identify the expected direction and account")
        if order.state != "submitted" or self._incident:
            raise ValueError("Order cannot accept settlement evidence")
        if receipt.outcome == "reverted" and not any(atoms.values()):
            state = "reverted"
        elif (receipt.outcome == "delivered"
              and atoms == self.denomination.delivery(order.dau_atoms) and not self._unavailable):
            quantity = self.denomination.dau_quantity(order.dau_atoms)
            event = "settlement:" + receipt.tx_id
            if order.direction == "create":
                self._reserve.mint(event, order.account, quantity, self.denomination.basket.in_kind(quantity))
            else:
                self._reserve.redeem(event, order.account, quantity)
            state = "settled"
        else:
            self._incident = {
                "order_id": receipt.order_id,
                "reported_delivered_atoms": atoms,
                "resolution": "Independent inventory reconciliation required",
            }
            state = "quarantined"
        self._receipts[receipt.tx_id] = evidence
        return self._set_state(receipt.order_id, state)

    def reconcile(self, observed_atoms: Mapping[str, int]):
        """Compare an independent complete inventory observation to accounted inventory."""
        observed_atoms = self._receipt_atoms(observed_atoms)
        observed = {
            asset: Fraction(atoms, 10 ** self.denomination.asset_decimals[asset])
            for asset, atoms in observed_atoms.items()
        }
        differences = self._reserve.reconcile(observed)
        if not self._incident and any(delta < 0 for delta in differences.values()):
            self._incident = {
                "order_id": None,
                "reported_delivered_atoms": {},
                "resolution": "Independent inventory reconciliation required",
            }
        return differences

    def spendable_atoms(self, account):
        locked = sum(order.dau_atoms for order in self._orders.values()
                     if order.account == account and order.direction == "redeem"
                     and order.state in ("pending", "submitted", "quarantined"))
        held = self._reserve.balance(account) * 10 ** self.denomination.dau_decimals
        return int(held) - locked

    def snapshot(self):
        return {
            "supply_dau": self._reserve.supply,
            "accounted_inventory": self._reserve.inventory,
            "unavailable": sorted(self._unavailable),
            "orders": {order_id: order.state for order_id, order in self._orders.items()},
            "incident": None if self._incident is None else {
                **self._incident,
                "reported_delivered_atoms": self._incident["reported_delivered_atoms"].copy(),
            },
        }

    def _set_state(self, order_id, state):
        order = replace(self._orders[order_id], state=state)
        self._orders[order_id] = order
        return order

    def _require_eligible(self, account):
        self._identifier(account)
        if account not in self._eligible:
            raise ValueError("Account is outside the simulated eligible cohort")

    @staticmethod
    def _receipt_atoms(atoms):
        if any(type(value) is not int for value in atoms.values()):
            raise ValueError("Receipt amounts must be integer atoms")
        return {asset: int(qty) for asset, qty in vector(atoms).items()}

    @staticmethod
    def _identifier(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Identifier must be nonempty")
