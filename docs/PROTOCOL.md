# Earlier reserve experiments

The [listed-fund settlement specification](LISTED_FUND_SETTLEMENT.md) describes
the primary v0.3 pilot model. This document describes the earlier token-based
and credit references retained for comparison.

This specification describes the in-memory reserve model. The white paper
proposes a later implementation using independently verified custody events
and a single settlement rail.

## State and interfaces

- An epoch is an immutable three-asset schedule of strictly positive quantities
  per DAU. The initial level is the weighted sum of unit quantities and
  base prices. Every reserve instance uses one epoch.
- Settled state consists of a nonnegative outstanding DAU supply, nonnegative
  holder balances whose sum equals that supply, and a per-asset recorded
  inventory equal to scheduled quantity times outstanding supply.
- A confirmed mint credits a beneficiary and adds a complete settled bundle
  with exact quantities. A transfer debits and credits existing balances.
  An atomic redemption debits a holder, retires DAU, and removes the complete
  bundle from inventory.
- A stable event ID uniquely binds the command, all normalized arguments, and
  its outcome. Repeating an accepted operation has no second effect. Reusing
  an ID for a different operation is rejected. A failed operation may retry
  after its preconditions hold. A production adapter must independently bind
  each custody receipt, rail transaction, and instruction to a unique source
  identity. In particular, two API event IDs cannot authorize the same deposit.
- The model accepts independently observed custody quantities and flags any
  deficit. Observed excess is reported without crediting it. Unavailable
  constituents or flagged deficits pause issuance and basket delivery.
  Transfers remain possible under the model, with the interruption disclosed.
- Inputs use integers, exact decimal or fraction strings, or fractions. The
  reference model has no production denomination, fixed-point precision or
  rounding behavior. Ownership and bearer authentication are assigned to the
  caller. Process restarts reset the simulation.

## Settlement adapter acceptance

| Case | Required behavior for a later implementation |
| --- | --- |
| Confirmed deposit | Verify identity, eligibility, canonical asset IDs, finality, authorized amount and exact bundle before mint. |
| Duplicate or reordered event | Check durable instruction and custody receipt IDs transactionally. Retries return the same settlement receipt. |
| Partial outbound settlement | Hold the pending claim in escrow and finalize only against complete delivery. Document compensation and cancellation for non-atomic rails before enabling them. |
| Asset or custody outage | Pause affected issuance and full-basket delivery, disclose cause and observed reserves, and preserve pending claims. Resume after independently reconciled recovery. |
| Coverage shortfall | Freeze priced issuance and full-basket redemption. Follow a pre-agreed collective recovery process with no preferential discretionary payouts. |
| Role or signer failure | Separate mint authorization, reserve movement, attestation, emergency pause and recovery approval. Define key rotation, audit and incident procedures. |
| Rail failure or fork | Follow a published finality rule and canonical state recovery process. Reconcile balances and extinguished claims before opening service. |

## Credit lab and rebalancing

The credit lab models an isolated basket-denominated loan. A stale constituent
suppresses valuation and execution. In liquidation, custody marks and the
auction discount cap the DAU buyers can pay per unit. Asset-by-asset depth
caps quantities. The borrower gets unsold assets only after repayment. A
modeled buffer burns pre-funded DAU only once all collateral is sold, and the
remaining liability is retained as bad debt. The lab has no mutualized pools,
borrower payments, liquidation time model, or dynamic order book. It does not
issue reserve DAU.

The rebalance calculator chooses successor quantities at the existing reference
level from a common price snapshot. It computes the difference between the
current reserve and the successor reserve. Depth and external fee funding are
conditions for the candidate to pass in the model. An actual transition would
need committed execution, a reconciled successor reserve, migration rights,
a published epoch activation time, and a procedure to abandon the transition
safely. The published research protocol uses a fixed epoch.

The project should publish hashes, eligible quantities, issued supply,
reconciled inventory and disclosure state without exposing holder identities
or order details. A production implementation needs independent engineering
and legal review before it can handle real value.

## Token-rail settlement dry run

The [feasibility record](FEASIBILITY.md) specifies the candidate instruments,
integer lot derivation, final-receipt tests and incident handling for the
simulated rail. The lab reuses the reserve ledger and introduces pending,
submitted, settled, cancelled, reverted and quarantined orders. A pending
redemption reserves the DAU against double use. Client cancellation is limited
to orders that have never been submitted. Final, verified zero delivery can
release a submitted order. An incomplete or contradictory receipt quarantines
the order, retains its claim and requires independent inventory reconciliation.
