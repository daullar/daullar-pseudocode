# Daullar

Daullar proposes a redeemable basket initially weighted **60% gold, 30% silver,
and 10% mining equities**. One DAU starts at a reference value of $1 and then
moves with its constituent quantities. This repository contains a research
reference implementation and reproducible stress experiments.

- [Research white paper v0.2](docs/WHITEPAPER.md)
- [Reference protocol and settlement acceptance criteria](docs/PROTOCOL.md)
- [Project website](https://www.daullar.com/)

## Run locally

Use Python 3.10 or later. Runtime dependencies are from the standard library.

```sh
python -m daullar
python -m daullar credit
python -m daullar grid
python -m daullar rebalance
python -m daullar replay --prices examples/synthetic-prices.csv
python -m unittest discover -s tests -v
```

The examples separate the fully reserved DAU ledger from the borrowing lab.
Output is JSON, with exact quantities represented as strings such as "6/5".
The replay input must be a synchronized CSV with the header
`date,gold,silver,miners`, ISO dates sorted in increasing order, and strictly
positive prices. The included data are invented. For other data, record
instrument IDs, quote currency and time convention, data rights, adjustments,
and missing observations.

The reserve ledger runs in memory. It is a model of the custody handoff and
DAU accounting, without live assets, signatures, custody integrations, or a
network. The credit lab and quarterly replay are research tools. Run the
tests and use the assumptions in the paper when interpreting the results.

The earlier `daullar_pseudocode.py` is historical and is not used by these
commands. The updated research implementation is in `daullar/`. License
terms in `LICENSE` apply to the new reference implementation and tests.
