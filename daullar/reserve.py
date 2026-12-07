"""In-memory reference ledger for fully reserved, in-kind DAU settlement."""

from fractions import Fraction

from .basket import ASSETS, vector, number


class Reserve:
    """A single-writer model. The caller authenticates accounts and custody events."""

    def __init__(self, basket):
        self._basket = basket
        self._balances = {}
        self._inventory = basket.in_kind(0)
        self._supply = Fraction()
        self._settled = {}
        self._blocked = frozenset()
        self._short = frozenset()

    @property
    def basket(self):
        return self._basket

    @property
    def supply(self):
        return self._supply

    @property
    def inventory(self):
        return self._inventory.copy()

    @property
    def paused_assets(self):
        return self._blocked | self._short

    def balance(self, account):
        return self._balances.get(account, Fraction())

    def block_settlement(self, assets):
        """Apply the custody adapter's current list of unavailable assets."""
        assets = frozenset(assets)
        if assets - set(ASSETS):
            raise ValueError("Unknown custody asset")
        self._blocked = assets

    def reconcile(self, observed):
        """Report independently observed inventory shortfalls without crediting excess."""
        observed = vector(observed)
        differences = {asset: observed[asset] - self._inventory[asset] for asset in ASSETS}
        self._short = frozenset(asset for asset, difference in differences.items() if difference < 0)
        return differences

    def mint(self, event_id, beneficiary, dau, settled_assets):
        """Apply a uniquely identified, confirmed deposit of the exact basket."""
        dau = self._amount(dau)
        self._name(beneficiary)
        settled_assets = vector(settled_assets)
        if settled_assets != self.basket.in_kind(dau):
            raise ValueError("Deposit does not match the requested DAU amount")
        command = ("mint", beneficiary, dau, tuple(settled_assets.items()))
        if self._seen(event_id, command):
            return
        self._require_settlement()
        self._balances[beneficiary] = self.balance(beneficiary) + dau
        self._supply += dau
        for asset, qty in settled_assets.items():
            self._inventory[asset] += qty
        self._finish(event_id, command)

    def transfer(self, event_id, sender, beneficiary, dau):
        """Move an authenticated sender's DAU between model accounts."""
        dau = self._amount(dau)
        self._name(sender)
        self._name(beneficiary)
        command = ("transfer", sender, beneficiary, dau)
        if self._seen(event_id, command):
            return
        self._require_balance(sender, dau)
        self._balances[sender] -= dau
        self._balances[beneficiary] = self.balance(beneficiary) + dau
        self._finish(event_id, command)

    def redeem(self, event_id, holder, dau):
        """Model an atomic burn and delivery of the exact basket."""
        dau = self._amount(dau)
        self._name(holder)
        command = ("redeem", holder, dau)
        delivered = self.basket.in_kind(dau)
        if self._seen(event_id, command):
            return delivered
        self._require_settlement()
        self._require_balance(holder, dau)
        self._balances[holder] -= dau
        self._supply -= dau
        for asset, qty in delivered.items():
            self._inventory[asset] -= qty
        self._finish(event_id, command)
        return delivered

    def _seen(self, event_id, command):
        self._name(event_id)
        if event_id in self._settled:
            if self._settled[event_id] != command:
                raise ValueError("Event ID reused with different terms")
            return True
        return False

    def _finish(self, event_id, command):
        if any(amount < 0 for amount in self._balances.values()):
            raise RuntimeError("Negative DAU balance")
        if sum(self._balances.values()) != self._supply:
            raise RuntimeError("Balances do not match supply")
        if self._inventory != self.basket.in_kind(self._supply):
            raise RuntimeError("Inventory does not match the redeemable supply")
        self._settled[event_id] = command

    def _require_settlement(self):
        if self.paused_assets:
            raise ValueError("In-kind settlement paused for: " + ", ".join(sorted(self.paused_assets)))

    def _require_balance(self, account, amount):
        if self.balance(account) < amount:
            raise ValueError("Insufficient DAU")

    @staticmethod
    def _amount(amount):
        amount = number(amount)
        if amount <= 0:
            raise ValueError("DAU must be positive")
        return amount

    @staticmethod
    def _name(name):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Identifier must be nonempty")
