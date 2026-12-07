"""Exact-arithmetic basket denomination and continuity calculations."""

from dataclasses import dataclass
from fractions import Fraction
from types import MappingProxyType
from typing import Mapping


ASSETS = ("gold", "silver", "miners")
WEIGHTS = MappingProxyType({
    "gold": Fraction(3, 5), "silver": Fraction(3, 10), "miners": Fraction(1, 10),
})
DEMO_PRICES = MappingProxyType({
    "gold": Fraction(2200), "silver": Fraction(25), "miners": Fraction(150),
})


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, str, Fraction)):
        raise ValueError("Use an integer, exact decimal string, or Fraction")
    return Fraction(value)


def vector(values, *, positive=False, partial=False):
    keys = set(values)
    if keys - set(ASSETS) or (not partial and keys != set(ASSETS)):
        raise ValueError("Expected gold, silver and miners")
    result = {asset: number(values.get(asset, 0)) for asset in ASSETS}
    if any(qty < 0 or (positive and qty == 0) for qty in result.values()):
        raise ValueError("Invalid constituent quantity or price")
    return result


def mark(quantities, prices):
    return sum((quantities[asset] * prices[asset] for asset in ASSETS), Fraction())


@dataclass(frozen=True)
class Basket:
    """Constituent token quantities per DAU within one immutable epoch."""

    units: Mapping[str, Fraction]

    def __post_init__(self):
        object.__setattr__(self, "units", MappingProxyType(vector(self.units, positive=True)))

    @classmethod
    def at_level(cls, prices, level=1, weights=WEIGHTS):
        prices = vector(prices, positive=True)
        weights = vector(weights, positive=True)
        level = number(level)
        if sum(weights.values()) != 1 or level <= 0:
            raise ValueError("Weights must sum to one and level must be positive")
        return cls({asset: level * weights[asset] / prices[asset] for asset in ASSETS})

    def reference(self, prices):
        return mark(self.units, vector(prices, positive=True))

    def in_kind(self, dau):
        dau = number(dau)
        if dau < 0:
            raise ValueError("DAU must be nonnegative")
        return {asset: self.units[asset] * dau for asset in ASSETS}

    def rebalance(self, prices, weights=WEIGHTS):
        """Calculate a candidate epoch at the same reference mark."""
        return self.at_level(prices, self.reference(prices), weights)


DEMO_BASKET = Basket.at_level(DEMO_PRICES)
