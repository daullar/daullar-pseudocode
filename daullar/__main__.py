"""Run Daullar's deterministic reserve, credit, and rebalance scenarios."""

import argparse
from fractions import Fraction
import itertools
import json
from pathlib import Path

from .basket import ASSETS, DEMO_BASKET, DEMO_PRICES
from .brokerage_demo import cases as listed_fund_cases
from .feasibility import settlement_demo
from .replay import replay
from .reserve import Reserve
from .risk import assess_credit, rebalance_plan


def reserve_demo():
    reserve = Reserve(DEMO_BASKET)
    reserve.mint("deposit-001", "alice", 100, DEMO_BASKET.in_kind(100))
    reserve.transfer("transfer-001", "alice", "bill", 25)
    delivered = reserve.redeem("redeem-001", "bill", 15)
    return {
        "supply_dau": reserve.supply,
        "alice_dau": reserve.balance("alice"),
        "bill_dau": reserve.balance("bill"),
        "delivered_basket": delivered,
        "remaining_inventory": reserve.inventory,
    }


def credit_demo():
    prices = {"gold": 1100, "silver": 25, "miners": 150}
    collateral = {
        "complete_basket": DEMO_BASKET.in_kind(2000),
        "gold_only": {"gold": Fraction(10, 11)},
        "silver_only": {"silver": 80},
        "miners_only": {"miners": Fraction(40, 3)},
    }
    outcomes = {
        name: assess_credit(DEMO_BASKET, assets, 1000, prices)
        for name, assets in collateral.items()
    }
    outcomes["gold_only_haircut_and_buffer"] = assess_credit(
        DEMO_BASKET, collateral["gold_only"], 1000, prices,
        discounts={"gold": "0.40"}, haircuts={"gold": "0.10"}, buffer_dau=100,
    )
    return outcomes


def grid_demo():
    """Count outcomes on an unweighted grid, with no implied probabilities."""
    portfolios = {
        "complete_basket": DEMO_BASKET.in_kind(2000),
        **{asset: {asset: Fraction(2000) / DEMO_PRICES[asset]} for asset in ASSETS},
    }
    moves = (Fraction(1, 2), Fraction(1), Fraction(3, 2))
    impairments = (Fraction(0), Fraction(1, 5), Fraction(2, 5))
    results = {
        name: {"cases": 0, "liquidations": 0, "bad_debt_cases": 0, "worst_bad_debt_dau": Fraction()}
        for name in portfolios
    }
    for factors, impairment in itertools.product(itertools.product(moves, repeat=3), impairments):
        prices = {asset: DEMO_PRICES[asset] * factor for asset, factor in zip(ASSETS, factors)}
        discounts = dict.fromkeys(ASSETS, impairment)
        for name, collateral in portfolios.items():
            row = assess_credit(DEMO_BASKET, collateral, 1000, prices, discounts=discounts)
            counts = results[name]
            counts["cases"] += 1
            counts["liquidations"] += row["status"] != "healthy"
            counts["bad_debt_cases"] += row["status"] == "bad_debt"
            counts["worst_bad_debt_dau"] = max(counts["worst_bad_debt_dau"], row["bad_debt_dau"])
    return results


def rebalance_demo():
    prices = {"gold": 3300, "silver": 20, "miners": 90}
    depth = {"gold": 100, "silver": 1000, "miners": 100}
    cases = {
        "adequate_depth_and_funding": (depth, 50),
        "miner_market_unavailable": (depth | {"miners": 0}, 50),
        "no_fee_funding": (depth, 0),
    }
    return {
        case: rebalance_plan(DEMO_BASKET, prices, 1000, depth=limits, fee_bps=25, sponsor_cash=cash)
        for case, (limits, cash) in cases.items()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = {"reserve": reserve_demo, "credit": credit_demo, "grid": grid_demo, "rebalance": rebalance_demo}
    modes["settlement"] = listed_fund_cases
    modes["token-settlement"] = settlement_demo
    parser.add_argument("command", nargs="?", default="all", choices=("all", "replay", *modes))
    parser.add_argument("--prices", type=Path, help="CSV for replay, with date,gold,silver,miners columns")
    args = parser.parse_args()
    if (args.command == "replay") != (args.prices is not None):
        parser.error("--prices is required for replay and only supported there")
    try:
        if args.command == "replay":
            with args.prices.open(encoding="utf-8", newline="") as stream:
                report = replay(stream)
        elif args.command == "all":
            report = {name: run() for name, run in modes.items()}
        else:
            report = modes[args.command]()
    except (OSError, ValueError, ZeroDivisionError) as error:
        parser.error(str(error))
    print(json.dumps(report, default=str, indent=2))


if __name__ == "__main__":
    main()
