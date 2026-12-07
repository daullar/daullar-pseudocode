# Daullar

**A redeemable basket of precious metals and mining equities**

Research white paper v0.2 | December 2026

## Abstract

Daullar (DAU) is a proposal for a transferable claim on defined quantities of gold, silver, and mining-equity exposure. A DAU starts with a reference value of $1 at a chosen base snapshot. From then on, its reference value moves with the basket. In the initial design, creation and redemption exchange exact quantities of eligible asset tokens for DAU. The reserve holds one complete basket per DAU outstanding. The reference implementation simulates that accounting and compares it with a separate borrowing system.

The research release includes code, deterministic scenarios, and a price-replay tool. There is no live token, issuer, reserve, redemption service, or public sale. Asset selection and legal rights remain launch dependencies.

## What one DAU represents

The starting weights are illustrative. They express the intended balance between direct precious-metal exposure and the equity risk of companies that mine metals.

| Sleeve | Base weight | Eligible instrument to investigate | Main risks |
| --- | ---: | --- | --- |
| Gold | 60% | An enforceable, transferable claim on allocated gold | Custodian, issuer, transfer restrictions, and metal prices |
| Silver | 30% | An enforceable, transferable claim on allocated silver | The same custody risks, plus independent market depth and price behavior |
| Mining equities | 10% | A transferable security or regulated fund interest that tracks a defined mining-equity universe | Equity drawdowns, market hours, dividends, corporate actions, and investor eligibility |

The formulas use one consistent quote currency. Let *w* be each constituent's base weight, *p₀* its price at the base snapshot, and *pₜ* its price at time *t*. Set each constituent quantity *q* to *w / p₀*, so that the published reference equals $1 at the base snapshot. Afterward the DAU reference is the sum of *q × pₜ* across the three assets. As an illustration, a 70% drop in the mining sleeve with both metals flat lowers a freshly normalized basket from $1.00 to $0.93.

The quantity schedule, asset identities, units, base snapshot and price conventions are part of the instrument specification. Physical metal units and a fund share have different units. A mining index is a benchmark, and the reserve requires an actual deliverable instrument. A candidate instrument and its benchmark must identify whether prices include dividends, how corporate actions are handled, and who receives cash flows. This research release uses an equity proxy and makes no distribution promise.

A benchmark value, a token's executable market price, and its enforceable legal claim answer different questions. The reference measures the basket. A DAU trade may clear at a premium or discount because market makers face fees, limited eligibility, or constrained liquidity. The quantities paid on redemption follow the instrument terms. Local purchasing power and fiat proceeds will vary.

## Issuance and redemption

1. An eligible participant submits a creation order. DAU is issued only after a complete bundle of the three eligible assets settles into the reserve. The same finalized deposit can support one issuance.
2. DAU transfers move existing claims between eligible accounts. Transfers do not increase supply or change reserve balances.
3. An eligible holder submits a redemption order. Settlement retires the requested DAU and delivers the prescribed quantities of all three eligible tokens. A complete transfer settles the order. If some legs cannot be delivered, the request stays pending or is canceled and the holder keeps the claim.
4. Reconcile circulating supply, treasury-held DAU, pending orders, and eligible inventory by constituent. A shortage or unavailable asset pauses minting and basket redemption pending authorized recovery. Inventory requires independent custody evidence.

This is in-kind redemption of asset tokens. Access to cash or physical metal requires a separate conversion and may involve different eligibility, fees, settlement windows, minimums, and counterparties. Document who can exercise each right before service begins. If reserve recovery is insufficient, applicable contracts and law govern claims. The proposed launch terms should specify equal ranking for holders and a coordinated recovery process, subject to counsel confirming that treatment. The model preserves balances during a pause and leaves asset recovery to those terms.

## Reserve, benchmark, and governance

