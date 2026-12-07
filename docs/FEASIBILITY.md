# Earlier tokenized-asset feasibility study

December 2026. This earlier experiment is preserved for comparison. The current pilot proposal uses listed funds and conventional custody. See [the v0.3 white paper](WHITEPAPER.md).

Research evidence only. Ethereum mainnet is the comparison rail
for instrument diligence. The executable dry run uses one fictional rail,
fictional accounts, synthetic denominators and zero real funds. No transactions
were broadcast and no issuer, broker or custodian was onboarded.

## Candidate instruments and evidence

The core design retains 60% gold, 30% silver, and 10% mining equities at the
base snapshot. These are candidates to investigate. None is an approved reserve
asset. A published token format is evidence of a possible common interface.
Custody, product terms, operational settlement and participant eligibility
must still be verified separately for the specific proposed structure.

| Sleeve | Instrument and published evidence | Required evidence before acceptance |
| --- | --- | --- |
| Gold | Paxos PAX Gold (PAXG). Paxos describes allocation to specified London Good Delivery bars and describes Ethereum access. Its terms include verified-customer issuer services and restrictions including freeze powers. | Confirm the canonical contract, decimals, legal account type, custody segregation, who can instruct transfers, and issuer clearance for creation and in-kind delivery to the proposed cohort. |
| Silver | SilverToken (SLVT). The provider describes an Ethereum ERC-20 receipt for allocated silver. Its public FAQ states a 200-ounce minimum for physical redemption. Product terms and FAQ describe a variable amount of silver per token. | Obtain current written terms, contract identity and decimals, independent attestations and outstanding supply reconciliation, enforceability and insolvency treatment, verified current minimums, authorized accounts and support for the proposed omnibus or segregated reserve. Model fixed SLVT token quantities separately from their changing metal entitlement. |
| Mining equities | Backed Assets (JE) Limited's VanEck Gold Miners xStock (GDXx), ISIN CH1564487234, referencing the VanEck Gold Miners ETF. The issuer lists Ethereum ERC-20 and describes it as a tracker certificate. Its public restrictions exclude offering, selling or delivering to U.S. persons as specified in its terms. | Obtain final terms and issuer/counsel confirmation for Daullar's reserve holder, every intended recipient class, resale/re-delivery, use as reserve backing, transfer restrictions, corporate actions, creditors' rights, actual redemption path, custody support and trading calendar. Confirm canonical contract and decimals. |

A holder in the proposed Daullar flow receives the exact eligible reserve tokens.
Receipt of a token does not itself establish direct physical delivery, an
issuer account, direct ownership of ETF shares, or a right to redeem below
issuer minimums. In-kind token delivery and exit through an underlying issuer
are separate steps and require separate terms.

A U.S.-facing pilot cannot use this GDXx diligence path as currently framed.
A non-U.S. cohort is also unqualified until eligibility, reserve use and
onward transfer rights are confirmed in writing. Evaluate any substitute under
its own terms. A metals-only control with gold and silver weights normalized
to two-thirds and one-third can test how much complexity the mining sleeve
adds. That control would still need custody and eligibility approval and
is not a change to DAU's basket.

## Dry-run results

Run `python -m daullar token-settlement` from the repository root.

1. A creation order remains submitted without issuing DAU until the fixture
   reports final, exact delivery of all three legs. A retry with the same
   receipt is idempotent. Reusing the receipt for another instruction fails.
2. A portion of the issued DAU transfers between two eligible model accounts.
   A recipient outside the simulated cohort is rejected.
3. A redemption request locks the designated DAU. A mining-leg outage before
   submission leaves redemption pending without burning DAU or releasing any
   constituent. Canceling that unsubmitted request unlocks the claim. A
   submitted request requires conclusive final evidence of zero delivery to
   release it without a burn.
4. With all legs available, a new redemption retires the locked DAU after
   final, exact delivery and reconciles the remaining accounted inventory to
   the modeled independent custody observation.
5. A contradictory finalized receipt reports gold and silver delivery without
   miners. The affected order is quarantined, its DAU remains locked, and the
   supply and accounted reserve stay unchanged. An independent inventory
   observation records the gold and silver deficits against accounted units.
   The lab suspends new settlement and transfers pending incident reconciliation.
   The accounted reserve is a claim ledger, not proof of real custody inventory.

All orders and transfers use an exact minimum lot. For each asset, express the
number of its smallest units per smallest DAU unit as a fraction. The least
common multiple of the three reduced denominators is the minimum DAU lot.
Under the example basket prices and fictional 18-decimal precision on all four
tokens, 33,000 DAU atoms deliver 9 gold, 396 silver and 22 mining atoms exactly.
This is a representability constraint. Commercial order minimums, fees,
support for partial lots outside circulation and rounding policy still require
design. No candidate's deployed contract decimals were assumed in that result.

## Live feasibility gates

| Gate | Pass evidence |
| --- | --- |
| Instrument identity | Independently verify chain ID, canonical contract, decimal precision, control and upgrade roles, transfer behavior and current instrument terms. |
| Common custody and rights | One identified reserve arrangement can hold all three eligible tokens. Each issuer and relevant counsel confirms permitted reserve use and eligible onward delivery. Holders' claims, segregation, insolvency rank, source-of-truth and recovery process are documented. |
| Rail and receipt evidence | Test a single atomic settlement instruction with the actual token behaviors in a no-value environment where possible. Bind evidence to chain, finalized block, order, permitted contract IDs, sender, recipient, amounts and successful state change. If atomic settlement or provable zero delivery cannot be shown, the proposed reserve path is ineligible until an independently reviewed alternative is available. |
| Operational readiness | Demonstrate fees, finality rules, minimum amounts, cutoff windows, contacts, eligibility checks, monitoring, daily independent reconciliation and incident recovery on the chosen rail. Run a failure drill with the mining leg paused or rejected. |
| Evidence and review | Identify participants and jurisdiction, review actual controlling terms, validate usable depth and custody operations, and obtain independent security review before a real-value pilot. |

The lab has no live rail adapter, durable transaction processor, wallet, key
management, on-chain contract, real finality verification, legal approvals,
or custody confirmation. Its receipt fixture models what an authenticated
adapter would need to prove. Reconciliation surfaces a discrepancy and holds
the incident open for humans. It does not infer restitution or a recovery right.

## Sources

- [Paxos, PAX Gold allocation and network overview](https://support.paxos.com/articles/5590384005-pax-gold-paxg-overview)
- [Paxos, PAX Gold terms and restrictions](https://www.paxos.com/terms-and-conditions/pax-gold-terms-conditions)
- [SilverToken, provider terms for SLVT](https://silvertoken.com/terms-and-conditions/)
- [SilverToken, physical redemption FAQ](https://silvertoken.com/faq/)
- [Backed Assets, VanEck Gold Miners xStock product and distribution restrictions](https://assets.backed.fi/products/vaneck-gold-miners-xstock)
- [Ethereum documentation, transaction lifecycle](https://ethereum.org/developers/docs/transactions/)
