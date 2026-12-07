"""Compare fixed and quarterly-reset basket levels on one synchronized price series."""

import csv
from datetime import date

from .basket import ASSETS, Basket, vector


def replay(stream):
    reader = csv.DictReader(stream)
    columns = ("date", *ASSETS)
    if tuple(reader.fieldnames or ()) != columns:
        raise ValueError("Expected CSV header date,gold,silver,miners")
    rows = []
    fixed = quarterly = previous = quarter = None
    for row in reader:
        if any(row.get(key) is None for key in columns) or None in row:
            raise ValueError("Missing or extra CSV values")
        day = date.fromisoformat(row["date"])
        if previous is not None and day <= previous:
            raise ValueError("Observations must be unique and strictly increasing")
        prices = vector({asset: row[asset] for asset in ASSETS}, positive=True)
        new_quarter = day.year, (day.month - 1) // 3
        if previous is None:
            fixed = quarterly = Basket.at_level(prices)
        changed = quarter is not None and new_quarter != quarter
        if changed:
            quarterly = quarterly.rebalance(prices)
        rows.append({
            "date": day.isoformat(),
            "fixed_usd": fixed.reference(prices),
            "quarterly_usd": quarterly.reference(prices),
            "quarterly_reset": changed,
        })
        previous, quarter = day, new_quarter
    if not rows:
        raise ValueError("Price series must contain at least one observation")
    return rows