The target architecture uses a segregated reserve, independently reconciled asset and token balances, and a published issuance and redemption ledger. The custody documents must establish beneficial rights, encumbrance limits, insolvency treatment, transfer restrictions, reporting, and emergency succession. A balance attestation is one input. Ownership, access and encumbrances require separate evidence. Select the actual asset representations and custodians only after those rights and dependencies are verified.

Publish the complete benchmark methodology with calendars, quote timestamps, permitted sources, stale flags, corporate actions and revision history. Publish the methodology for valuation and the execution policy separately. The pure in-kind path does not need a live price to calculate quantities, but issuance and redemption still depend on custody, reserve reconciliation, transfer eligibility, and finality. Market reports should label stale sources and suppress a current combined quote when a required source is stale. Borrowing and any priced conversions depend on current quotes. Benchmark design can draw on IOSCO's principles and the published precious-metal benchmark conventions in the references.

For the first evaluated design, quantities remain fixed. A future quarterly reset can calculate a new basket at the same reference level using a common observation snapshot. Resetting reference weights and replacing held assets are distinct operations. A migration needs execution limits, funded costs, and a completed custody reconciliation before a new quantity schedule becomes effective. Until then the current schedule continues. A governance process should name its decision makers, require review by independent roles, log votes and changes, provide notice, separate emergency powers from routine upgrades, and retain an audited rollback or recovery process where possible.

Choose an established settlement rail after examining token eligibility, custody interoperability, finality, fees, and upgrade control. The first implementation should use one rail and one supply ledger. This proposal includes no new consensus mechanism, bridge, staking yield, founder distribution, or governance token. Any creation, redemption, or ongoing custody fees must be disclosed. A production design should fund operating costs explicitly and track fees separately from the assets backing holder claims. A sponsor-funded experiment is included for a future rebalance.

## Borrowing and liquidation research

A borrowing protocol can let someone retain exposure to pledged assets while drawing a basket-denominated loan. Model it as a separate instrument with separate claims and reserves. Fully reserved DAU and a debt-issued unit should share a token identifier only if a later design proves equal redemption rights, a reconciled combined balance sheet, and an enforceable loss allocation.

The credit experiment compares a matched basket with gold-only, silver-only, and mining-equity-only collateral. For each position, divide eligible collateral value by the DAU debt valued at the basket reference. Apply separate discounts to model custody-token marks and additional haircuts for collateral recognition. Illustrative parameters are 200% at origination, liquidation below 150%, and a 5% auction discount applied to executable collateral marks. During an auction, depth limits each asset's sale. A sale retires only the debt actually paid. After collateral is exhausted, an explicitly funded buffer can absorb a portion of the deficit. Any remaining deficit is recorded as bad debt and remains outstanding in the experiment.

When benchmarks and backing move together, a matched vault can preserve its collateral ratio while DAU loses fiat value. A vault holding just gold can lose coverage when silver and mining equities rise. Even a matched vault can fail when custody tokens trade below their benchmark assets or cannot be sold. The first evaluated design uses fully reserved issuance so that a transfer or ordinary redemption has no dependence on borrower liquidations or a credit buffer.

## Reproducible results

The reference code uses exact rational arithmetic and synthetic inputs. The stress grid uses 27 combinations of independent constituent benchmark moves of -50%, 0%, and +50%, with uniform custody discounts of 0%, 20%, and 40%. Each starting portfolio is valued at $2,000 against 1,000 DAU of experimental debt. The grid assumes full auction depth, a 5% auction discount, and no funded buffer. Cases carry no probabilities.

| Initial collateral | Liquidation cases out of 81 | Bad-debt cases out of 81 | Largest modeled bad debt |
| --- | ---: | ---: | ---: |
| Complete basket | 27 | 0 | 0 DAU |
| Gold only | 39 | 12 | 366.67 DAU |
| Silver only | 36 | 19 | 525.00 DAU |
| Mining equities only | 38 | 23 | 592.86 DAU |

The separate rebalance demonstration preserves a $1.20 reference at the reset. At 1,000 DAU of supply, resetting to 60/30/10 requires $360 of two-way turnover and $0.90 in externally funded modeled fees at 25 basis points. The candidate fails the modeled execution checks when the miner leg has zero depth or when fee funding is absent.

