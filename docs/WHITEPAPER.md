# Daullar

**A redeemable claim on a basket of listed funds**

Research white paper v0.3 | December 2026

## Abstract

Daullar (DAU) is a proposal for a transferable claim on fixed quantities of three listed instruments. The starting basket targets 60% gold, 30% silver, and 10% mining equities. A segregated securities account would hold the reserve, and a registry would record outstanding claims. On redemption, an eligible holder would receive whole shares in a brokerage account and U.S. dollars for fractional remainders. The pilot design uses conventional securities and cash settlement.

This release includes a reference ledger, worked examples, and reproducible tests. There is no live Daullar token, issuer, reserve, redemption service, or public sale. The custodian, instruments, operating jurisdiction, and enforceable holder rights remain to be established.

## What one DAU represents

The three sleeves preserve the idea of precious-metal exposure with a smaller allocation to mining businesses. The following listed products are examples for due diligence. They are neither selected reserve assets nor recommendations to invest.

| Sleeve | Starting weight | Example for diligence | Exposure and main risks |
| --- | ---: | --- | --- |
| Gold | 60% | SPDR Gold Shares (GLD) | Bullion trust shares. Gold price, fund expenses, custody, and share-price deviations from net asset value. |
| Silver | 30% | iShares Silver Trust (SLV) | Bullion trust shares. Silver price, fund expenses, custody, and the market depth available for execution. |
| Mining equities | 10% | VanEck Gold Miners ETF (GDX) | Shares of a mining-equity fund. Equity drawdowns, operating and issuer risk, distributions, and corporate actions. |

At inception, divide each sleeve's starting value weight by its designated base price to find the quantity of that instrument backing one DAU. The quantities sum to a $1 reference at those base prices. After inception, publish the sum of each fixed quantity multiplied by its eligible share price. The value weights drift with prices. DAU can lose value in dollars, and its traded price, if a market develops, may differ from its published basket value.

Each holder's economic exposure is to the listed instruments. A redemption delivers fund shares and a cash remainder. Any subsequent conversion into bullion is subject to the applicable trust's separate terms. Fund expenses, premiums or discounts to net asset value, and distributions can change the exposure relative to direct ownership of bullion or mining shares. The first evaluated design uses fixed quantities. The treatment of distributions, splits, fund mergers, delistings, and any later change in weights must be documented before a pilot. Asset examples and underlying fund terms are linked in References.

## Issuance and redemption

1. An eligible participant requests creation. The proposed issuer accepts a complete, finalized deposit of the specified fund shares in a disclosed creation size. Issue DAU only after the custodian confirms the deposit and the registry reconciles it. The same receipt can support issuance once.
2. An eligible participant can transfer an existing DAU claim through the registry under the participant rules. A transfer changes recorded balances and leaves reserve inventory and outstanding supply unchanged.
3. For redemption, aggregate the request before rounding each sleeve down to whole shares. Value the remaining fractions in U.S. dollars using the official closing prices from the same eligible settlement business day. Give the holder an expiring quote showing the share quantities, cash amount, and pricing timestamp. If a fund is halted or a valid common pricing observation is unavailable, defer the whole request and provide a fresh quote when eligible prices return.
4. When an eligible holder confirms a quote, lock the DAU and earmark the original cash remainder. The operator arranges the nominated brokerage account's receipt of the shares and confirms cash separately. Record each verified leg. Retire DAU only when all quoted legs or an expressly accepted replacement have settled.

The cash remainder is worth less than one share per sleeve at the quote prices. It can still be a material share of a small request. Define a minimum order or maximum cash percentage, quote cutoff and expiry, fees, exact price sources, and cent-rounding policy before using real funds. If approved denominations make the cash amount unrepresentable in cents, the reference model rejects the quote rather than silently rounding it.

## Reserve, registry, and holder rights

The custodian's books would provide evidence of fund positions and transfers. The registry would provide evidence of holder balances, outstanding and locked DAU, and the claims those positions must cover. The governing documents need to connect the two, specify who controls reserve assets and when a claim is enforceable, and define the process when the records disagree. The intended arrangement is a segregated reserve held for holders' benefit with clearly defined rights if the issuer or custodian fails. That outcome must be demonstrated through the actual custody and governing agreements in the chosen jurisdiction.

Conventional book-entry settlement is a candidate for moving the listed shares between financial intermediaries. Verify that one custodian can hold the named instruments, restrict use of the reserve, deliver all three positions to eligible brokerage accounts, and report stable references for each leg. Also verify the separate cash payment and reversal paths. The model assumes an issuer-managed registry for the pilot. Public wallet transfers are outside this release.

Keep a dedicated redemption buffer separately accounted from securities entitlements and operator funds. The buffer pays only the original fractional remainder. The operator funds any cash substitution for undelivered whole shares. Remaining-holder entitlements take priority when reconciling securities. Governing terms must establish the cash buffer's ownership, funding, permitted replenishment, and beneficiary of any authorized sale of excess positions. A sale replenishes the buffer at actual net proceeds, which may differ from the original payout.

## Partial settlement and reconciliation

The confirmed quote remains the basis for performance. The named operator or settlement agent is responsible for completion. A delivery reported as pending cannot explain a shortage. While a redemption is open, calculate expected custody as all outstanding share entitlements, including locked DAU, plus excess shares already booked on closed claims, less only verified net outbound deliveries on open redemptions. A discrepancy showing an unexplained shortage pauses new minting and redemptions. A verified delivery already in flight can reconcile without pausing unrelated orders.

