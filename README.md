# Daullar

Daullar proposes a redeemable claim on fixed quantities of listed funds,
initially weighted **60% gold, 30% silver, and 10% mining equities**. The v0.3
pilot design uses conventional securities custody and a registry of claims.
An eligible holder would receive whole shares in a brokerage account and
cash for fractional remainders.

- [Research white paper v0.3](docs/WHITEPAPER.md)
- [Listed-fund settlement specification and acceptance cases](docs/LISTED_FUND_SETTLEMENT.md)
- [Project website](https://www.daullar.com/)

## Run the listed-fund reference

Use Python 3.10 or later. Runtime dependencies are from the standard library.
The settlement calendar uses the system's IANA time-zone data.

```sh
python -m daullar settlement
python -m unittest discover -s tests -v
```

The settlement demo uses four synthetic variants of the same redemption.
It shows ordinary completion, verified unwind, holder-approved cash
make-good and a missing custody share that triggers a pause. The model keeps
the original cash remainder separate from operator-funded substitution, and
records the whole shares and rounding fractions retained after a redemption.
It includes deadline notices and referral records. It does not send them.

This is an in-memory research model that assumes an authenticated custody
adapter. It has no live issuance, brokerage integration, custody attestation
or payment execution. Candidate funds and custodians still require approval.

## Earlier experiments and reproducibility

```sh
python -m daullar all
python -m daullar token-settlement
python -m daullar credit
python -m daullar rebalance
python -m daullar replay --prices examples/synthetic-prices.csv
```

[Earlier tokenized-asset feasibility research](docs/FEASIBILITY.md) and the
[earlier reserve experiments](docs/PROTOCOL.md) remain available for
comparison. The replay input is synchronized CSV with the header
`date,gold,silver,miners`, strictly increasing ISO dates, and positive prices.
The supplied prices and custody confirmations are synthetic. JSON output
represents exact quantities as strings such as "6/5".
The historical `daullar_pseudocode.py` remains in the repository as an archive.