The CSV replay compares a fixed basket with quarterly weight resets, using the first supplied observation of a new calendar quarter as the reset snapshot. The included CSV is synthetic. A historical or pilot conclusion requires licensed and synchronized data for the selected deliverable instruments, documented corporate-action adjustments, realistic bid-ask spreads and fill sizes, and custody-token deviations. The code does not estimate an observed peg, future volatility, adoption, transaction throughput, or the probability of insolvency.

## Access, privacy, and deployment gates

The first research pilot should test online creation, peer transfer, redemption and reserve reconciliation on one settlement rail. The intended users must be able to understand the basket, the fee, the settlement state, and what they receive on exit. If the project later studies agents, feature phones or intermittent networks, define pending versus final payment, dispute resolution and who bears loss. Offline authentication alone cannot establish final settlement. Collect proof of custody and settlement without publishing participants' personal information. Define access controls, record retention and required reporting before gathering real data.

A public research release is appropriate while these questions are evaluated. A limited real-value pilot requires completion and review of the following gates.

| Gate | Evidence required |
| --- | --- |
| Asset and benchmark | Named, deliverable instruments for all three sleeves, licensed data, asset identifiers, common observation policy, market-depth and transfer tests |
| Legal and custody | Identified issuer and custodians, enforceable holder terms, asset segregation, business and jurisdiction analysis, investor and redemption eligibility, independent reserve reporting |
| Engineering | A single settlement rail, fixed-point and rounding specification, authenticated and replay-resistant custody events, concurrency and failure recovery tests, reviewed permissions, independent implementation audit |
| Operations | Monitored inventory and supply reconciliation, pause and recovery drills, funding disclosures, incident contact, controlled participant limits, documented fees and settlement targets |
| Evidence | Reproducible historical analysis, reproducible protocol tests and independent review before any expansion |

The mining-equities sleeve requires particular diligence. The underlying instrument may be a security and its tokenized form can confer different rights depending on how it is issued or held. The SEC staff statement is a starting point for U.S. instrument analysis. U.S. money transmission and payment stablecoin rules, and frameworks such as the EU Markets in Crypto-Assets Regulation, also warrant jurisdiction-specific review. No classification or approval is asserted here.

## References

- [Daullar public code and reference implementation](https://github.com/daullar/daullar-pseudocode)
- [BIS and CPMI, Tokenisation in the context of money and other assets](https://www.bis.org/publications/tokenisation-context-money-and-other-assets-concepts-and-implications-central-banks)
- [IOSCO, Principles for Financial Benchmarks](https://www.iosco.org/library/pubdocs/pdf/ioscopd415.pdf)
- [LBMA, Precious Metal Prices and benchmark administration](https://www.lbma.org.uk/prices-and-data/lbma-precious-metal-prices)
- [Paxos, PAX Gold terms, as an example of asset-specific rights and redemption conditions](https://www.paxos.com/terms-and-conditions/pax-gold-terms-conditions)
- [SEC divisions, Statement on Tokenized Securities, January 2026](https://www.sec.gov/newsroom/speeches-statements/corp-fin-statement-tokenized-securities-012826-statement-tokenized-securities)
- [FinCEN, Guidance on business models involving convertible virtual currencies](https://www.fincen.gov/system/files/2019-05/FinCEN%20Guidance%20CVC%20FINAL%20508.pdf)
- [United States, Guiding and Establishing National Innovation for U.S. Stablecoins Act](https://www.govinfo.gov/app/details/PLAW-119publ27)
- [European Union, Regulation (EU) 2023/1114 on Markets in Crypto-Assets](https://eur-lex.europa.eu/eli/reg/2023/1114/oj/eng)
- [BIS Innovation Hub, Project Polaris handbook for offline payments](https://www.bis.org/publications/project-polaris-handbook-offline-payments-cbdc)
