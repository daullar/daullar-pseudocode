# Listed-fund redemption and partial settlement

Research draft for review. This pilot model assumes the DAU
claim is defined by fixed fund-share quantities. It uses synthetic balances
and confirmations and makes no live custody, payment, or legal representation.

## Proposed holder terms for review

- An approved holder receives a quote after all three funds have a valid
  common official closing-price observation on the designated settlement
  calendar. The quote specifies the eligible date, timestamp and expiration,
  the whole shares due, and the dollar amount due for the fractional residual.
  A halt or missing valid close defers the entire quote. The operator must
  define the official price sources, cutoff and halt rules in the final terms.
- Confirming the quote locks the DAU and reserves cash for the original
  remainder. The named operator or settlement agent remains responsible on the
  original terms. The registry records only verified shares and cash moved.
- Count five settlement business days from confirmation, with the next
  settlement day as day one. At the fifth day's close, if the case is still
  open, send the holder a statement of delivered and outstanding legs and
  the resolution deadline. The model uses five additional settlement business
  days. At the second deadline, refer an open case to the named resolution
  authority. An accepted make-good can still be unpaid at either deadline.
  The deadlines trigger notice and referral and never themselves unlock or
  retire the claim.
- Completion requires evidence of all quoted deliveries and the original
  cash payment. Unwind requires authorization and verified reversal or
  return of every completed share or cash movement. A cash make-good
  requires the holder's consent to the specific undelivered whole shares and
  original quote value, and requires verified payment before retirement.
  The operator must confirm that outstanding original delivery instructions
  cannot settle before proceeding with an alternative. Define who can approve
  each path, the status and evidence delivered to holders, and the independent
  resolution authority before onboarding.
- The cash buffer funds the original fractional remainder. The operator funds
  cash in substitution for undelivered whole shares. The governing terms
  must identify the buffer owner, the source of the operator funds, approved
  disposition of excess shares, the beneficiary of any proceeds, and who
  bears fees, market moves, and shortfalls. Remaining holder entitlements
  must be covered before any proceeds are released. Counsel and the custodian
  must confirm the rights and operational steps. These model terms do not
  establish legal ownership or an enforceable custody arrangement.

## Ledger rules

Calculate expected custody inventory as the share entitlements of **all**
outstanding DAU, including locked DAU, plus separately booked excess shares
from closed redemptions, less only confirmed net share deliveries for open
redemptions. An order, pending instruction, or consent event by itself does
not permit reducing expected inventory. Keep original cash separately
reconciled against independently observed buffer cash.

On closure, regular completion removes the entitlement and adds the ordinary
rounding residual. A make-good adds those same rounding residuals and the
undelivered whole shares kept through substitution. The expected custody
positions remain equal before and after this accounting reclassification.
Verified unwind restores the earlier position and leaves the claim outstanding.
If reported inventory is below the expected result, latch the pause on new
activity. A subsequent matching snapshot alone does not authorize resumption.

## Four acceptance cases

Each case starts with one confirmed quote for 12.04 gold shares, 43.50 silver
shares and 12.25 mining shares, using hypothetical prices of $250, $35, and
$40. The open redemption has confirmed delivery of 12 gold and 43 silver shares.
The 12 mining shares and $37.50 are still due.

| Path | Result |
| --- | --- |
| Completion | Confirm the final 12 mining shares and $37.50 buffer payment. Retire DAU and record 0.04 gold, 0.50 silver and 0.25 mining shares as rounding excess. |
| Verified unwind | Confirm return of the 12 gold and 43 silver shares and reversal of any paid cash. Unlock DAU and book no excess. |
| Holder-approved make-good | Obtain consent for $480 in operator-funded cash covering 12 mining shares. Confirm both the $480 and original $37.50. Retire DAU and retain ordinary rounding excess plus 12 mining shares as substitution excess. The model reports 1,225 mining shares held and 1,212.75 owed across this 100-claim experiment. |
| Unexplained shortfall | Report one fewer mining share without a verified movement. The locked claim remains outstanding and the discrepancy pauses new redemptions. |

## Run the model

From the reference repository root:

```sh
python -m daullar settlement
python -m unittest discover -s tests
```

This in-memory model assumes authenticated inputs and a single writer. It
implements the redemption side and exposes the pause state for an eventual
issuance adapter. It does not mint, move money, send notices, execute funding
trades or authenticate custody evidence. Quote amounts must already resolve
to exact cents. Production still needs a defined cent-rounding policy,
durable transaction and reconciliation records, a verified settlement calendar,
formal rights, eligible recipients, and tested custody and payment adapters.