| Terminal outcome | Evidence needed | Treatment of DAU and excess shares |
| --- | --- | --- |
| Complete the original quote | Confirm every whole-share delivery and the original cash payment. | Retire the locked DAU and record the fractions retained in custody. |
| Verified unwind | Confirm the return of delivered shares and reversal of cash already paid. Clear any remaining transfer instructions. | Unlock DAU and restore the earlier position. Book no new excess. |
| Holder-approved cash make-good | Obtain explicit consent to the actual share quantities being replaced at original prices. Clear pending original delivery instructions. Confirm both the operator-funded substitution and the original cash remainder. | Retire DAU only after verified payment. Record the ordinary rounding fractions separately from the whole shares retained through substitution. |

At the fifth settlement business day's close after confirmation, provide a written statement to the holder if settlement remains open. The next business day after confirmation is day one. At the close of a further five settlement business days, refer any unresolved case to the named resolution authority. A notice, referral, or consent does not unlock or retire DAU. The legal terms must specify the authority, the calendar, disclosures, execution instructions, and allocation of costs or losses. The sample assumes the operator bears substitution costs and any operational losses. The buffer remains reserved for the quoted fractional cash amount.

At closure, remove the retired entitlement and book any new excess together. Previously verified outbound shares are already reflected in the custody reconciliation. On an unwind, retain the entitlement and account for the verified returns. This transition avoids double-counting securities or treating retained shares as available before the claim is resolved.

## Reproducible results

The listed-fund demonstration uses synthetic evidence and prices. A quoted redemption owes 12.04 gold shares, 43.50 silver shares, and 12.25 mining shares, priced at $250, $35, and $40 respectively. An ordinary completion delivers 12, 43, and 12 whole shares, plus $37.50 in cash. The three fractions stay in custody as separately tracked excess. The simulation starts with 100 such claims, so the companion specification's 1,225 mining shares held and 1,212.75 owed after the make-good are totals for the entire reserve.

Each of the following scenarios starts after the gold and silver deliveries are verified. The mining shares and the original cash remain outstanding.

| Scenario | Model outcome |
| --- | --- |
| Original completion | Delivery of the 12 mining shares and $37.50 retires DAU and records the three retained rounding fractions. |
| Verified unwind | Verified return of the gold and silver restores the original position and unlocks DAU. This scenario creates no excess. |
| Holder-approved make-good | Confirm $480 from the operator and $37.50 from the buffer. Retire DAU and record the 12 retained mining shares as substitution excess, plus 0.25 mining share as ordinary rounding excess. |
| Unexplained missing mining share | A custody report one share below expectation triggers the pause. The open redemption's event ID cannot account for the missing share. |

Use the [companion settlement specification](https://github.com/daullar/daullar-pseudocode/blob/main/docs/LISTED_FUND_SETTLEMENT.md) for the assumptions and reproduction commands. The reference model tests these paths, the two deadlines, idempotent receipt handling, stale consent, and overlapping use of the cash buffer. It does not process custody instructions, issue real DAU, verify broker evidence, or initiate payments. The earlier borrowing and tokenized-asset experiments remain available as research in the code package.

## Deployment gates

A publishable research model can explain how claims and custody positions should reconcile. A real-value pilot requires separate evidence.

| Gate | Evidence required |
| --- | --- |
| Instruments and data | Named share identifiers, agreed eligible accounts, trade and transfer restrictions, approved official-close sources, licensed data and corporate-action policy. |
| Legal and custody | Identified issuer, jurisdiction, custodian and operator, enforceable holder documents, documented segregation and insolvency rights, authority for partial-delivery recovery, and treatment of excess shares. |
| Settlement and controls | Verified share and cash finality, tested duplicate and delayed confirmations, independent inventory statements, quote and pause controls, access separation and incident procedures. |
| Pilot operations | Funded original-cash buffer and operator obligations, fees and minimums, named settlement calendar and resolution authority, and a full custody dry run covering completion and partial failure. |

The feasibility decision is whether an eligible holder can create, transfer, and redeem a claim through a verified custody arrangement with a clear and testable recovery path. Product suitability, legal classification, and any registration or licensing obligations need jurisdiction-specific review.

## References

- [Daullar public code and reference implementation](https://github.com/daullar/daullar-pseudocode)
- [State Street, SPDR Gold Shares (GLD)](https://www.ssga.com/us/en/intermediary/etfs/spdr-gold-shares-gld)
- [iShares, iShares Silver Trust (SLV)](https://www.ishares.com/us/products/239855/ishares-silver-trust-slv)
- [VanEck, VanEck Gold Miners ETF (GDX) fact sheet](https://www.vaneck.com/us/en/investments/gold-miners-etf-gdx-fact-sheet.pdf)
- [SEC Office of Investor Education and Advocacy, fractional share investing](https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins/investor-bulletins/fractional-share-investing-buying-slice-instead-whole-share)
- [DTCC, Settlement Web user guide](https://www.dtcc.com/products/training/helpfiles/settlement/settlement_help/help/settlement_web.pdf)
- [Uniform Commercial Code, Section 8-503, property interest in an intermediated financial asset](https://www.law.cornell.edu/ucc/8/8-503)
