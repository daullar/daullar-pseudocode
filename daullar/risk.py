"""Isolated credit and rebalance experiments. Units are exact and quotes synthetic."""

from fractions import Fraction

from .basket import ASSETS, mark, number, vector


MINT_RATIO = Fraction(2)
LIQUIDATION_RATIO = Fraction(3, 2)
AUCTION_DISCOUNT = Fraction(1, 20)


def _discounts(values):
    values = vector(values, partial=True)
    if any(discount >= 1 for discount in values.values()):
        raise ValueError("Discounts must be less than one")
    return values


def _apply_discounts(prices, discounts):
    return {asset: prices[asset] * (1 - discounts[asset]) for asset in ASSETS}


def assess_credit(basket, collateral, debt, benchmark, *, discounts=None,
                  haircuts=None, depth=None, buffer_dau=0, stale=(), existing=False):
    """Price one vault and one auction step. Existing auctions continue after opening."""
    collateral = vector(collateral, partial=True)
    debt = number(debt)
    buffer_dau = number(buffer_dau)
    benchmark = vector(benchmark, positive=True)
    discounts = _discounts(discounts or {})
    haircuts = _discounts(haircuts or {})
    depth = collateral if depth is None else vector(depth)
    if debt <= 0 or buffer_dau < 0 or set(stale) - set(ASSETS):
        raise ValueError("Invalid debt, buffer, or stale asset")
    output = {
        "status": "stale" if stale else "healthy",
        "reference_usd": None,
        "collateral_ratio": None,
        "mint_limit_dau": None,
        "sold": vector({}, partial=True),
        "unsold": collateral.copy(),
        "returned": vector({}, partial=True),
        "buyer_burn_dau": Fraction(),
        "buffer_burn_dau": Fraction(),
        "buffer_remaining_dau": buffer_dau,
        "active_debt_dau": debt,
        "bad_debt_dau": Fraction(),
    }
    if not stale:
        reference = basket.reference(benchmark)
        custody = _apply_discounts(benchmark, discounts)
        recognized = mark(collateral, _apply_discounts(custody, haircuts))
        output["reference_usd"] = reference
        output["collateral_ratio"] = recognized / (debt * reference)
        output["mint_limit_dau"] = recognized / (MINT_RATIO * reference)
        if existing or output["collateral_ratio"] < LIQUIDATION_RATIO:
            _auction(output, collateral, custody, depth, reference, debt, buffer_dau)
    _check_resolution(output, collateral, debt, buffer_dau)
    return output


def _auction(output, collateral, custody, depth, reference, debt, buffer_dau):
    available = {asset: min(collateral[asset], depth[asset]) for asset in ASSETS}
    executable = mark(available, custody) * (1 - AUCTION_DISCOUNT) / reference
    buyer_burn = min(debt, executable)
    fraction = buyer_burn / executable if executable else Fraction()
    sold = {asset: available[asset] * fraction for asset in ASSETS}
    unsold = {asset: collateral[asset] - sold[asset] for asset in ASSETS}
    remaining_debt = debt - buyer_burn
    output.update(status="auctioning", sold=sold, unsold=unsold, buyer_burn_dau=buyer_burn)
    if remaining_debt == 0:
        output.update(status="closed", returned=unsold, unsold=vector({}, partial=True))
    elif not any(unsold.values()):
        buffer_burn = min(remaining_debt, buffer_dau)
        bad_debt = remaining_debt - buffer_burn
        output.update(status="bad_debt" if bad_debt else "closed", buffer_burn_dau=buffer_burn,
                      buffer_remaining_dau=buffer_dau - buffer_burn, bad_debt_dau=bad_debt)
        remaining_debt = Fraction()
    output["active_debt_dau"] = remaining_debt


def _check_resolution(output, collateral, debt, buffer_dau):
    accounted = sum(output[key] for key in (
        "buyer_burn_dau", "buffer_burn_dau", "active_debt_dau", "bad_debt_dau",
    ))
    if debt != accounted or buffer_dau != output["buffer_burn_dau"] + output["buffer_remaining_dau"]:
        raise RuntimeError("Credit settlement does not reconcile")
    for asset in ASSETS:
        if collateral[asset] != sum(output[key][asset] for key in ("sold", "unsold", "returned")):
            raise RuntimeError(f"{asset} liquidation inventory does not reconcile")


def rebalance_plan(basket, prices, supply, *, depth, fee_bps, sponsor_cash):
    """Test a candidate reserve transition. No holdings or DAU are changed."""
    prices = vector(prices, positive=True)
    depth = vector(depth)
    supply, fee_bps, sponsor_cash = map(number, (supply, fee_bps, sponsor_cash))
    if supply <= 0 or not 0 <= fee_bps <= 10000 or sponsor_cash < 0:
        raise ValueError("Invalid supply, fee, or funding")
    successor = basket.rebalance(prices)
    before = basket.in_kind(supply)
    after = successor.in_kind(supply)
    trade = {asset: after[asset] - before[asset] for asset in ASSETS}
    turnover = mark({asset: abs(trade[asset]) for asset in ASSETS}, prices)
    fee = turnover * fee_bps / 10000
    depth_failures = [asset for asset, quantity in trade.items() if abs(quantity) > depth[asset]]
    if mark(before, prices) != mark(after, prices):
        raise RuntimeError("Rebalance does not preserve reference value")
    return {
        "reference_before_usd": basket.reference(prices),
        "reference_after_usd": successor.reference(prices),
        "trade_quantities": trade,
        "candidate_units": dict(successor.units),
        "two_way_turnover_usd": turnover,
        "fee_usd": fee,
        "insufficient_depth": depth_failures,
        "fee_shortfall_usd": max(Fraction(), fee - sponsor_cash),
        "eligible_in_model": not depth_failures and sponsor_cash >= fee,
    }
