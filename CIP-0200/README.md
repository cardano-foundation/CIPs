---
CIP: 200
Title: Transaction Urgency Signalling On Linear Leios
Category: Consensus
Status: Proposed
Authors:
  - Will Gould <will.gould@iohk.io>
  - Polina Vinogradova <polina.vinogradova@iohk.io>
  - Nicolas Henin <nicolas.henin@iohk.io>
  - Giorgos Panagiotakos <giorgos.panagiotakos@iohk.io>
Implementors: []
Discussions:
  - CPS discussion: https://github.com/cardano-foundation/CIPs/pull/1194
  - Original PR: https://github.com/cardano-foundation/CIPs/pull/1265
Solution To:
  - CPS-0031: https://github.com/cardano-foundation/CIPs/pull/1194
Created: 2026-06-24
License: CC-BY-4.0
---

## Abstract

We propose two lanes by which a user can submit a transaction to a node: urgent and standard. Only urgent transactions can enter Ranking Blocks. Both urgent and standard transactions can enter Endorser Blocks. Nodes produce Ranking Blocks more frequently than Endorser Blocks, and a Ranking Block enters the chain immediately. When capacity and queue order permit, an urgent transaction can therefore enter an earlier Ranking Block instead of the later Endorser Block path. This creates an earlier inclusion opportunity, not a guarantee of earlier inclusion.

The ledger enforces the urgency signalling rule: every transaction in a valid Ranking Block must carry a fee that covers the urgent quote for that block. In simulation under severe congestion, the mechanism preserves more urgent-class transaction value than linear Leios with today's flat fee. Retained value means the modelled gross transaction value that remains at inclusion, before fees. Urgent-class retained value improved across most simulated loads. At light load, the mechanism slightly reduces overall retained value, because transactions on the standard path wait longer while Endorser Blocks fill. The Rationale gives exact figures.

### Common misconceptions: clarified

* The premium above the ordinary minimum fee goes to the fee pot, like the rest of the fee.
* Under the normal block-production policy, a ready, qualifying EB certificate takes precedence over a direct RB transaction payload, regardless of urgent backlog. Urgent backlog therefore does not defer that certificate under this policy. Tips paid directly to a producer could give it a reason to break this policy; see [Why not leave priority to the mempool?](#why-not-leave-priority-to-the-mempool).
* A transaction entering the urgent lane is eligible but not guaranteed to be included in an RB, provided its fee covers the urgent quote. If it instead enters an EB, it still pays its full posted fee.
* Each lane’s quote is a posted price calculated by its controller. A larger posted fee provides headroom against quote increases; under the reference FIFO policy, it does not buy an earlier queue position.
* The standard lane has its own controller; it is not derived from the urgent quote.
* A standard transaction is _never_ eligible to enter an RB, even if a produced RB would be otherwise empty.
* Both lanes are dynamically priced. This doesn't mean, however, that either lane will be priced higher than min fee all the time. Only once windowed utilisation exceeds the target (by default in our specification, 50% for the urgent lane and 75% for the standard lane) does the price increase; below the target, conversely, the price decreases again.
* Standard transactions may never enter RBs in order to make RB entry ledger enforceable, so as to eliminate bribery as a route into the urgent resource for transactions not offering the urgent fee

### A note on linear Leios, as specified in CIP-0164

Not all transactions go through EBs in unmodified linear Leios as specified in [CIP-0164](https://github.com/cardano-foundation/CIPs/tree/master/CIP-0164). CIP-0164 specifies the timing formula: `A certificate may only be included if RB' is at least 3×Lhdr+Lvote+Ldiff slots after RB` [in the chain inclusion section](https://github.com/cardano-foundation/CIPs/tree/master/CIP-0164#step-5-chain-inclusion). In the [feasible protocol parameters](https://github.com/cardano-foundation/CIPs/tree/master/CIP-0164#feasible-protocol-parameters) section, the CIP specifies an EB cooldown of 14 slots (meaning the next 13 slots after the announcing RB are too early to include that EB's certificate): `Total certificate inclusion delay:3×Lhdr+Lvote+Ldiff=3+4+7=14slots`.

With an RB production probability of 0.05 per slot, the probability of an EB surviving the cooldown is the probability that no RB is produced in the 13 slots following the RB that announced it:

`0.95^13 = ~51.33%`

That means there's a ~51.33% chance of an EB surviving the cooldown period, meaning, statistically, ~48.67% of blocks can be expected to be transaction-carrying RBs.

## Motivation: Why is this CIP necessary?

Some transactions lose value when delayed, but users currently have no protocol-level way to signal that urgency.

Linear Leios introduces a new block type: the Endorser Block. Vanilla linear Leios uses this additional path only when traffic exceeds Ranking Block capacity. This proposal instead routes standard transactions through Endorser Blocks at every load. Endorser Blocks are slightly slower than Ranking Blocks, so latency variability increases. An urgency signal offsets this cost: it lets nodes allocate block space to serve users' intents.

While linear Leios significantly enhances throughput, Praos block (AKA Ranking Block) space will remain scarce. The SundaeSwap launch resulted in saturation of Praos blocks, so a similar event may result in saturation of RBs, so a motivating historical scenario has already occurred.

From CPS-0031:

> During periods of congestion, high-urgency transactions lose value when they cannot obtain timely inclusion. A protocol-recognised urgency signal could help preserve more transaction value during congestion, especially for transactions whose value is highly delay-sensitive.

> Candidate solutions should be evaluated by how they handle prioritising high-urgency transactions, and by how they affect ordinary and low-urgency users during sustained congestion.

<!-- PORTABILITY: once CPS-0031 (PR #1194) merges, repoint this at the repo-relative ../CPS-0031 -->

See [CPS-0031](https://github.com/cardano-foundation/CIPs/pull/1194) for more information.

We initially planned a mechanism based on full tiered pricing, then set it aside in favour of the two-lane design specified here. The Rationale section [Why not full tiered pricing?](#why-not-full-tiered-pricing) gives the comparison.

## Specification

The mechanism at a glance, with a legend below. The EB announcement gate is drawn in its own figure in the section that specifies it.

```mermaid
flowchart LR
    TX["Transaction:<br/>lane choice + fee"] --> ADM{"Admission:<br/>fee covers the<br/>current standard quote?"}
    ADM -- "no: BidBelowQuote" --> REJ["Rejected"]
    ADM -- "yes" --> Q
    subgraph MP["Mempool"]
        Q["Canonical FIFO queue"]
        UV["Urgent view:<br/>indices into the queue"]
    end
    Q -- "evicted if no permitted<br/>lane quote is covered;<br/>wallet resubmits" --> EV["Evicted"]
    UV --> RULE["Ledger rule:<br/>every RB transaction<br/>pays the urgent quote"]
    RULE --> RB["Ranking Block"]
    Q -- "FIFO, gated by the<br/>announcement rule<br/>(threshold section)" --> EB["Endorser Block"]
    RB --> CTRL["Per-lane EIP-1559 controller:<br/>lane utilisation vs target;<br/>each lane's quote<br/>updated independently"]
    EB --> CTRL
    CTRL -.-> ADM
    classDef enforced stroke-width:3px,font-weight:bold;
    classDef policy stroke-dasharray:5 5;
    class RULE,CTRL enforced;
    class ADM,REJ,MP,Q,UV,EV policy;
```

```mermaid
%%{init: {"themeVariables": {"fontSize": "11px"}, "flowchart": {"nodeSpacing": 15, "rankSpacing": 15, "padding": 4}}}%%
flowchart LR
    subgraph LEG["Legend"]
        direction LR
        LG2["Ledger-enforced rule"] ~~~ LG3["Node policy"] ~~~ LG4{"Decision"}
        LA1(("·")) -- "transaction path" --> LA2(("·"))
        LB1(("·")) -. "quote feedback" .-> LB2(("·"))
    end
    classDef enforced stroke-width:3px,font-weight:bold;
    classDef policy stroke-dasharray:5 5;
    class LG2 enforced;
    class LG3 policy;
```

This CIP introduces a transaction-level urgency signal with two lanes: standard and urgent. Both lanes are dynamically priced, each with its own fee quote controlled by its own EIP-1559 controller. Urgent transactions are eligible for inclusion in both Ranking Blocks and Endorser Blocks. Standard transactions are eligible only for Endorser Blocks. The ledger enforces that Ranking Blocks contain only urgent-paying transactions.

We specify that Ranking Blocks can contain only transactions whose on-ledger fee covers the urgent quote. A block that breaks the rule is invalid, so a producer cannot substitute a transaction admitted below that quote. The premium goes to the fee pot, like the rest of the fee, not to the producer. This rule does not by itself prevent off-chain side payments or other producer manipulation. Those remain part of the Incentives analysis. The rule does remove a key bribery incentive: a producer cannot include a standard-paying transaction in an RB at any price.

We also specify a modification that corrects a problem at moderate load, when RB fill sits between the fill target (0.5 by default) and the RB maximum. Under the modification, a certificate for a non-empty EB can enter the chain in only two cases: the EB's payload reaches the threshold described below, or, as an age-gated escape, at least K Ranking Blocks have been produced since an EB certificate last entered the chain. The modification defends against the following case. At this load, a steady flow mixes some standard transactions with urgent transactions. Without the modification, a producer announces an EB at every opportunity, so RBs frequently carry EB certificates. The outcome is self-sabotaging. Standard transactions wait longer, because a non-full RB cannot carry them. Urgent transactions also wait longer, because certificate-carrying RBs exclude them.

<details>
<summary>Show glossary of terms</summary>

**Transactions and reservation**

- **Standard transaction:** A transaction that explicitly selects the standard lane.
- **Urgent transaction:** A transaction that selects the urgent lane, explicitly or by default. The selection asks nodes to include the transaction before standard transactions, where possible and affordable.
- **Reserved:** An urgent-lane mechanism that reserves RB block space for urgent transactions. The ledger enforces the reservation.

**Lanes and routing**

- **Standard lane:** A pathway for transactions that do not pay the urgent fee.
- **Urgent lane:** A pathway for transactions that pay the urgent fee.
- **Lane choice (the user-side decision):** The choice of lane, made by the constructor of a transaction.

**Pricing primitives**

- **Pricing coefficient:** The value that multiplies the ordinary minimum fee to produce the quote. Also called *tier coefficient*.
- **Quote:** The pricing coefficient multiplied by the ordinary minimum fee. In effect, a snapshot of the dynamic fee for a given transaction.
- **Urgent premium:** The difference between the urgent lane quote and the standard lane quote.
- **Absolute coefficient floor:** The minimum allowed lane pricing coefficient, set to `1.0`: no quote can fall below the ordinary Cardano minimum fee.
- **Fixed (pricing):** Basic Cardano fee, as today.
- **Dynamic (pricing):** EIP-1559 style dynamic fee.
- **EIP-1559 (controller):** The feedback mechanism that adjusts a lane's pricing coefficient after each block: up when utilisation is above target, down when below, by a bounded step.
- **Max-change denominator (D):** The scale in the controller update. Before the coefficient floor, the largest downward step is `1/D`. The largest upward step is `(1 - targetUtilisation) / (targetUtilisation × D)`. At target 0.5 these are equal, so the price rises and falls at the same maximum rate. Below 0.5 the price can rise faster than it falls. Above 0.5 it rises more slowly.
- **Signal window:** The number of recent blocks over which the controller measures utilisation, so a single unusual block cannot swing the price.
- **Target utilisation:** The block fill level the controller steers towards (0.5 for the urgent controller and 0.75 for the standard controller in the default configuration). Utilisation above the target raises the price. Utilisation below it lowers the price.
- **Quote movement:** The difference between the quote at submission time and the quote at inclusion time.

**User-side fee fields**

- **Posted fee:** The amount attached to the transaction at submission, in the ordinary `txfee` field. The ledger charges all of it at inclusion; the lane quote is only the minimum it must cover. Any amount above the current quote buffers against quote movement. If a lane's quote exceeds it, the transaction cannot be included through that lane.

**Value / actors**

- **Urgency:** The rate at which the value of a transaction decays.
- **Urgent demand class:** The fastest-decaying demand class in the model. It is independent of the lane a transaction selects.
- **Retained value metric:** The numerator is the sum of modelled delay-discounted gross transaction value remaining at inclusion, before fees. It is not the simulator's fee-subtracted utility measure, and it is not an observed economic quantity. Unless a table states a different denominator, a retained-value ratio is `retained / (retained + lost)`. The ratio excludes value still unresolved at the simulation horizon.
</details>

<br>

### The recommended construction

The recommended operating configuration in one place. Each component is specified in detail in the sections that follow. [Initial compatibility settings](#initial-compatibility-settings) describes the launch configuration, and [Controller updates and signals](#controller-updates-and-signals) defines the pricing controllers.

| Component | Specification |
|---|---|
| Lanes | Two: standard and urgent |
| Ranking Blocks | Urgent-only at all loads (ledger-enforced). FIFO selection over the urgent view |
| Endorser Blocks | Open to both lanes. FIFO selection over the canonical queue |
| EB announcement threshold | Let `thresholdFraction = max(1 - urgentTargetUtilisation, 1/2)`. Unless the age escape applies, a non-empty certified EB qualifies when any one of its serialised transaction size, its reference-script size, or either component of its execution-unit budget reaches that fraction of the corresponding RB limit. The default fraction is 1/2 (45,056 B for the simulated transaction-size component) |
| EB announcement age escape | A certificate for a non-empty EB below the threshold can enter an RB once at least K = 10 Ranking Blocks have been produced since the last certified EB |
| Fee semantics | Per-lane EIP-1559: each lane's quote is its pricing coefficient × the ordinary min fee |
| Posted-fee basis | For an urgent transaction, a wallet may cover both inclusion paths by posting max(standard quote, urgent quote), and pays that amount whichever path includes it. Temporary quote crossings are permitted and do not alter either controller |
| Fee check at inclusion | The posted fee must cover the urgent quote in an RB and the standard quote in an EB |
| Admission, revalidation, and selection (node policy) | Admission requires the posted fee to cover the current standard quote for either lane, with no mandatory headroom for future price increases. Fee revalidation retains a transaction while its posted fee covers a current quote for a permitted inclusion path. Prudent EB selection takes a transaction only if the posted fee covers the standard quote one further standard-lane step ahead. RB selection needs only the current urgent quote, since inclusion is immediate |
| Settlement | Inclusion charges the whole posted fee, and all of it goes to the fee pot. A posted fee below the applicable quote is invalid |
| Standard controller | Target utilisation 0.75, max-change denominator 16, capacity-weighted utilisation over a window of the 10 most recent processed blocks, initial coefficient 1.0 |
| Urgent controller | Target utilisation 0.5, max-change denominator 16, reservation utilisation over a 5-sample window, initial coefficient 1.0 |
| Floors | Absolute coefficient floor 1.0 (no quote below the ordinary min fee). No cross-lane multiplier floor |
| Enforcement boundary | Ledger rules enforce RB lane eligibility, inclusion-point fee validity, settlement, and the deterministic per-lane quote update. The EB threshold and the age escape are ledger rules checked at certificate inclusion, specified in the Endorser Block announcement threshold section. Wallet choice, the urgent queue view, FIFO construction, admission fee checks, revalidation, eviction, and producer headroom are node policy |

The simulator configuration for this construction is [`recommended.json`](https://github.com/input-output-hk/tiered-pricing/blob/d64c46450b64459485136d2f557087d46213f044/abstract-sim-hs/config/variants/cip-0200-evidence/recommended.json) in the tiered-pricing repository. Its embedded load is only the simulator's default workload, and experiment manifests override it. It is not part of the mechanism recommendation. The simulator differs from this specification in two ways. It implements only the byte component of the multidimensional EB threshold specified above. It fixes the threshold-or-age qualification at announcement rather than at certificate inclusion ([EB threshold and age escape](#eb-threshold-and-age-escape)).

The parameter values, the grid points tested, and the loads at which each was stressed are tabulated in [Parameter calibration and tested ranges](#parameter-calibration-and-tested-ranges).

### Initial compatibility settings

The initial rollout uses the following settings before adopting the recommended operating targets above:

- **Purpose:** Keep both lane quotes at the ordinary minimum fee during the initial rollout.
- **Launch settings:** Both pricing coefficients start at `1.0`, and both `urgentTargetUtilisation` and `standardTargetUtilisation` start at `1.0`.
- **Fee behaviour:** Utilisation cannot exceed `1.0`, so neither controller can increase its coefficient at these targets. The coefficient floor prevents a decrease below `1.0`, keeping both lane quotes at the ordinary minimum fee.
- **Gradual activation:** Governance may enable dynamic pricing independently for each lane by lowering its target utilisation. The recommended operating targets are `0.5` for urgent and `0.75` for standard; either lane can retain its initial settings while the other is enabled.

### Controller updates and signals

The design uses two independent pricing controllers, one for each lane:

- the **urgent controller** sets the urgent-lane pricing coefficient;
- the **standard controller** sets the standard-lane pricing coefficient.

A pricing controller is a feedback mechanism. It observes recent utilisation of its lane and adjusts that lane's pricing coefficient. Utilisation above the target raises the coefficient; utilisation below the target reduces it. The lane's quote is obtained by applying its current coefficient to the ordinary minimum fee.

The two controllers use the same update rule and the same recommended `D` value. They differ in their recommended target utilisation and, more importantly, in how they calculate utilisation:

| Controller | Target utilisation | Initial `coeff` | Utilisation signal | Window |
|---|---:|---:|---|---:|
| Urgent | `0.5` | `1.0` | Urgent usage measured against RB reservation capacity | **5 payload samples** |
| Standard | `0.75` | `1.0` | Standard usage measured against the combined capacity of recent blocks | **10 processed-block summaries** |

The urgent window of **5 samples** balances responsiveness and quote stability; see [Parameter calibration and tested ranges](#parameter-calibration-and-tested-ranges) for the supporting evidence.

The standard window of **10 processed-block summaries** balances smoothing against responsiveness to demand surges; see [Signal windows](#signal-windows) for the selection evidence.

The windows serve different purposes: the standard window supports service during demand surges, and the urgent window stabilises quotes. See [Signal windows](#signal-windows) for the supporting evidence.

See [Parameter calibration and tested ranges](#parameter-calibration-and-tested-ranges) and [Standard-lane target](#standard-lane-target) for the evidence behind the recommended `D = 16` and standard-lane target of `0.75`.

#### Shared update rule

Both controllers are evaluated independently once per slot in which a block is produced. Each applies the same update rule to its own utilisation signal:

$$ \mathrm{coeff}' = \max\left( 1.0,\; \mathrm{coeff} \times \max\left( 0,\; 1+ \frac{\mathrm{utilisation}-\mathrm{target}} {\mathrm{target}\times D} \right) \right) $$

Before applying the rule, the controller clamps `utilisation` to `[0, 1]`. The outer `max` prevents the coefficient from falling below `1.0`, so a lane's quote cannot fall below the ordinary minimum fee.

The recommended shared parameters are:

| Parameter | Recommended value | Effect |
|---|---:|---|
| `target` | `0.5` urgent, `0.75` standard | Utilisation above the lane's target raises the coefficient; utilisation below it lowers the coefficient |
| `D` | `16` | Bounds the size of each coefficient update |
| Absolute coefficient floor | `1.0` | Prevents a quote from falling below the ordinary minimum fee |

With `D = 16`, a single update changes a coefficient by no more than `±6.25%`. At the urgent target of `0.5` the largest step is `6.25%` in both directions. At the standard target of `0.75` the largest upward step is `2.08%`, while the largest downward step remains `6.25%`.

This section states the update rule in real-number form for readability. On-chain, a coefficient is stored as the fixed-point `uint` described in [Transaction representation](#transaction-representation) and [Ledger Rule Changes](#ledger-rule-changes). The update is computed by substituting `10^tierDec` for `1.0` and truncating the result after scaling. The coefficient update truncates, but the separate `minfeeAt` conversion from a coefficient to a lovelace amount rounds up (see [Ledger Rule Changes](#ledger-rule-changes)).

#### When block activity enters the signals

A block-production event contributes utilisation information only when transaction payload is applied:

| Block-production event | Transaction payload applied? | Contributes utilisation? |
|---|---|---|
| Non-certificate Ranking Block | Yes — RB payload | Yes |
| Certificate-carrying Ranking Block | No — payload-free | No |
| Endorser Block announcement | No — announcement only | No |
| Certified Endorser Block | Yes — EB payload | Yes |

Each transaction payload therefore enters the controller signals exactly once:

- an RB payload when its non-certificate Ranking Block is produced;
- an EB payload when its Endorser Block is certified.

An EB announcement is not a controller event and gets no window entry. An announcement is a claim in an RB header, and no ledger rule can check that a real, available EB stands behind it. If announcements counted, a producer can move the standard quote with cost-free fake announcements. The standard window's entries are therefore processed blocks only: non-certificate Ranking Blocks, certificate-carrying Ranking Blocks, and certified Endorser Blocks.

Both controllers observe the same payload-application events, but they calculate different utilisation values from them.

#### Urgent controller: 5-sample reservation-utilisation window

The urgent controller measures urgent demand against the scarce capacity available for urgent service. Its window contains the **five most recent payload samples**, not necessarily the five most recent slots or block-production events.

For each sample:

1. Measure urgent-lane usage in bytes and execution units.
2. Compare that usage with the urgent reservation capacity of a Ranking Block.
3. Cap the measured usage at that reservation capacity.
4. Compute utilisation separately for bytes and execution units.
5. Use the larger of the two results.

A certified EB uses the same RB reservation capacity as its denominator, rather than the EB's much larger capacity. The urgent signal therefore asks how many Ranking Blocks' worth of urgent traffic the payload carried; it does not measure how full the Endorser Block was.

Across the five-sample window:

$$ \mathrm{urgentUtilisation} = \max\left( \frac{\sum \mathrm{urgentBytes}}      {\sum \mathrm{RBReservationBytes}}, \; \frac{\sum \mathrm{urgentExUnits}}      {\sum \mathrm{RBReservationExUnits}} \right) $$

Each sample's urgent usage is capped at the corresponding RB reservation capacity before being added to the numerator.

#### Standard controller: 10-block capacity-weighted window

The standard controller measures standard-lane usage against the combined capacity represented by the **ten most recent processed-block summaries** (non-certificate RBs, certificate-carrying RBs, and certified EBs, with no entry for announcements, as specified above).

Across the window:

1. Sum standard-lane usage.
2. Sum the corresponding block capacities.
3. Divide total usage by total capacity.
4. Compute the ratio separately for bytes and execution units.
5. Use the larger ratio.

The resulting signal is:

$$ \mathrm{standardUtilisation} = \max\left( \frac{\sum \mathrm{standardBytes}}      {\sum \mathrm{blockCapacityBytes}}, \; \frac{\sum \mathrm{standardExUnits}}      {\sum \mathrm{blockCapacityExUnits}} \right) $$

The window entries contribute as follows:

- certificate-carrying RBs occupy a window position but contribute neither usage nor capacity;
- non-certificate RBs contribute their full capacity to the denominator, even when empty and even though standard transactions cannot occupy them;
- certified EBs contribute their EB capacity and the standard traffic they carry;
- EB announcements are not entries and do not occupy a position.

This is a capacity-weighted signal: each block affects the result in proportion to its capacity. At the capacities used in the experiments, a certified EB provides `12,000,000` bytes of capacity, compared with `90,112` bytes for a Ranking Block. A certified EB therefore carries approximately 133 times the byte weight of an RB, so the standard quote responds primarily to Endorser Block utilisation.

Using the Ranking Block's own capacity avoids an additional synthetic capacity parameter. See [Signal windows](#signal-windows) for the supporting experiment and its limitations.

See [Signal windows](#signal-windows) for the evidence behind the window length.

**The standard signal measures service, not demand.** Every non-certificate Ranking Block adds a full
block's capacity to the denominator while contributing structurally zero standard usage, so a stretch of
chain with few certified Endorser Blocks pins the standard coefficient to its floor — including when
standard transactions are piling up unserved precisely because no Endorser Block is being certified.

This is the price of the determinism argument in [Block validity](#block-validity): a backlog-sensitive
price would need consensus over what nodes are holding, and mempool depth is not on the chain.

The standard lane's relief is therefore temporal rather than economic, via the
[age escape](#endorser-block-announcement-threshold), which bounds *latency* at one certificate per `K`
Ranking Blocks but not queue *depth*.

Under sustained standard demand exceeding what one Endorser Block per `K` blocks can clear, the queue
grows without the price rising to shed it, so sizing `K` is a liveness question and not only a latency
one.


### Mempool

Our urgency signaling design includes changes to the consensus protocol, the Leios protocol specifically. 
For this reason, we [specified](https://github.com/IntersectMBO/ouroboros-consensus/compare/polina/mempool-spec?expand=1) three mempool variants in Agda:
- the **Praos mempool** (`Mempool.lagda.md`);
- the **baseline Leios mempool**;
- the **Leios mempool with urgency signaling**.

In all three specifications, the mempool imposes the same constraints on the block as enforced 
at the time of block validation for inclusion in the chain,
e.g. block size limits, the constraint that an RB has either transactions or an 
EB certificate and never both, etc. 
The Praos specification is based on the current mempool design directly. 

#### Leios Mempool Specifications 

The Leios mempool (`MempoolLeios.lagda.md`) design features two distinct types of blocks (RB and EB), and 
an extra stored ledger state `ebLedger`. This ledger state 
variable is `Nothing` whenever *no EB* has been sent across the network for inclusion in a future RB, and is set to 
the ledger state updated with `heldEB` when that EB arrives across the network. All transactions in the mempool 
are applied to/validated against `ebLedger` (if non-`Nothing`), and the resulting updated ledger state is stored 
in `updatedLedger`.

For *non-epoch boundary blocks*, the ledger state can be updated in O(1) in some cases. Specifically, when an RB 
arrives containing a certificate for the `heldEB` block, the `ebLedger` becomes the new ledger state at the tip
with only some minor additional block-level bookkeeping. For epoch boundary blocks, a full ledger state recomputation 
for the incoming RB/EB must be performed. The function generating blocks from mempool content, `forgeBlock`, 
returns a pair `(RB, Maybe EB)`. The `RB` is sent across the network to be added to nodes' chain tips, whereas 
`EB` is sent across the network to be added to the nodes' mempools' `heldEB` variable. 

#### Urgency Signaling Mempool Specifications

The urgency signaling mempool design, specified in `MempoolLeiosPricing.lagda.md`,
features two distinct ledger states in place of `updatedLedger`: 

- **`urgentUpdatedLedger`**: the result of applying every transaction in `urgentTxs` to:
  - `ebLedger`, when a valid EB has arrived; or
  - `ledger`, otherwise.

  The `urgentTxs` queue contains transactions that specify the urgent tier.
- **`standardUpdatedLedger`**: the result of applying every transaction in `standardTxs` on top of `urgentUpdatedLedger`.

The `standardTxs` queue contains transactions that specify the standard tier, and the
`urgentTxs` queue contains transactions that specify the urgent tier.

The mempool is able to request transactions of a specific tier from its peers. 
It first requests the urgent tier transactions, 
and only when none are available, requests standard transactions. 

**The lane field in the transaction envelope.**
Tier-selective fetch requires a node to know a transaction's tier *before* it downloads the body, so the
`tier_no` component of `tx_tier` is repeated in the transaction envelope used by the diffusion layer,
alongside the identifier a peer offers. 

The envelope copy is **not authenticated**: it is outside the transaction body and therefore outside the
signature. A peer may advertise a standard transaction as urgent and, on a node that acts on the claim
without checking, obtain fetch precedence inconsistent with its declared tier. The envelope copy is therefore an
optimisation hint only, and the following are required of any implementation:

- a node MUST compare the envelope's `tier_no` against the body's tier after download, applying the
  default urgent tier if `tx_tier` is omitted, and MUST treat the body as authoritative for every
  subsequent decision — queue placement, fee validation, and block selection;
- a mismatch MUST be attributed to the peer that supplied it, and repeated mismatches from one peer MUST
  reduce that peer's fetch precedence and eventually disconnect it;
- fetch precedence granted on an unverified envelope claim MUST be bounded independently per peer, so that
  mislabelling cannot be amplified into a share of a node's bandwidth larger than the peer would otherwise
  receive.

This is enforced by the mempool when fetching transactions, and not enforced at the time of block application.

#### Safe Reordering of Urgent Transactions 

The mempool designed to support urgency signaling in Leios requires urgent transactions to be placed ahead 
of standard ones, out of FIFO queue order. 
That is, an incoming urgent transaction enters the queue after all `urgentTxs` and in front of `standardTxs`.
The mempool update cost for each urgent transaction is proportional to the number of standard transactions 
that need to be revalidated against the new `urgentUpdatedLedger`.

To address this inefficiency, we have proved, for the Dijkstra ledger rules
([formal-ledger-specifications PR #1351](https://github.com/IntersectMBO/formal-ledger-specifications/pull/1351):
`CheckedInsertion.lagda.md`, with all results and assumptions summarised in `ReorderingOverview.md`),
that an urgent transaction meeting the conditions below can be inserted in front of the standard
queue without revalidating that queue. Here a *transaction* is a whole Dijkstra batch, that is, a
top-level transaction together with its subtransactions, and every footprint and condition below
is taken over the whole batch. The result (`reorder-urgent-≈` in the proof) is:

> **Urgent Transaction Line Skip Theorem.** Let `Γ : LedgerEnv` and `s : LedgerState`, where `s` is *normalized*: its governance
> state holds no votes by unregistered DReps (every `LEDGER` step preserves this, and every
> phase-2-valid one re-establishes it).
> Let `urgentTxs` and `standardTxs` be lists of top-level transactions and `tx` a top-level transaction.
> Suppose that, in `Γ`, applying `urgentTxs` to `s` reaches `s₀`, and applying `standardTxs` to `s₀`
> reaches `s₁`. Suppose `Cpri` holds for `tx`: `tx` is valid at `s₀`; `tx` is valid at `s₁`, reaching
> `s₂`; and `tx` is compatible (`QueueCompat`) with every transaction in `standardTxs`. Suppose finally
> that `Cstd(standardTxs)` holds.
> Then `urgentTxs ++ (tx :: standardTxs)` is applicable from `s`, and the state it reaches is
> equivalent to `s₂` (equal up to extensional equality of its maps and sets).

The proof is machine-checked in Agda, and built on top of four standard
but technical postulates about Cardano's ledger.

The two `tx` validations in the hypotheses are the mempool's two checks: at the insertion point
(the back of `urgentTxs`), and at the back of the standard queue. The state reached by the first
becomes the new `urgentUpdatedLedger`, and `s₂` is the state the second one already computed, which
becomes the new `standardUpdatedLedger`.

`Cpri` is the condition on the **incoming urgent transaction**:

1. it validates at its insertion point, the back of the urgent queue;
2. it validates at the back of the standard queue;
3. it is compatible with every transaction in `standardTxs`: its footprint conflicts with none of
   them (`QueueCompat` in the proof; the conflicts are listed below).

`Cstd` is an invariant condition on the transactions (and their
subtransactions)
in the **standard queue**: they must not contain any non-commuting
governance actions (i.e. governance **action proposals** and DRep
**(de)registrations**, `GovDomStable` in the proof).

Conflict detection appears in `Cpri` only, i.e. between an incoming urgent
transaction and the standard transactions already queued, in front of which it may
cut only if no conflict is detected. Other pairs (standard vs standard, urgent vs
urgent, or incoming standard vs queued urgent) need no conflict check: each
transaction is validated at the position where it is applied.

These are the conflicts condition 3 checks for, against the transactions in `standardTxs`:

- the urgent transaction **spends, or offers as collateral**, an input that some standard transaction
  **reads without consuming**: a reference input; a collateral
  input it does not also spend (for a phase-2-valid transaction); a regular input it does not also use
  as collateral (for a phase-2-invalid transaction);
- overlapping **certificate credentials**;
- overlapping **account footprints** (CIP-159): one transaction withdraws from, or direct-deposits
  into, an account that the other withdraws from or asserts a balance interval on (including
  top-level starting balance intervals); or either transaction's withdrawals, direct deposits or
  balance intervals touch an account that the other has a certificate for. Two direct deposits into
  the same account do not conflict;
- overlapping **governance vote targets** (same action and voter);
- the urgent transaction **deregisters a DRep that some standard transaction votes with, or delegates
  to**. A deregistration triggers a re-filter of recorded votes, dropping those cast by DReps that are
  no longer registered. It also removes the vote delegations to that DRep, and it invalidates any
  later delegation to it, since delegating requires the delegatee to be registered;
- some standard transaction has a **certificate for an account** that a proposal of the urgent
  transaction requires to be registered: the proposal's return account, or a treasury-withdrawal
  target;
- the urgent transaction **registers a CC hot key** while some standard transaction casts a CC vote,
  or **casts a CC vote** while some standard transaction registers a CC hot key.

No check is needed for a pool registration reusing a VRF or BLS key already taken by a standard
transaction: the validation at the back of the standard queue rejects it.

Governance placement follows from the DRep-deregistration class, and is worth stating as a table,
because the four kinds of governance content behave differently:

| content | effect on state the other lane reads | urgent | standard |
| --- | --- | --- | --- |
| votes | neither domain changes | yes | yes, gated pairwise on `(action, voter)` |
| proposals | `dom govSt` grows | yes | **no** |
| DRep registration | `dom dreps` grows | yes | **no** |
| DRep deregistration | `dom dreps` shrinks | yes, gated by the class above (votes *and* delegations) | **no** |

Governance-proposing transactions must be allowed in exactly one lane to ensure commutativity.
In order for governance actions to not be censored during a Praos fallback, we
chose the urgent lane to be where they are admissible, and they
pay the urgency price when included in an RB.
However, these governance-proposing or DRep-(de)registration constraints are entirely
mempool/node policy (required to enable
safe, predictable reordering behaviour), and are not enforced at the ledger level.

To maintain a better than linear (in the size of the `standardTxs` queue) time
for including incoming urgent transactions ahead of standard ones, we adopt the following strategy,
whose safety is assured by the Urgent Transaction Line Skip Theorem above:

- An incoming urgent transaction `tx` is validated twice: once at the back of
  the standard queue, and once at its insertion point.
- `tx` is then checked for the conflicts listed above against
  the `standardTxs` queue.
- If all checks pass, it is added to the `urgentTxs` queue, and discarded otherwise.

The lookups use one counted multiset (a map from key to occurrence count) per conflict source, maintained
alongside the standard queue:

- non-consumption reads, keyed by `TxIn`;
- keyed by `Credential`: certificate credentials, withdrawal accounts, direct-deposit accounts,
  balance-interval accounts, the DRep credentials the queue votes with, and the DRep credentials it
  delegates to;
- vote targets, keyed by `(GovActionId, Voter)`;
- two counters: of standard transactions that cast CC votes, and of those that register CC hot keys.

The accounts an urgent transaction's proposals require are checked against the certificate-credential
multiset, so they need no index of their own. Disjointness from these unions indicates a lack of
conflict, so admission costs `O(|footprint of the incoming transaction|)` lookups. Counts are incremented at standard admission,
decremented when a single transaction leaves, and rebuilt for free during events that already reapply the
whole queue. There may be some over-approximation in this strategy; however, users of the same Voter 
ID or credential are likely the same user, and therefore it is not necessary to provide 
a scheme for users to undercut their own actions. Governance proposals form a kind of linked list in the 
order of appearance, and hence can never be reordered.

##### Alternative: a lazy inclusion buffer for non-commuting transactions

An alternative to discarding a conflicting urgent transaction is to hold it. Besides `urgentTxs` and
`standardTxs`, the mempool keeps a third list, `lazyTxs`, for incoming urgent transactions that fail the
conflict check above. A `lazyTxs` entry is applied against the ledger state of the currently selected
chain — before any mempool transaction — and the buffer behaves as an ordinary FIFO queue on top of it.

`lazyTxs` is flushed on every new chain selection: its contents are appended to `urgentTxs` and the whole
queue revalidated, as it already is whenever a new block arrives (see
[Capacity, eviction, and DoS](#capacity-eviction-and-dos)). Basing the buffer on the chain-selected state
is what makes the flush cheap to reason about — once a new chain is selected, no existing guarantee about
which queued transactions survive revalidation holds anyway. Diffusion is unchanged.

**Evaluation against the discard mechanism above.**

- *Behaviour change.* Discarding relies on the commutativity result
  ([PR #1351](https://github.com/IntersectMBO/formal-ledger-specifications/pull/1351)). Conflict-freedom
  is the theorem's hypothesis, and the buffer bypasses it, admitting conflicting transactions and
  re-establishing validity by revalidating the whole queue. Flushed entries of incoming urgent 
  txs land ahead of the standard queue, so where one consumes an input a
  standard transaction reads without consuming, that standard transaction is evicted contrary to the intent of 
  this CIP.
- *Loss of transactions.* Discarding forces the submitter to notice and resubmit; the buffer holds the
  transaction, so one that conflicted only transiently gets a chance at inclusion without user action.
- *Latency.* A buffered transaction cannot be selected into an RB or EB until the next chain-selection
  event flushes it, trading the discard mechanism's immediate accept/reject for a wait of up to one block.
- *State and complexity.* A third piece of mempool state, needing its own capacity and eviction policy —
  otherwise an uncapped surface for filling with non-commuting transactions. Buffering cannot be used to
  avoid conflict detection either: the check is what decides buffer-versus-queue in the first place.
- *Cost.* Under an unconditional flush the merge is nearly free — the queue is revalidated at a
  chain-selection boundary regardless, so the flush adds no extra pass, only a longer one. Under the
  conditional flush the first bullet requires, most of that saving goes: the conflict check must run
  again for every buffered entry at every chain selection, rather than once at admission.

Note that while the queue structure in the 
specification is made up of two lists, it can also be expressed via a view (as discussed next).

#### Queue structure

RB construction must identify the urgent transactions in the mempool without a scan of the whole queue. The queue structure therefore remains as it is today, but with an additional component: a view of urgent transaction indices (the indices point at the main queue). RB construction consults this view, selecting transactions whose posted fee covers the current urgent quote.

EB construction operates the same way block construction operates on Cardano today: the node consults the canonical queue in FIFO order. A change in fee eligibility leaves a retained transaction's declared tier and FIFO position unchanged.

Mempool structure remains node policy, so the ledger does not enforce it.

#### Revalidation and stale fees

##### Key points

* A transaction whose offered fee no longer covers any permitted inclusion path should be evicted so as to not take up space in the mempool
* Admission checks current fee requirements without mandatory headroom for future price increases
* Submitters may add extra headroom to decrease the likelihood of eviction

##### Explanation

A dynamic quote can rise after admission. A posted fee that covered the quote at submission can then fall short when the transaction is selected. We handle this with three layers of node policy, ordered by when each acts.

The two controllers are independent, so the standard quote can temporarily rise above the urgent quote. This is a permitted controller state, not a reason to impose a cross-lane multiplier floor. To cover both paths, a wallet may set an urgent transaction's posted fee to at least `max(standard quote, urgent quote)`. It pays that fee in full whichever block includes it. Only the minimum it must cover is inclusion-point-specific: the urgent quote in an RB and the standard quote in an EB.

A possible alternative is a 1× cross-lane clamp, which enforces `urgent quote ≥ standard quote`: it raises the urgent quote whenever the lanes invert. We do not adopt it because it couples the controllers and can raise the RB price when urgent-lane utilisation does not justify it. A wallet can instead cover both inclusion paths by choosing the larger quote. This does not change either controller or the inclusion-point-specific minimum.

At admission, the posted fee is checked against the current standard quote, for either transaction lane:

$$ \mathrm{postedFee} \ge \mathrm{quote}_{\mathrm{standard}} $$

Submitters may provide additional headroom to reduce the risk of becoming underfunded while queued. For example, if the standard quote rises above an urgent transaction's posted fee, that transaction no longer covers the fee for EB inclusion (see the fee-sufficiency rule in [Ledger Rule Changes](#ledger-rule-changes)). It can remain queued for RB inclusion if it still covers the urgent quote. Optional headroom can protect against bounded quote increases.

For optional wallet headroom and EB producer selection, the largest single-update rise can be calculated as follows.

If lane $l$ has a controller:

$$ \mathrm{stepBound}_{l} = \frac{1-\mathrm{targetUtilisation}_{l}}{\mathrm{targetUtilisation}_{l} \times D} $$

Otherwise:

$$ \mathrm{stepBound}_{l} = 0 $$

The stepBound above is the largest single-update rise the update rule permits. A wallet may use it to choose a buffer against future quote increases; it is not an admission requirement. At the recommended operating targets and D = 16, one step is 6.25% of the urgent quote (target 0.5) and 2.08% of the standard quote (target 0.75).

At selection into an EB, a producer takes only transactions that cover the standard quote through the one further price update that can fire before the certification check. This guarantees that a certified EB cannot fail fee validation. The producer re-checks against current prices because prices can rise while a transaction queues. This extra step applies only to EBs. RB inclusion is immediate: no price update can fire between selection and inclusion, so RB selection checks the current urgent quote alone.

An admitted urgent transaction whose posted fee does not cover the urgent quote remains queued for EB selection if it covers the standard quote. The node evicts a transaction on fee grounds when its posted fee covers no permitted inclusion path: neither current quote for an urgent transaction, or the standard quote for a standard transaction.

The ledger enforces none of this, since mempool state is not observable on-chain.

#### Dependencies and conflicts

An urgent transaction may be in conflict with transactions in the standard queue.
Conflict may be detected at the time a transaction `tx` is Phase-1 validated both at the end 
of the urgent 
queue and the end of the standard queue (and one of those validations fails), as well as when additional conflict 
checks are performed. 
Then, `tx` will not be 
admitted to the mempool because doing so requires evicting one or more standard transactions from the 
standard queue (or, potentially,
changes the result of their application), 
which is outside the scope of the kind of urgency signaling this CIP is designed to enable. 
A common cause of such conflict is that `tx` is spending the same UTxO entry as some transaction in the 
standard queue. Additional conflicts requiring rejection of an incoming urgent transaction may arise,
see [Safe Reordering of Urgent Transactions](#safe-reordering-of-urgent-transactions).

#### Capacity, eviction, and DoS

Urgent transactions get at least an RB's worth of space and ExUnits allocated to them in the 
mempool, and may be admitted to an EB when that space is full. The eviction process for 
transactions that become Phase-1 invalid for all permitted inclusion paths remains the same as in prior eras. That is,
when a new block arrives, the entire mempool is revalidated (kicking out stale transactions, 
or ones whose inputs were spent, etc.). If the newly arrived block is an RB containing 
an EB certificate which (1) matches the one in the `heldEB` variable in the mempool, and (2) the RB 
is not an epoch boundary block, revalidation of the entire queue is not required. 
Otherwise, it is required.

### Ledger

Only transactions that pay a sufficient fee for the urgent lane can enter Ranking Blocks. To enforce this rule, we must make [ledger changes](https://github.com/IntersectMBO/formal-ledger-specifications/compare/polina/dynamic).

#### Transaction representation

The CDDL changes are as follows:

```
tier_no    = 0 / 1          ; 0 = urgent, 1 = standard
tx_tier    = [tier_no]

transaction_body = { ...
  , ? x     : tx_tier          ; claimed tier, defaults to urgent if omitted
  }
```

`x` is the first free transaction-body key in the era this CIP is deployed into. It is not
fixed here because this CIP does not name a target era.

If `tx_tier` is omitted, the transaction is treated as urgent, equivalent to specifying
`tx_tier = [0]`. Selecting the standard lane requires an explicit `tx_tier = [1]`.
Nodes and ledger validation apply this interpretation consistently.

A transaction body may optionally specify the `tier_no` which indicates whether it's an urgent or standard 
transaction. It carries no coefficient because the ledger computes the minimum from its own quote for the tier the transaction lands in. The transaction is rejected if that quote exceeds its `txfee`; otherwise the whole `txfee` is charged.

Tier coefficients operate on a fixed number of decimal places: a `rawCoeff`/`PolicyClause.coeff` value `c` always
represents the real coefficient `c / 10^tierDec`, where `tierDec` is a fixed constant. 

Wherever a coefficient meets a lovelace amount, the ledger computes

```
minfeeAt(c) = ⌈ (minfee × c) / 10^tierDec ⌉
```

**Rounding.** The single division rounds `minfee × c` **up**, so the ledger never 
collects less than the quote. At
  the floor `c = 10^tierDec` the division is exact, so `minfeeAt(10^tierDec) = minfee` and a standard
  lane at rest charges exactly today's minimum fee.


#### Ledger Rule Changes


We define a `PolicyClause` record, and an `SDPolicy` record containing the following variables:

```
record PolicyClause : Set where
  field
    coeff         : ℕ         -- fixed-decimal-point tier coefficient in force while this block was processed
    size          : ℕ         -- Σ txsize, this tier, this block
    refScriptSize : ℕ         -- Σ refScriptsSize, this tier, this block
    exUnits       : ExUnits   -- Σ totExUnits, this tier, this block
    capSize       : ℕ         -- byte capacity this sample is charged against, this tier
    capExUnits    : ExUnits   -- execution-unit capacity this sample is charged against, this tier

record SDPolicy : Set where
  field
    currentClause   : TierNo ⇀ PolicyClause
    diversityPolicy : TierNo ⇀ List PolicyClause
```

A `PolicyClause` records the lane space, reference script, and `ExUnit` usage for a single block, 
along with the allowed 
capacity and the lane coefficient recorded for that block. `refScriptSize` is carried for the
[Endorser Block announcement threshold](#endorser-block-announcement-threshold) only; neither
controller reads it.

**`size`** sums `txsize`, the serialised-transaction measure. `size` is strictly the sum of the
  transactions, without any additional data found in the encoding of the block that carries them.

**`refScriptSize`** sums `refScriptsSize`, which is reference **scripts only**. Datums are not
  included. Treatment of inline datums (i.e. not including a separate field for the aggregate of their 
  size in `PolicyClause`) is consistent with how the ledger itself budgets and bounds size and ExUnits 
  usage by transactions.

**`exUnits`** sums `totExUnits`, the execution-unit budgets **declared in the transaction's
  redeemers** — not the units a script actually consumes.

Per-tier attribution is by the tier the transaction claims (`tx_tier`, urgent if omitted), not by `adjusted_tier_no`, the tier it is included at. Every transaction in a block contributes to exactly one tier's clause.

`capSize` and `capExUnits` are set differently in the two lanes
([Controller updates and signals](#controller-updates-and-signals)):

- in the `urgent` clause they are always the RB limits `maxBlockBodySize` and `maxBlockExUnits` (the
  Agda ledger specification calls the first of these `maxBlockSize`),
  whatever block produced the sample. Urgent traffic carried by a certified EB is therefore recorded
  against an RB's capacity rather than the EB's, so the signal asks how many RBs' worth of urgent
  traffic the payload carried, not how full the block was.
- in the `standard` clause they are the producing block's own limits: the RB limits for a
  non-certificate RB, and `maxEBSize`/`maxEBExUnits` for a certified EB. A non-certificate RB stores its
  full capacity against a `size` of zero, since standard traffic cannot occupy an RB at all.

We use the `SDPolicy` fields in the following way:

  1. `currentClause : TierNo ⇀ PolicyClause` - the in-progress accumulation for the block currently 
  being processed: as each transaction in the block has its size, reference-script 
  size, and execution units added to `size`, `refScriptSize`, and `exUnits` fields of the 
  clause for its tier. The `coeff`, `capSize`, and `capExUnits` fields of a `currentClause` entry are 
  not meaningful until the block is finalized, at which point they are filled in from the block type 
  and the newly computed coefficient (see 
  [Additional post-transaction-application validation](#additional-post-transaction-application-validation))

  1. `diversityPolicy : TierNo ⇀ List PolicyClause` - a map assigning to each tier the list of that 
  tier's *finalized* policy clauses from the most recent processed blocks, most recent first, of 
  which at most `windowSize(t)` are stored (see [New PParams](#new-pparams)). 

There is a new state variable 

  ```
  policyState : SDPolicy
  ```

in the `UTxOState`. At mechanism activation
`diversityPolicy(t)` is seeded with a single initial coefficient
(`1.0 × 10^tierDec` urgent, `1.0 × 10^tierDec` standard, per
[The recommended construction](#the-recommended-construction)) and zero usage and capacity.

The urgent and standard controllers remain fully independent
as specified in 
[Controller updates and signals](#controller-updates-and-signals). In particular, `rawCoeff(urgent)` can 
be either larger, smaller or the same as `rawCoeff(standard)`.

In the rules below, `rawCoeff(t)` is read from `policyState` at the point of validation. It is not a
field of its own: it is derived, as the `coeff` of the head entry of `diversityPolicy(t)`. When
`rawCoeff(standard) = 10^tierDec`, `minfeeAt(rawCoeff(standard)) = minfee`, so the standard lane
requires no more than the ordinary minimum fee. If `tx` omits `tx_tier`, the rules below apply as
though `tx` had specified `tx_tier = [urgent]`.

Let `adjusted_tier_no` be `urgent` if `tx` was in an RB with a *transaction list*, 
and `standard` if `tx` was in an EB. Let `adjusted_tier_coeff` be `effectiveTierCoeff(adjusted_tier_no)`. 
The following are the key rule changes (to transaction application)
having to do with processing the *fee payment*:

  1. min-fee constraint (enough to cover the tier the transaction is actually *included at*, which may differ 
  from the tier it claimed when `rawCoeff(urgent)` and `rawCoeff(standard)` are inverted) : 
  `minfeeAt(adjusted_tier_coeff) ≤ txFee`; a transaction that fails this constraint is invalid for inclusion at 
  its adjusted tier
  1. `txfee` is sent to the fee pot

When **phase-2 validation fails** and collateral is collected instead of `txfee`, settlement follows the
same path.

The following changes to transaction application ensure correct tier specification 
with respect to `policyState`:

  1. The tier number in `tx_tier` must be either `urgent` or `standard`
  1. The tier number in `tx_tier` is `≤ adjusted_tier_no` 
  1. `policyState` is updated so that `currentClause`'s aggregated values 2-4 reflect `tx`, as described above

Rule 2 depends on the numeric encoding of the tier labels, so it is worth stating what it relies on:
`urgent = 0` and `standard = 1`, i.e. **the more urgent tier is the numerically smaller one**. Under that
encoding `tier_no ≤ adjusted_tier_no`.

A transaction that does not post enough to cover its 
adjusted tier's coefficient is simply invalid for inclusion at that tier (see 
[Revalidation and stale fees](#revalidation-and-stale-fees) for the resulting eviction risk).

#### Block validity

This CIP relies on Leios block structure. For this reason, we change the top-level block processing.
The block requires an additional field `ebCert : Maybe EBCert`, which is an endorsement block certificate, 
and the block header body also must specify the block type (`EB` or `RB`). 

A block can either contain a list of transactions or an `ebCert`. If a block is of `RB` type and contains a list of transactions, 
it is processed similarly to a Praos block:
  - block-level checks are performed (including that `ebCert` is not included), 
  - the list of transactions is processed
  - after processing the transactions, additional 
  [computation and validation](#additional-post-transaction-application-validation) 
  is performed to modify the state variables used to 
keep track of dynamic pricing.

A block of `RB` type that contains an `ebCert` requires that:
  - block-level checks are performed (same as above),
  - the block-processing rule is called again on the `EB` block corresponding to the `ebCert`

If a block is one that corresponds to an `ebCert` (and is therefore an `EB` block), 
  - it must contain a list of transactions,
  - block-level checks are performed (may be specific to `EB` blocks)
  - each transaction is processed
  - additional [computation and validation](#additional-post-transaction-application-validation) is performed


#### Additional post-transaction-application validation 

The `SDPolicy` state is updated during the application of the transactions in the block. After this is complete,
additional checks 
are performed, and this state is further updated, given the current protocol parameters and 
the block type, with the following steps.

This rule runs once per **Ranking Block**: after the transactions of a non-certificate Ranking Block, or, for a certificate-carrying Ranking Block, after the transactions of the Endorser Block it certifies ([Block validity](#block-validity)). Each controller is therefore updated once per Ranking Block, as [Shared update rule](#shared-update-rule) requires. A certificate-carrying Ranking Block has no transaction payload, so it enters the standard window only, as an entry with zero usage *and* zero capacity (step 3). It does not enter the urgent window. EB announcements are not processed blocks (as they don't go on-chain until they're put in an RB).

The steps are:

  1. Check that if the block containing the transaction list is an EB, it qualifies under the 
  [Endorser Block announcement threshold](#endorser-block-announcement-threshold) rule: unless the age escape applies, 
  at least one of the resource totals in `currentClause` (`size`, `refScriptSize`, or either component of `exUnits`) 
  reaches the threshold fraction of the corresponding per-block RB limit specified in the protocol parameters
  1. For each tier `t`, fill in the capacity fields of `currentClause(t)` from the block type, as described 
  under [Ledger Rule Changes](#ledger-rule-changes): the RB urgent reservation capacity for the `urgent` 
  clause, and the producing block's own capacity for the `standard` clause. Full RB limits are for a 
  non-certificate Ranking Block, and EB limits are for a certified Endorser Block.
  1. For each tier `t`, prepend `currentClause(t)` to `diversityPolicy(t)`, dropping the oldest entries 
  whenever the list exceeds `windowSize(t)` entries. If the rule is running for a certified Endorser 
  Block, first prepend to `diversityPolicy(standard)` an entry for the certificate-carrying Ranking 
  Block, with zero usage, zero capacity and `coeff = rawCoeff(standard)`; the urgent window receives 
  no such entry. Write the resulting list as 
  `P_t = [p_0, p_1, …, p_{k−1}]`, most recent first, with `k = min(windowSize(t), |P_t|)`: `p_0` is the 
  clause for the block being finalized, and `p_1` the clause for the previous processed block
  1. For each tier `t`, set `p_0.coeff` to the coefficient produced by applying the controller update of 
  [Controller updates and signals](#controller-updates-and-signals) to `p_1.coeff`, at the utilisation 
  `u_t` computed over `p_0 … p_{k−1}` as set out in 
  [Computing the windowed utilisation](#computing-the-windowed-utilisation) below. The update reads 
  *utilisation*, never past coefficients: `p_1.coeff` is the value being adjusted, and `u_t` comes from 
  the usage and capacity fields alone. Each controller is updated independently — `rawCoeff(urgent)` and 
  `rawCoeff(standard)` are never combined, and `effectiveTierCoeff(t) = rawCoeff(t)` reads each tier's 
  coefficient off its own controller (see [Ledger Rule Changes](#ledger-rule-changes))
  1. Update the age-escape counter: set `rbsSinceCert` to zero if this block is a certified Endorser 
  Block, since the count resets at **certificate inclusion** and not at announcement, and otherwise 
  increment it by one 
  (see [Endorser Block announcement threshold](#endorser-block-announcement-threshold))
  1. Reset `currentClause` to the empty clause for every tier (`size = refScriptSize = 0`, `exUnits`, 
  `capSize` and `capExUnits` all zero), so it can accumulate the next block's totals

Setting `p_0.coeff` from a window that contains `p_0` is not circular: the utilisation reads only the
usage and capacity fields, never `coeff`. The lag is therefore one block — a block's utilisation sets
the coefficient that prices the next block, since `effectiveTierCoeff(t)` reads `p_0.coeff`.

##### Computing the windowed utilisation

Let `P_t = [p_0, …, p_{k−1}]` be tier `t`'s window as of step 3 — `diversityPolicy(t)` after the
prepend and truncation. For each resource dimension `d` (byte size, execution-unit memory, and
execution-unit steps), reading `size`/`exUnits.memory`/`exUnits.steps` for usage and the matching
`capSize`/`capExUnits.memory`/`capExUnits.steps` for capacity:

```
used(t, d)  = Σ over i in 0 … k−1 of min(usage(p_i, d), capacity(p_i, d))
avail(t, d) = Σ over i in 0 … k−1 of capacity(p_i, d)
u(t)        = max { used(t, d) / avail(t, d)  |  d with avail(t, d) > 0 }
```

Capping each sample at its own capacity is what makes the urgent signal a count of
Ranking-Block-loads rather than a raw ratio, and it bounds every dimension's ratio at 1 without a
separate clamp. If no dimension has positive capacity, `p_0.coeff` is set to `p_1.coeff` unchanged.

Writing `N` and `C` for `used(t, d)` and `avail(t, d)` at the maximising dimension,
`target(t) = tNum / tDen`, `D` for the max-change denominator and `F = 10^tierDec`, the update of
[Shared update rule](#shared-update-rule) is evaluated entirely in natural-number arithmetic:

```
p_0.coeff = max( F, ( p_1.coeff × (C·tNum·D + tDen·N − tNum·C) ) / (C·tNum·D) )
```

with the division truncating toward zero. The multiplier's numerator is never negative, since `D ≥ 1`,
so the real-valued form's `max(0, …)` is discharged rather than dropped. The outer `max` with `F` is a ledger invariant rather than a controller recommendation: it holds every quote at or above the ordinary minimum fee.

**NOTE: This section is normative: the state shape, the windowed utilisation computation, and the
update rule of step 4. The inputs to the rule (`target`, `D`, and the window lengths) are protocol
parameters ([New PParams](#new-pparams)). Their definitions are ledger rules, and governance sets
their values. The values that this CIP recommends are rationale, not rules. The Agda specification
keeps the update function abstract, and the rule given here is the required instantiation. The
acceptance criterion for the formal specification ([Path to Active](#acceptance-criteria)) covers
this instantiation.**

The Agda ledger specification takes `u(t)` from the byte dimension alone rather than the
maximum over all three, because its `ExUnits` is abstract and exposes only a comparison relation, so
ratios across dimensions cannot be compared. This divergence is not a permitted implementation
choice. The rule given here is normative (the NOTE above), and the acceptance criterion for the
formal specification resolves the divergence at instantiation.

#### New PParams

This CIP introduces the following new protocol parameters. All are updatable by governance in the ordinary
way:

**Window lengths.** `windowSize` is *per tier*, because the two controllers are specified over windows of
different lengths and different sample kinds:

- `urgentWindowSize : ℕ` — the maximum number of finalized `PolicyClause` entries retained in
  `diversityPolicy(urgent)`, and therefore the length of the urgent controller's sliding window.
  Recommended initial value **5** payload samples.
- `standardWindowSize : ℕ` — likewise for `diversityPolicy(standard)`. Recommended initial value **10**
  processed-block summaries.

We write `windowSize(t)` for whichever of the two applies to tier `t`. Larger values smooth a coefficient's
trajectory at the cost of a slower response to changes in demand. A single shared parameter would not do:
the recommended construction requires 5 for urgent and 10 for standard, and
[Parameter calibration and tested ranges](#parameter-calibration-and-tested-ranges) records that windows of 10–20 samples
measurably reduce urgent retained value.

**Controller calibration.** Each controller's update, specified under
[Computing the windowed utilisation](#computing-the-windowed-utilisation), is instantiated from:

- `urgentTargetUtilisation`, `standardTargetUtilisation : UnitInterval` — the per-lane target utilisation `p/q`,
  recommended `1/2` and `3/4` respectively. `urgentTargetUtilisation` additionally determines
  `thresholdFraction` in the
  [Endorser Block announcement threshold](#endorser-block-announcement-threshold) rule.
- `maxChangeDenominator : ℕ` (`D`) — bounds the size of a single coefficient update. Recommended **16**,
  applied to both lanes.

**Endorser Block certificate rules.**

- `ebAgeEscape : ℕ` (`K`) — the number of Ranking Blocks after which a certificate for a below-threshold
  Endorser Block may enter the chain. Recommended **10**. The accompanying counter is ledger state, not a
  parameter: see [Endorser Block announcement threshold](#endorser-block-announcement-threshold).
- `maxEBSize : ℕ` and `maxEBExUnits : ExUnits` — Endorser Block capacity. These are what the standard
  controller charges a certified-EB sample against (`capSize`/`capExUnits` of that tier's
  `PolicyClause`).

**Bounds the ledger enforces.** A governance update proposal violating any of them is
invalid:

- `urgentWindowSize`, `standardWindowSize` **≥ 2** (must wait for settlement of lane usage data)
- `maxChangeDenominator` **≥ 1** (cannot be 0 because it's a denominator)
- `urgentTargetUtilisation`, `standardTargetUtilisation` **> 0** (avoiding division by 0)
- `maxEBSize`, `maxEBExUnits`, `ebAgeEscape` **> 0** (a zero EB capacity makes the standard lane's
  utilisation undefined, and a zero age escape exempts every Endorser Block from the threshold).

Retuning any of these outside the grid recorded in
[Parameter calibration and tested ranges](#parameter-calibration-and-tested-ranges) is a mechanism change
requiring fresh analysis, not a routine parameter update.

This CIP also fixes the decimal-point location of the fixed-point coefficient representation,
**`tierDec = 6`** (so `10^tierDec = 1000000`; see [Transaction representation](#transaction-representation)
and [Ledger Rule Changes](#ledger-rule-changes)). `tierDec` is **not** a protocol parameter: it is a
constant fixed in the ledger specification.


#### Plutus

The transaction data `TxInfo` that is shown to Plutus scripts will be affected as follows:

- include the `tx_tier` as a field 

For this reason, a new version of Plutus will be required.

### Block production and node policy

Block producers must account for fee change over time under dynamic fees. Consider this case:

1. A transaction is submitted to the dynamically priced urgent lane during a time of congestion, with more urgent transactions than Ranking Block space. The transaction's posted fee covers the necessary fee _at that time_ but no more.
2. A Ranking Block is produced, but the submitted transaction misses it due to the congestion.
3. The urgent price increases, and the submitted transaction becomes ineligible for RB inclusion. It remains queued for EB selection if it still covers the standard quote.

To protect EB fee validity, a prudent producer fills an EB only with transactions whose posted fee covers the standard quote one price update ahead. One update can fire between selection and the certification check, and an EB filled this way cannot fail fee validation when certified. The rule is EB-specific: RB inclusion is immediate, so RB selection needs only the current urgent quote. Admission checks the current standard quote without requiring this buffer, as specified in [Revalidation and stale fees](#revalidation-and-stale-fees).

Reminder:

If lane $l$ has a controller:

$$ \mathrm{stepBound}_{l} = \frac{1-\mathrm{targetUtilisation}_{l}}{\mathrm{targetUtilisation}_{l} \times D} $$

Otherwise:

$$ \mathrm{stepBound}_{l} = 0 $$

For EB selection of either a standard or an urgent transaction:

$$ \mathrm{postedFee} \ge \mathrm{quote}_{\mathrm{standard}} \times \left(1+\mathrm{stepBound}_{\mathrm{standard}}\right) $$

This buffered fee check applies at EB selection. Admission requires only the current standard quote. The ledger itself demands no buffer: at inclusion, the posted fee need only cover the quote at that moment.

Submitters may use the lane-specific $\mathrm{stepBound}$ values to choose optional headroom. A lane's quote can rise to at most $\mathrm{quote} \times (1 + \mathrm{stepBound})^k$ over $k$ worst-case updates. A transaction that queues through those updates remains eligible for retention while its posted fee covers a current quote for a permitted inclusion path. At the recommended operating targets and $D = 16$, the urgent-lane $\mathrm{stepBound}$ is $1/16$ (target $0.5$) and the standard-lane $\mathrm{stepBound}$ is $1/48$ (target $0.75$). To cover four worst-case updates, a wallet may post roughly 27% above the current urgent quote or roughly 8.6% above the current standard quote; to cover both paths for an urgent transaction, it uses the larger of its two lane amounts. These are optional buffers against price movement, not admission requirements.

If the posted fee does not cover the inclusion-point quote, the transaction is invalid for inclusion. Checking the quote for the actual inclusion path makes that invariant hold even while the lane quotes are inverted.

### Endorser Block announcement threshold

The name describes the producer policy: a prudent producer does not announce an EB whose certificate cannot yet qualify. Nodes check the consensus rule itself when an RB includes the EB certificate.

The reservation rule above creates a problem at light loads. When the RB is reserved for urgent transactions, any standard traffic, however small, can trigger the announcement of an Endorser Block. Each EB that is later certified consumes Ranking Block space for its certificate. Announcements that cannot be certified are discarded. At loads below RB saturation the EBs are thin. A certificate then costs more RB capacity than the payload it delivers, and urgent transactions lose Ranking Blocks to certificates.

At certificate inclusion, the certificate-bearing RB rule evaluates the `qualifies(EB)` predicate below. The rule uses the three resource groups that `SDPolicy` accumulates in `currentClause` while processing the certified EB's transaction list: `size`, `refScriptSize`, and the memory and step components of `exUnits`. The rule derives the K age escape from the chain state.

Each total below (`totalSize`, `totalRefScriptSize`, `totalExUnits`) is the sum across tiers of the corresponding `currentClause` field, over the whole immutable EB, and so is accounted exactly as [Ledger Rule Changes](#ledger-rule-changes) defines those fields: `txsize`, reference scripts only, and declared execution-unit budgets. With the corresponding positive RB limits (`maxBlockBodySize`, `maxRefScriptSizePerBlock`, and `maxBlockExUnits`) from the protocol parameters that validate the certifying RB, define

```
thresholdFraction  = max(1 - urgentTargetUtilisation, 1/2)
txThreshold        = ceil(thresholdFraction × maxBlockBodySize)
refScriptThreshold = ceil(thresholdFraction × maxRefScriptSizePerBlock)
memoryThreshold    = ceil(thresholdFraction × maxBlockExUnits.memory)
stepsThreshold     = ceil(thresholdFraction × maxBlockExUnits.steps)

resourceQualified(EB) = totalSize >= txThreshold
                        or totalRefScriptSize >= refScriptThreshold
                        or totalExUnits.memory >= memoryThreshold
                        or totalExUnits.steps >= stepsThreshold

qualifies(EB) = EB is non-empty
                and (resourceQualified(EB) or the K age escape applies)
```

Any single resource component reaching its threshold qualifies the EB alone. The rule neither adds ratios nor treats the resources as interchangeable. At the default urgent-controller target utilisation of 0.5, each threshold is half its corresponding RB limit, including a transaction-size threshold of 45,056 B under the simulated RB cap.

Comparisons use integer totals and rounded-up integer thresholds. Floating-point arithmetic is not part of consensus. For any scalar component with usage `x` and positive RB limit `L`, if `urgentTargetUtilisation = p/q`, where `0 <= p <= q` and `q > 0`, the component reaches its threshold exactly when `q × x >= (q - p) × L` and `2 × x >= L`. Implementations evaluate products as mathematical natural numbers or with checked, sufficiently wide intermediates.

The fraction follows the urgent target because a certificate displaces a Ranking Block that would have carried urgent traffic. At a lower urgent target each Ranking Block carries less urgent traffic, so the urgent lane needs more certificate-free Ranking Blocks to move the same traffic. Certificates must then be rarer, and qualifying EBs correspondingly fuller. At the default target, qualification requires half the RB limit in any single resource component. This does not claim that the resources are fungible or that an EB replaces the displaced RB component by component. When the controller target rises above 0.5, the half-RB floor holds the threshold at half. Under the threshold alone, an EB below the qualifying fraction cannot be certified, and standard transactions queue for the next worthwhile batch. The age escape below relaxes that per-certificate property to an amortised one. The Ranking Block rule remains untouched: RBs carry only urgent-paying transactions, at all loads, at all times.

None of these rules requires a validator to know anything about any mempool. Fee validation enforces that every Ranking Block transaction pays the urgent quote, and the quote itself is recomputable from the chain alone: each controller update is a fixed formula over the utilisation of the blocks before it. When `LEDGERS` processes the immutable EB named by a certificate, it accumulates the `SDPolicy` resource totals in `currentClause`, and the certificate-inclusion rule compares them with the RB-relative thresholds above. The age escape only counts Ranking Blocks since an EB certificate last entered the chain. A validator that holds only the chain can decide every rule in this section. What a producer's mempool contained never enters into it.

A valid Ranking Block cannot contain a transaction whose on-ledger fee fails to cover the applicable urgent quote. The premium goes to the fee pot, like the rest of the fee, rather than to the producer. The producer recovers only its pool's share through the reward mechanism, so the protocol offers it no direct fee revenue when it undercuts that quote or suppresses an EB. This is an incentive argument, not a broader anti-bribery guarantee: off-chain rebates and side payments, paid ordering within the urgent lane, censorship, withholding, and MEV remain open for the Incentives section. The residual behaviour here is EB suppression: a producer declines to announce a qualifying EB. The RB remains urgent-only regardless, and a later producer can announce the batch. This argument addresses latency only. Withholding also moves the standard quote ([Standard controller: 10-block capacity-weighted window](#standard-controller-10-block-capacity-weighted-window)). The simulator announces eligible EBs eagerly and does not model withholding, off-protocol side payments, or other adversarial producer behaviour. We explored work-conserving variants that admitted standard transactions into underfull RBs at the standard rate. They retain more value at light loads, but they do not ledger-enforce the applicable urgent quote for RB inclusion, and they leave below-quote side-payment incentives open. We rejected them.

The threshold by itself can starve a trickle load. At very light standard traffic, pooled transactions below every resource threshold can wait indefinitely, and anything that depends on their outputs waits with them. We therefore add a time-gated escape: a certificate for a below-threshold EB can enter the chain once at least K Ranking Blocks have been produced since an EB certificate was last included. The inclusion of any EB certificate resets the count. Both the threshold and the escape are ledger rules, checked when a Ranking Block includes a certificate. A Ranking Block that includes a certificate for a non-qualifying EB is invalid. The rule extends the certificate-inclusion checks that CIP-164 already defines, which every node performs before it accepts a block. Both inputs are on the chain: the count comes from the chain itself, and the certified EB's immutable body determines the `SDPolicy` resource totals that the certificate-inclusion rule checks. Because every certificate inclusion resets the count, at most one below-threshold certificate can appear per K intervals. A reset on certificate inclusion, rather than on announcement, matches what the rule rations: an announced EB that never certifies consumes no Ranking Block space, so it does not reset the count. The escape is permissive, not compulsory. Announcement remains a producer action, and the suppression analysis above is unchanged. The rule remains removable without change to any other rule.

For a candidate certificate-bearing RB `R`, the age count is the number of Ranking Blocks in `(lastCertificateRb, R]`, including `R` itself. Acceptance of any EB certificate resets the count, whether the EB qualified by resource use or by age. If no earlier EB certificate exists, the count starts at mechanism activation.

So that this never requires walking back an unbounded stretch of chain, the count is carried explicitly as ledger state rather than recovered by search: a counter `rbsSinceCert : ℕ` alongside `policyState`, initialised to zero at mechanism activation, incremented once per non-certificate Ranking Block, and reset to zero whenever an EB certificate is accepted. Because a certificate-bearing Ranking Block carries no transaction payload, it never increments the counter itself, so the candidate block `R` is counted by adding one: the age escape applies exactly when `rbsSinceCert + 1 ≥ K` at the point the certificate is checked. That `+ 1` is what makes the counter agree with the half-open interval `(lastCertificateRb, R]` above, which includes `R`. This is bookkeeping, not a change of rule: the counter is a deterministic function of the chain, so it records what "the count comes from the chain itself" above already means, at O(1) cost per block.

The certificate-inclusion decision for a non-empty certified payload:

```mermaid
flowchart LR
    P["Certified EB payload"] --> T1{"Transaction size, reference scripts,<br/>or either execution-unit component at threshold?"}
    T1 -- "yes" --> A["Certificate may enter the RB"]
    T1 -- "no" --> T2{"At least K Ranking Blocks<br/>since the last included<br/>EB certificate?"}
    T2 -- "yes: age escape" --> A
    T2 -- "no" --> W["Certificate is invalid<br/>for this RB"]
```

See [EB threshold and age escape](#eb-threshold-and-age-escape) for the supporting experimental evidence and its limitations.

### Incentives

From an incentives perspective, we focus on three properties introduced in the [analysis](https://timroughgarden.org/papers/eip1559.pdf) of EIP-1559:

**Incentive-compatibility for myopic miners (MMIC):** Block producers should be incentivized to follow the prescribed transaction inclusion rule.

**User-incentive compatibility (UIC):** There should be an obvious optimal bidding strategy when creating a new transaction. This property is related to having good user experience, and thus making it easy for users to use the system efficiently.

**Off-chain agreement proof (OCA-proof):** It should not be profitable for a user and a block producer to collude in order to include some transaction in the blockchain.

Every fee goes to the fee pot, as today, and is shared through the reward mechanism. A pool's share depends on its stake and the blocks it produces, not on which transactions it includes.

Next, we briefly argue that our design satisfies all three properties outlined above: MMIC, UIC, and OCA-proof. As in the EIP-1559 analysis, the arguments are phrased in a limited model — myopic block producers, no off-chain payments or MEV; the limitations that appear as the model is expanded are described at the end of this section.

**MMIC:** The utility maximizing strategy for the block producer is to include all transactions that pay their fees (if possible), and avoid including any "fake" traffic it generates as it will have to pay most of the cost — the entire fee is shared with all producers through the reward mechanism, so the producer recovers only a fraction of what its fake traffic pays. This is exactly the transaction inclusion rule defined by our mechanism.

**UIC:** When prices are not set excessively low, which should be the typical case as prices dynamically adapt to traffic, the optimal bidding strategy for an *urgent* user is to post the current urgent quote plus a small buffer against price movement, up to the most it is willing to pay, and submit to the urgent lane. If that exceeds what timely inclusion is worth to it, it instead posts the standard quote plus a small buffer and submits to the standard lane. Posting more only loses money: the whole posted fee is charged, and under the reference FIFO policy a larger fee does not buy earlier inclusion. An urgent transaction included via an Endorser Block still pays its full posted fee, but there is an urgent premium to lose only when Ranking Block demand has been above target.

**OCA-proof:** A user directly paying/bribing a block producer for quick inclusion does not increase their joint utility; someone at the end of the day has to pay the inclusion fee. Ledger validation additionally rejects Ranking Block inclusion below the urgent quote, and the producer's share of the pot doesn't depend on including this transaction, so it has nothing to discount against.

The standard lane is insulated from urgent demand: its quote responds only to standard-lane utilisation and cannot fall below the ordinary min fee, so an uncontended standard transaction pays the same protocol fee as today. The trade-off is batching latency — standard transactions wait until the selected Endorser Block payload reaches the announcement threshold or until the `K = 10` age escape opens.

Beyond the limited model, the arguments above are not a formal proof. FIFO ordering is node policy rather than a ledger rule, so tips, paid ordering among already eligible transactions, censorship, and Endorser Block withholding remain possible; off-chain rebates and side payments likewise. Because every fee goes to the fee pot, a coalition of pools could also pay for its own traffic to raise a lane's quote, which is profitable only if its share of the pot, after the treasury cut, exceeds the price elasticity of the lane's demand. The mechanism closes a specific collusion channel — selling below-quote Ranking Block access — rather than establishing the properties in full generality.

Further, as a side-effect, the mechanism proposed may reveal/leak information about the value of certain transactions; a transaction submitted to the urgent lane may be correlated with high-value, and further with high miner extractable value (MEV). While this may make MEV attacks simpler to launch, as it would be easier to identify potential targets, we note that the quick inclusion of txs submitted to the urgent lane offers some protection against them--high value urgent txs settle faster through our mechanism. Further, a tx that is highly sensitive to MEV attacks can still be submitted privately to some node operator first. Note also, that in Cardano today high-MEV txs are not fully protected against attacks, i.e., a block producer that observes such a tx in some block, may decide to fork the chain in order to take the MEV opportunity itself. Thus, besides possibly leaking some information about a tx's value, a public urgency signal does not create extra/new MEV opportunities compared to a publicly submitted txs in current mainnet.



## Rationale: How does this CIP achieve its goals?

This CIP specifies a design, reinforces the design choice with experimental evidence, validates the design with formal specifications and proofs, and demonstrates the mechanism's behaviour in a working simulator.

### How this CIP addresses CPS-0031

[CIP-9999](../CIP-9999) requires a proposal that answers a problem statement to carry that statement's open questions in its Rationale and to give an argued answer to each. This section does that for [CPS-0031](https://github.com/cardano-foundation/CIPs/pull/1194), and it also answers the goals against which CPS-0031 asks candidate solutions to be judged. Where an answer rests on measurements, the measurements are in [Experimental evidence](#experimental-evidence) below and the argument here does not repeat them.

#### Goal 1: reduce value destroyed by avoidable delay

CPS-0031 asks that urgent transactions have a way to avoid value-destroying delay when they compete with traffic that has no time sensitivity. Retained value measures the value that delay destroys, so this goal is judged on the retained-value results. Measured for the recommended construction, the mechanism preserves more urgent-class value than the flat fee at every contended load. The gains are +6.85 percentage points under severe congestion, +3.77 at mid load, and +4.37 under EB-capacity stress. Under the launch-day profile the measured improvement covers all traffic: overall retained value rises by +14.28 points. Urgent-class mean latency falls with it, from 2.95 to 2.54 blocks under severe congestion. Two channels carry the improvement, with different weights by load. The reserved Ranking Block path gives urgent-paying transactions an earlier inclusion opportunity at every contended load. The rising standard quote makes low-surplus demand decline to submit under the launch-day surge, where submitted demand falls by about 15% against flat fee. Under sustained severe congestion, overall submissions barely change and the reserved path carries the improvement. The cost sits at low load, where overall retained value is 0.40 percentage points below flat fee while the urgent-class difference is null (95% CI [-0.11, +0.14] points). Some urgent demand declines to pay the full posted fee, so measured against all the value users offer, the severe-congestion urgent-class gain is +5.97 points. CPS-0031 lists guaranteed value retention as a non-goal, and this mechanism does not promise it: the improvement is a measured shift in the distribution of outcomes, detailed in [Experimental evidence](#experimental-evidence).

#### Goal 2: permissionless access

CPS-0031 requires that priority be available to anyone willing to fulfil the necessary prerequisites, and not negotiated through relationships or private arrangements. Under this mechanism the only prerequisite is the fee. Any transaction whose posted fee covers the urgent quote is eligible for the urgent lane. The quote is a single posted price that every node computes from the chain by the same formula, so every user sees the same cost at the same time, and no gatekeeper sits between a user and the lane. A relationship cannot substitute for the quote either: a Ranking Block that contains a transaction whose fee does not cover the urgent quote is invalid, so a producer cannot sell below-quote access at any price. The premium above the ordinary min fee goes to the fee pot rather than to the producer, which recovers only its pool's share through the reward mechanism. [Incentives](#incentives) argues that this removes the direct benefit of an off-chain agreement to sell below-quote access, while recording that other off-chain arrangements remain possible. This is the public counterpart of the private SPO arrangements that CPS-0031 reports and rejects: the same priority, but uniformly priced, open to all, and verifiable on-chain.

#### Goal 3: predictability over raw speed

CPS-0031 asks for a more consistent wait for high-urgency transactions. We report two figures, counted in Ranking Blocks: the wait of a typical transaction, which is the median, and the wait of the 95th percentile. The distance between them is the width of the band that separates the two cases. We count this in blocks because this mechanism decides which block a transaction enters, not when that block is produced.

The answer is affirmative at both thousand-seed loads, measured for the recommended construction. Under severe congestion the urgent class's 95th-percentile wait falls from 5.69 to 4.92 blocks. The distance between its median and its 95th percentile falls from 3.25 to 2.92 blocks. At low load that distance falls from 0.96 to 0.55 blocks, in a regime where the retained-value difference is null. [Results for the recommended construction](#results-for-the-recommended-construction) gives the confidence intervals, the slot measurements, and the two limits that qualify the result.

A testnet pass criterion follows. Because a percentile is itself a wait, it can be written straight into an acceptance criterion, in the form "the urgent class's 95th-percentile wait improves by at least N blocks". A tester reads one number off a run and decides whether the criterion holds. [Path to Active](#acceptance-criteria) uses this form.

#### Constraints

CPS-0031 sets four constraints on candidate solutions.

**Ledger determinism.** Every rule this CIP adds is a deterministic function of the chain. Each lane's quote follows from a fixed update formula over the utilisation of the blocks before it, the threshold comparisons use integer totals against rounded-up integer thresholds with no floating-point arithmetic, and the age escape counts Ranking Blocks on the chain itself. A validator that holds only the chain can decide every rule. Mempool contents, wall-clock time, and producer behaviour never enter validation.

**On-chain record.** The cost of signalling and its update rule are ledger state and ledger rules. The per-tier coefficients live in the `SDPolicy` state inside `UTxOState`, the [post-transaction-application validation](#additional-post-transaction-application-validation) rule updates them during block processing from the windowed utilisation each `PolicyClause` records, and the controller parameters are [protocol parameters](#new-pparams). Anyone can read the current cost of urgency from the chain and verify that every update was computed correctly, which is the equal access the constraint asks for.

**Censorship resistance.** Access to priority is by posted price alone, as argued under Goal 2, so the mechanism replaces the pressure toward opaque off-chain priority with a public channel. The premium goes to the fee pot, which is shared through the reward mechanism, so preferential treatment earns a producer no direct fee revenue. The constraint also asks for an evaluation of new opportunities for selective exclusion, and there are two. The public lane field gives a censoring producer one extra bit to select on, which is inseparable from having a signal at all. A producer can also suppress a qualifying Endorser Block by declining to announce it. The latency harm is limited, because a later producer can announce the batch and Ranking Blocks remain urgent-only regardless ([Endorser Block announcement threshold](#endorser-block-announcement-threshold)). Withholding also moves the standard quote ([Standard controller: 10-block capacity-weighted window](#standard-controller-10-block-capacity-weighted-window)). Censorship and withholding beyond these arguments stay within the scope of the independent audit required in [Path to Active](#acceptance-criteria).

**Linear Leios compatibility.** The mechanism is not an existing design ported onto linear Leios: it is made of linear Leios parts. Its two lanes are the two CIP-164 block types, its certificate rules extend the certificate-inclusion checks that CIP-164 already defines, and the acceptance criteria require CIP-164 to be active before or with this mechanism. The block-structure question below gives the detail.

#### Open questions

CPS-0031 closes with seven open questions. Each is answered in turn.

**How can whatever protocol-level commitments are decided upon be enforced or incentivised?**

This CIP separates protocol commitments, which ledger rules enforce, from implementation policies, which incentives hold in place. The "Enforcement boundary" row in [The recommended construction](#the-recommended-construction) records the split. The ledger enforces the protocol commitments: Ranking Block lane eligibility, inclusion-point fee validity, settlement, deterministic quote updates, and Endorser Block certificate eligibility. A block that breaks any of them is invalid, so every validating node enforces them and no trust in the producer is needed. Mempool organisation, transaction ordering, admission fee checks, revalidation, and eviction are implementation policies rather than protocol commitments. The reference policy preserves the canonical FIFO queue and adds an urgent view, providing an efficient implementation. [Incentives](#incentives) argues that the fee flows support the policies: the whole fee goes to the fee pot, which is shared through the reward mechanism, so the producer that includes a transaction receives none of it directly, and selling below-quote Ranking Block access earns a producer nothing. The same section records the limits of these arguments. The ledger rule removes the key bribery incentive: a Ranking Block that contains a standard-paying transaction is invalid, so a producer cannot earn anything by placing one there. Two producer behaviours remain outside ledger enforcement: suppression of a qualifying Endorser Block, and off-chain side payments. Suppression does limited harm to latency: a later producer can announce the withheld Endorser Block, and Ranking Blocks stay urgent-only in the meantime ([Endorser Block announcement threshold](#endorser-block-announcement-threshold)). Withholding also moves the standard quote ([Standard controller: 10-block capacity-weighted window](#standard-controller-10-block-capacity-weighted-window)). The incentive argument above removes the direct fee benefit of side payments, but it does not rule them out.

**How should updated fee or urgent quotes be propagated?**

They do not need to be propagated at all. Each lane's quote is recomputable from the chain alone: every controller update is a fixed formula over the utilisation of the blocks before it, so any two nodes that agree on the chain tip agree on both quotes. Quote propagation therefore reduces to block propagation, which linear Leios already provides, and a wallet reads the current quotes from any synchronised node. What remains is drift between the quote at submission and the quote at inclusion. That is a validity question, not a propagation question, and the repricing-interval answer below covers it.

**How would an urgent signal interact with the linear Leios block structure?**

The signal is built out of the block structure rather than layered over it. Linear Leios provides two block types with different latencies, and the mechanism assigns one lane to each: Ranking Blocks carry only urgent-paying transactions, while Endorser Blocks can carry both lanes. Vanilla linear Leios uses Endorser Blocks only when traffic exceeds Ranking Block capacity; this proposal routes standard traffic through them at every load, and the resulting latency gap between the two paths is what the urgent premium buys. The structural point of friction is that a certificate-carrying Ranking Block is payload-free, so Endorser Block certificates and urgent transactions compete for the same Ranking Block space. The announcement threshold and its age escape exist to manage exactly that competition. The interaction extends into transaction diffusion: the transaction envelope repeats the lane field, so a mempool can request urgent transactions from its peers before standard ones without inspecting transaction bodies ([Mempool](#mempool)).

**Can we achieve our goals without starving low-urgency users of block space, especially in the context of linear Leios?**

Yes, at a measured delay cost and with a rule that repairs the worst case. Standard transactions keep access to Endorser Blocks at every load, and an Endorser Block carries two orders of magnitude more capacity than a Ranking Block. The starvation risk is specific to light traffic, where the announcement threshold makes standard transactions pool until an Endorser Block is worth its certificate. At a trickle the pure threshold does starve them, and the age escape repairs it: at 0.1 tx/slot the escape restored +83.39 ± 8.59 percentage points of standard retained value, and at ordinary low load it was bit-identical to the pure threshold. Under sustained congestion, the case the CPS highlights, standard traffic pays no appreciable measured delay cost, because Endorser Blocks fill on their own: every standard-lane mean and quantile difference is at or near zero. The cost falls on the loads where standard traffic must pool. At low load, transactions that stay standard wait a mean of 2.99 blocks against 1.78 under flat fee, and overall retained value sits 0.40 percentage points below the flat fee. At mid load the standard wait also lengthens, from 2.22 to 2.88 blocks. [Results for the recommended construction](#results-for-the-recommended-construction) prices that trade, and the acceptance criteria require declared standard-class regression bounds, including the 95th-percentile delay, before any testnet pass.

**How can we retain fee quote validity across repricing intervals?**

Two tools help a queued transaction's fee remain valid while prices move: optional headroom in the posted fee, and bounded price steps. The ledger charges the whole posted fee, so a submitter weighs the cost of headroom against the risk of eviction. Each controller step is bounded at the recommended operating parameters: the urgent quote moves at most 6.25% per update in either direction, and the standard quote rises at most 2.08% and falls at most 6.25% per update. A submitter can therefore calculate optional headroom for k updates: roughly 27% covers four worst-case urgent updates, and roughly 8.6% covers four standard ones. Node policy then layers the checks by when they act. Admission requires the posted fee to cover the current standard quote without mandatory headroom. An Endorser Block producer separately requires one further standard-lane step at selection so that a certified EB cannot fail fee validation. Eviction removes transactions whose posted fee no longer covers any permitted inclusion path. The ledger itself demands validity only at the inclusion point. [Revalidation and stale fees](#revalidation-and-stale-fees) and [Block production and node policy](#block-production-and-node-policy) specify the two sides.

**What information is leaked when a transaction signals urgency?**

One bit of lane choice. The lane field appears in the transaction body and is repeated in the transaction envelope, so the network can read it without inspecting the body. It is the only new field. The posted fee is charged in full, so a submitter has no reason to post more than the current quote plus a buffer against price movement. An observer therefore learns how much headroom the submitter chose, not the most it would pay. One bit is the minimum for any mechanism that signals urgency at all, and a two-lane design stays at that minimum. Finer tiers would reveal a transaction's urgency, and so potentially its purpose, more precisely; [Why not full tiered pricing?](#why-not-full-tiered-pricing) notes this front-running surface as a security-adjacent concern with the tiered design. The CPS's own on-chain-record constraint requires the price of the signal to be public.

**What MEV opportunities are created or amplified by public urgency signals?**

The new information an extractor gains is the mark itself: the urgent lane collects transactions that are worth watching, such as liquidations and oracle updates, without any inspection of their contents. The design limits what that mark is worth. The quote is a posted price set by the controller, not a bid set by competition between users, so the signal creates no priority auction that an extractor can outbid, and the optimal user strategy stays the obvious one. The premium goes to the fee pot, which is shared through the reward mechanism, so a producer gains no direct fee revenue by reordering or displacing urgent transactions, and [Incentives](#incentives) argues that the collusive variant, an off-chain agreement between a user and a producer, earns the producer no direct fee revenue, though such agreements remain possible. Ordering within a lane is node policy rather than a ledger rule, so ordering-dependent extraction that exists today is neither created nor removed by this CIP. Two limits remain. Once urgent demand alone exceeds Ranking Block capacity the signal stops discriminating, and the [Tipping](#tipping) extension discusses the explicit in-lane priority market that could follow. And the simulator does not model adversarial producer behaviour, so these are incentive arguments rather than measurements; the independent audit in [Path to Active](#acceptance-criteria) covers the incentives analysis.

### Experimental evidence

> **Evidence scope.** [Results for the recommended construction](#results-for-the-recommended-construction) uses the discrete-event simulator running this CIP's recommended construction ([`recommended.json`](https://github.com/input-output-hk/tiered-pricing/blob/d64c46450b64459485136d2f557087d46213f044/abstract-sim-hs/config/variants/cip-0200-evidence/recommended.json)). The full posted fee is charged. Simulated senders post the quote plus a buffer covering two maximum urgent price updates (the quote × (17/16)², about 12.9% above it; urgent senders use the larger of the two quotes), and decide on the fee they sign. Each 2,000-slot run is paired with a flat-fee run on the same seed, with independent random streams. Intervals are two-sided 95% Student-t intervals on the paired differences; they capture seed-sampling uncertainty only, not model or calibration uncertainty. [The recommended construction](#the-recommended-construction) lists where the simulator differs from this specification, and the [evidence record](https://github.com/input-output-hk/tiered-pricing/blob/d64c46450b64459485136d2f557087d46213f044/docs/phase-2/experiment-results/cip-0200-evidence.json) holds the per-seed values, input hashes, and reproduction command.

Load profiles: `severe-congestion` (mean 160 tx/slot in slots 250-1749 and 40 otherwise), `low` (3 tx/slot, below RB saturation), `mid-load` (5 tx/slot, just above it), `eb-capacity-stress` (peaks up to 400 tx/slot against the EB byte cap), and `launch-day` (January 2022 SundaeSwap byte-fullness stages rescaled to the simulator's EB capacity, with modelled onset overshoot and urgency multipliers).

#### Results for the recommended construction

| Load | Paired seeds | Metric | Recommended construction minus flat fee |
|---|---|---|---|
| Low | 1,000 | urgent-class retained-value ratio | +0.01 pp [-0.11, +0.14] (null) |
| Mid | 10 | urgent-class retained-value ratio | +3.77 pp [+2.61, +4.92] |
| Severe congestion | 1,000 | urgent-class retained-value ratio | +6.85 pp [+6.76, +6.94] |
| EB-capacity stress | 10 | urgent-class retained-value ratio | +4.37 pp [+3.48, +5.27] |
| Launch day | 10 | overall retained-value ratio | +14.28 pp [+12.97, +15.59] |

Every contended-load improvement held in every seed. Launch day is measured on all traffic because its urgency mix changes over time.

Under severe congestion, urgent-class retained value rises from 43.54% to 50.39% and urgent-class mean wait falls from 2.95 to 2.54 blocks, in every seed. Overall retained value rises by 0.29 percentage points [+0.28, +0.29] and submissions barely change. Standard traffic pays no appreciable delay cost (its mean wait rises by 0.01 blocks), because Endorser Blocks fill on their own.

At launch day the rising standard quote sheds low-surplus demand: submissions fall about 15%, the remaining demand is included far more often (79% of submitted units against 64%), and standard transactions wait less (4.25 against 5.29 blocks).

At low load the urgent-class difference is null, and overall retained value is 0.40 percentage points lower [-0.41, -0.38]. Most demand moves to the urgent lane. The 2,140 transactions per run that stay standard (against 5,945 under flat fee) pool for Endorser Blocks worth their certificate, waiting 2.99 blocks on average against 1.78 (95th percentile 5.75 against 2.96). Their retained ratio is still slightly above flat fee's, because slower-decaying demand stays standard, so the 0.40 reflects the longer waits and the shifted lane composition, not a loss within either lane. Mid load shows the same pattern more mildly (standard mean wait 2.88 against 2.22 blocks).

Counted in Ranking Blocks, urgent waits also become more predictable. Under severe congestion the median falls from 2.44 to 2.00 blocks and the 95th percentile from 5.69 to 4.92, narrowing the gap between them from 3.25 to 2.92 blocks (-0.34 [-0.39, -0.28]); at low load the gap falls from 0.96 to 0.55. Two limits apply. The mechanism's median is 2.00 in every seed, so part of the narrowing is a median that has stopped moving, though the 95th percentile fell further. Measured in slots the gap does not narrow but widens slightly (+1.27 slots [+0.98, +1.57]): the interval between Ranking Blocks is exogenous, so it adds the same dispersion to both arms. Block position is what the mechanism decides, so we report blocks.

Retained-value ratios ignore fees and demand that declines to submit. Except at launch day, users pay 13.5-16.4% more in fees than under flat fee, mostly the buffer they now pay in full, so net user value (retained value minus fees) is 3.3-4.2% lower. At launch day they pay 72% more as the standard quote rises to shed demand, but net user value is within noise (-1.1% [-3.6%, +1.3%]). The extra fees go to the fee pot. Against all value offered (proxied by the flat-fee arm's submissions), the severe-congestion urgent-class gain is +5.97 percentage points [+5.87, +6.06] rather than +6.85, because some urgent demand declines to pay.

Charging the full posted fee instead of refunding down to the inclusion quote does not lower the retained-value ratios: on the same seeds, a refunding version of this construction had no higher urgent-class or overall ratio at any load. The cost falls mainly on fees, as above, which deters some urgent demand from submitting.

#### How the design was selected

These experiments chose the family and parameters by comparing variants of the mechanism with each other, on earlier simulator versions with refunds, senders posting twice the quote, and mempool checks stricter than specified. None of these three differences lowers the retained-value ratios for the recommended construction: removing refunds leaves them unchanged or higher (above), and the specified checks raise the urgent-class ratio by 0.14 percentage points under severe congestion and 0.71 under EB-capacity stress and change little else. They therefore do not overturn the comparisons below. The family and urgent-window comparisons, the calibration and demand-mix sweeps, the multiplier-floor test, and the low-load threshold and K = 10 age-escape comparisons also predate independent random streams: same-seed runs could draw different demand once their retries diverged, so these comparisons are descriptive. The exception is the audited target-0.25 threshold pair, whose runs kept the same draws. These experiments' margins over flat fee used an earlier flat-fee baseline and are not quoted; each comparison with flat fee stated below also holds against the current one. Full methods and per-load tables are in the [experiment report](https://github.com/input-output-hk/tiered-pricing/blob/bd3de91fc0afe6cea83ff7842c6ba1e6c2aa892a/docs/phase-2/preliminary-experiment-report.md).

The families compared:

| Family | Reservation policy | Standard lane | Urgent lane | Signal variants |
|---|---|---|---|---|
| flat-fee | none | fixed | n/a | n/a |
| single-lane-eip1559 | none | dynamic | n/a | n/a |
| priority-only-open | open priority-first | fixed | dynamic | instant, windowed 3-20 |
| priority-only-reserved | RB reserved | fixed | dynamic | instant, windowed 3-20 |
| priority-only-strict-threshold | RB reserved. Simulator announces an EB only at ≥ half-RB byte payload | fixed | dynamic | windowed 5 |
| both-dynamic-open | open priority-first | dynamic | dynamic | instant, windowed 3-20 |
| both-dynamic-reserved | RB reserved | dynamic | dynamic | instant, windowed 3-20 |
| both-dynamic-strict-threshold | RB reserved. Simulator announces an EB only at ≥ half-RB byte payload | dynamic | dynamic | windowed 5 |

In the simulator, the recommended construction is both-dynamic-strict-threshold with a 5-sample urgent window and max-change denominator 16.

Flat fee and single-lane EIP-1559 cannot signal urgency. Open priority-first admission retained about 1-1.6 percentage points more than reservation where capacity is slack (low and mid load), but the variants differ in more than ledger enforcement, so this is not an isolated price of enforcement. Plain reservation falls below flat fee at low load, because any standard overflow triggers a thin EB whose certificate consumes Ranking Block space; the announcement threshold repairs this ([EB threshold and age escape](#eb-threshold-and-age-escape)). Work-conserving variants, which admitted standard transactions into underfull RBs at the standard rate, retained the most at light load but leave below-quote RB access and side-payment incentives open, so we rejected them. We prefer both-dynamic to priority-only. Under EB-capacity stress it retained 37.50% of urgent-class value against 32.92%, consistent with its standard price shedding the demand that saturates the Endorser Block. At launch day, reservation over a statically priced standard lane was no detectably better than flat fee, while both-dynamic was clearly better. At low and mid load the two are identical, because the standard controller rests at its floor.

In the launch-day panels below (one representative seed), urgent demand under a statically priced standard lane is heavily abandoned (the urgent "Pri" rows), because it bounces at admission behind the standard-lane jam; under both-dynamic most demand is included and most value retained.

![Demand fate and retained value by urgency class under launch-day load with reservation over a statically-priced standard lane: heavy abandonment and lost value across both standard and urgent classes](images/launch-day-priority-only-reserved-seed-2.png)

![Demand fate and retained value by urgency class under launch-day load with the recommended both-dynamic mechanism: most demand included and most value retained](images/launch-day-both-dynamic-strict-threshold-seed-2.png)

A calibration sweep moved both controller targets together over {0.25, 0.5, 0.75} and the max-change denominator over {4, 8, 16} (ten seeds; low, severe-congestion, launch-day, and EB-capacity-stress loads). Target 0.25 retains less value than flat fee at launch day. Denominator 4 is unstable at every load, as the severe-congestion price traces below show; denominator 16 caps every step at 6.25%, so single-step shocks cannot occur. Under an extreme high-value demand mix, denominator 8 retains about 2 percentage points more, but at a large stability cost; 16 remains the default because that small, rare gain does not justify the instability, with 8 the tested alternative if persistently steep demand emerges. A cross-lane multiplier floor (urgent quote held at a fixed multiple of the standard quote) was tested at 3× and 16× and rejected: it overprices the urgent lane when capacity is slack, costing 9-15 percentage points of urgent-class retained value at low load.

![Per-lane price coefficient under severe congestion at max-change denominator 4: the urgent coefficient repeatedly overshoots and collapses](images/d4.png)

![Per-lane price coefficient under severe congestion at max-change denominator 16: both coefficients track demand smoothly](images/d16.png)

#### Standard-lane target

With the urgent target held at 0.5, a screen of standard targets 0.625, 0.75, and 0.875, a fixed standard lane, and 0.5 under severe-congestion and launch-day loads, repeated on a second seed range, found that 0.625 and 0.75 retained more overall value than 0.5 on both loads, while 0.875 and the fixed lane gave up most of the launch-day gain. We selected 0.75, the largest minimum improvement over 0.5, and confirmed on disjoint seeds that it retains more value than 0.5 at both loads, with intervals excluding zero. At low and mid load the two targets are bit-identical, because the standard coefficient rests at its floor. Under EB-capacity stress the lower standard quote draws 29% more urgent-class submissions, so urgent service falls 4.1 percentage points and mean wait rises 0.35 blocks, while urgent-class and overall retained value still rise: 0.75 trades part of the 0.5 calibration's wait margin for admitted demand.

#### Signal windows

Both windows are needed. Replacing each window with an instantaneous signal, a pilot chose the effects to test and a pre-registered confirmation on fresh seeds tested them. An effect counted only if its 97.5% interval excluded zero and it pointed the expected way in at least nine of ten seed pairs. Both passed, in ten of ten:

- **Instantaneous standard signal.** Launch-day throughput falls by 18.69 tx/slot [-22.28, -15.11], and retained value falls with it. Certified Endorser Blocks arrive only every ten to twenty blocks, so a one-block signal sees mostly payload-free Ranking Blocks, holds the standard quote at its floor, and admits demand the lane cannot serve.
- **Instantaneous urgent signal.** Quote movement rises at every load (under severe congestion, excess log-coefficient travel rises from 0.53 to 3.49), with no meaningful change in retained value or latency. The urgent window buys quote stability.

Of the urgent windows tested (3, 5, and 10-20 samples), 5 is the compromise: longer windows reduce shocks but cost retention and widen price swings. The standard window was swept over 10, 13, 15, and 20 processed blocks. Launch-day retained value fell monotonically with length, because depth delays the quote's response to a surge; other loads were essentially unaffected. We selected 10 and confirmed it on disjoint seeds against pre-registered criteria. Shorter lengths were not swept, so 10 is the best tested length, not a proven optimum.

A non-certificate Ranking Block enters the standard window with its own capacity and zero usage. A sweep of that contribution from zero to a third of an empty EB found that contributions above the Ranking Block's capacity cut launch-day retained value monotonically, while smaller ones moved every outcome by under half a percent. A pre-registered confirmation on fresh seeds confirmed two launch-day losses, each in ten of ten seeds. A contribution of a third of an empty EB loses value because its unused capacity collapses measured utilisation between certificates. A controller that updates only when a certified EB is applied loses value because its quote cannot follow rising demand between certificates. The chosen contribution needs no synthetic constant and is bracketed from both sides, but is not shown to be optimal. A quote that prices out all standard demand, so that no EB forms and only the window's decay can lower it, remains argued rather than measured.

#### EB threshold and age escape

All threshold experiments used the simulator's byte-only gate, so they inform the transaction-size branch and the fraction, not the reference-script or execution-unit branches.

The threshold repairs plain reservation's low-load regression. Requiring half an RB of EB payload gave +3.03 ± 1.11 percentage points of urgent-class retained value over announcing any non-empty EB, and no detectable difference from flat fee: standard traffic batches into fuller EBs, so less Ranking Block capacity goes to certificates for thin EBs.

The age escape repairs the threshold's starvation edge case. At a 0.1 tx/slot trickle the pure threshold leaves every standard transaction unresolved; K = 10 restored +83.39 ± 8.59 percentage points of standard retained value and was bit-identical at ordinary low load. Resetting the age count at certificate inclusion, as specified, rather than at every announcement added +5.9 percentage points [+4.1, +7.7] at the trickle and was within noise elsewhere. The simulator fixes the threshold-or-age qualification at announcement, so a below-threshold certificate can land one RB later than the specified rule allows; a paired smoke test found this conservative and within noise.

![Demand fate and retained value at a 0.1 tx/slot trickle with no age escape: every standard class is entirely unresolved and no standard value is retained](images/trickle-0p1-thr-noescape-seed-2.png)

![Demand fate and retained value at the same trickle with the age escape at K = 10: all standard units are included and most standard value is retained](images/trickle-0p1-thr-k10-seed-2.png)

The rationale for the fraction `max(1 - urgentTargetUtilisation, 1/2)` is in [Endorser Block announcement threshold](#endorser-block-announcement-threshold). The audited target-0.25 comparison supports its headroom term: at that target, the formula's higher threshold retained +2.00 ± 0.99 percentage points more urgent-class value at low load than a fixed half-RB threshold. The evidence for the half-RB floor is weaker, resting on one descriptive target-0.75 comparison and the certificate's fixed cost.

At the default target, byte thresholds of 1 byte (in effect, no threshold) and of a quarter, half, and three-quarters of the RB byte cap, at all five loads, map a frontier, not an optimum. At low and mid load higher thresholds improve urgent outcomes while delaying standard traffic: three-quarters against half raised the urgent-class ratio by 1.94 and 0.52 percentage points and standard latency by 0.232 and 0.026 blocks. At heavier loads the threshold made no material difference. Half an RB is the conservative default because it matches the minimum qualifying EB payload to the urgent payload a certificate displaces ([comparison record](https://github.com/input-output-hk/tiered-pricing/blob/bd3de91fc0afe6cea83ff7842c6ba1e6c2aa892a/docs/phase-2/experiment-results/default-threshold-ablation.json)).

#### Parameter calibration and tested ranges

The controller parameters are updatable protocol parameters ([New PParams](#new-pparams)). Retuning to untested settings is a mechanism change requiring re-analysis, not a routine parameter update.

| Parameter | Recommended default | Tested points and observations |
|---|---|---|
| Target utilisation | 0.5 urgent, 0.75 standard | Lockstep grid 0.25, 0.5, and 0.75: 0.25 excluded (retains less value than flat fee under launch-day load). Standard target 0.625-0.875 with the urgent target held at 0.5: 0.75 selected and confirmed ([Standard-lane target](#standard-lane-target)) |
| Max-change denominator (both lanes) | 16 | 4, 8, and 16 in lockstep: 4 excluded (price instability at every load). Independent per-lane settings not swept |
| Urgent signal window (`urgentWindowSize`) | 5 samples | 3 and 5. Windows of 10-20 trade retention for larger price swings |
| Standard signal window (`standardWindowSize`) | 10 processed blocks, capacity-weighted, with no entry for announcements | 10, 13, 15, and 20: 10 selected and confirmed on disjoint seeds ([Signal windows](#signal-windows)) |
| EB announcement threshold | `thresholdFraction = max(1 - urgentTargetUtilisation, 1/2)`. Unless the age escape applies, a non-empty EB qualifies when any single resource component (transaction size, reference-script size, or either execution-unit component) reaches `ceil(thresholdFraction × corresponding RB limit)`. The default fraction is 1/2 (45,056 B for the simulated transaction-size component) | Only the transaction-size threshold was tested: the headroom branch was swept while both controller targets moved together over 0.25-0.75. The reference-script and execution-unit branches remain untested |
| EB announcement age escape (K) | 10 RB intervals | 5, 10, and 20. 10 is bit-identical to no escape at ordinary low load and repairs trickle starvation ([EB threshold and age escape](#eb-threshold-and-age-escape)) |
| Absolute coefficient floor | 1.0 × ordinary min fee (i.e. `10^tierDec` in the fixed-point representation) | not swept |
| Cross-lane multiplier floor | none. Temporary quote crossings are permitted, and admission checks use the standard quote for either lane | 3× and 16× tested, rejected |

### Prototype

https://github.com/user-attachments/assets/6a4ef69a-516f-4517-bfbd-d7b8a97b09cf

The two lanes running on the devnet (8 min 50 s): a walkthrough of the mechanism, followed by sustained demand, quote increases and transaction evictions, certification pressure and recovery, and the return to an idle network. Captions are included.

The mechanism has been implemented end to end in a prototype based on the linear Leios prototype node. The implementation covers four integration boundaries:

- ledger validation, controller updates, and fee settlement;
- consensus mempool admission, selection, and revalidation;
- transaction construction and submission; and
- Endorser Block announcement, voting, certification, and tracing.

It implements an earlier version of this design: settlement refunds the excess above the inclusion quote and sends the premium to the treasury, and the mempool requires one update of headroom at admission and checks an urgent transaction against both quotes.

The prototype runs a three-node Dijkstra devnet with a live dashboard and generated senders that select lanes using the published quotes. It therefore complements the discrete-event simulator with implementation evidence from a running multi-node protocol. The code, launcher, change sets, design notes, and the mapping between the prototype terminology and this CIP are available in the [prototype repository](https://github.com/nhenin/dynamic-pricing).

The prototype exercises the following transaction lifecycle:

- A Ranking Block containing a transaction whose fee cap does not cover the applicable urgent quote fails ledger validation with `BidBelowQuote`.
- Controller updates are executed as part of block processing. A certified Endorser Block contributes its payload to the utilisation signals exactly once, when it is certified.
- At settlement, the posted fee cap is decomposed as:

  $$ \mathrm{postedFeeCap} = \mathrm{baseFee} + \mathrm{premium} + \mathrm{refund} $$

  The base fee enters the fee pot, the premium enters the treasury through the donation pot, and the excess is credited to the refund account specified by the transaction.
- Node policy admits transactions using the one-step fee-cap buffer and revalidates them as quotes move. A transaction is evicted when its fee cap no longer satisfies the applicable admission requirement.
- Endorser Block announcement is gated by the byte threshold—45,056 bytes with the tested configuration—and by the `K = 10` age escape. Below the threshold, standard transactions remain pooled until additional transactions arrive or the age escape opens.
- All three nodes participate in the linear Leios voting and certification pipeline. The certification-miss scenario suppresses votes at their source rather than fabricating a certificate or ledger outcome.

The tested configuration uses a target utilisation of `0.5`, a max-change denominator of `16`, a five-sample urgent window, a twenty-block standard window, the urgent lane's initial `2×` coefficient, the announcement threshold, and the `K = 10` age escape. Utilisation is computed independently for bytes and execution units, using the larger ratio.

Ledger validity requires the posted fee cap to cover the applicable quote at inclusion. Admission and producer selection additionally apply a one-step buffer. For an urgent transaction, this policy considers both possible delivery paths. If the transaction is delivered through a certified Endorser Block, it is charged the standard quote and the excess is refunded.

The prototype FIFO-merges the urgent remainder with the standard lane when constructing an Endorser Block. A certificate-carrying Ranking Block contains no separate transaction payload: its unresolved transaction sequence is empty, and block resolution applies only the certified Endorser Block payload. This gives every transaction in the resolved block the same certified-delivery semantics.

The most difficult integration issue was preserving a single transaction lifecycle while an Endorser Block was in flight. Announced transactions must leave the selectable mempool to prevent duplicate inclusion. Transactions from superseded uncertified payloads must be readmitted without violating dependencies, while certified transactions must be applied in dependency order. The prototype includes targeted tests and live traces for these behaviours.

The prototype provides implementation evidence, but it is not production-ready. Production integration would additionally require governed protocol parameters, era-versioned serialization, complete dependency and governance-action handling, adversarial mempool and DoS analysis, wallet support, restart and rollback testing, fork-convergence testing, and shared conformance tests across the formal model, simulator, ledger, consensus, and wallet implementations.

### Why not full tiered pricing?

We initially planned a mechanism based on the paper [Tiered Mechanisms for Blockchain Transaction Fees by Kiayias et al](https://arxiv.org/pdf/2304.06014) as the subject of this CIP. After discussion with stakeholders and investigation into the technical requirements, we decided that a reduced-complexity version is adequate for community needs. A simpler version is also easier to prove, is less likely to cause regression, and ships sooner. Earlier delivery can offset any value-retention differential anyway.

The discarded tiered mechanism involved n tiers. Some designs used n tiers for each block type, and others used n tiers across block types. In both cases, each tier was independently and dynamically priced, and each tier carried an artificial delay: a transaction assigned to that tier had to wait out the delay before it became eligible for inclusion in a block. The most fundamental reason against the paper's model was that linear Leios' structure supports multiple lanes naturally (one lane per block type), without manufactured delays. Beyond that, the main challenges we encountered were:

* The paper specifies delay eligibility abstractly: a transaction assigned to a tier is ignored until that tier's delay elapses. It does not specify how to implement that rule in Cardano or linear Leios. In our attempted mapping, enforcement appeared to require ledger machinery to anchor and track the delay, define admission and validation of waiting transactions, handle dependencies and rollbacks, and bound the associated mempool and DoS exposure. It also mapped awkwardly onto linear Leios: EB-bound transactions already follow a higher-latency path, so it is unclear whether they must incur the same additional artificial delay.
* Division of block space by tier is complex even without linear Leios, because of Cardano's multi-dimensional fee and fullness model (bytes and execution units)
* The paper did not handle UX, retry, rejection, or mempool overflow, which added more complexity to the design process
* A security-adjacent concern: more tiers reveal a transaction's urgency, and thus potentially its purpose, more precisely, which increases the surface for front-running

The two-lane mechanism specified here is a first increment, not a ceiling: if evidence emerges that finer-grained tiers retain meaningfully more value, a successor CIP can extend it.

### Why not leave priority to the mempool?

Priority could instead be left to node policy: a mempool could order transactions by what they pay, and producers could collect tips for earlier inclusion. This CIP is about eligibility to enter Ranking Blocks. A mempool upgrade doesn't necessarily invalidate this functionality; it would just enable efficient acceptance (by block producers) of tips offered via some other means, as discussed in [Tipping](#tipping).

Consider the following line of reasoning:

1. A mempool upgrade can let producers put the transactions that pay the most first. The ledger cannot check that order, because the ledger cannot see the mempool.
2. This upgrade may allow block producers to more easily collect tips, and the producer keeps all of a tip.
3. These tips give a producer a reason to skip a ready EB certificate since an RB may contain _either_ transactions _or_ an EB certificate, never both. The producer can then fill its own RB with transactions that offer tips for it, and is incentivised to do so because it controls its own RB, but if it puts those transactions in a new EB, that EB can fail certification.
4. This CIP does not make skipping EB certificates impossible, but it makes it less attractive. To enter an RB, a transaction must pay the urgent price. The part of that price above the minimum fee goes to the fee pot, not to the producer, which recovers only its pool's share through the reward mechanism. As a result, the user has less money left for a tip. This depends on the premium. While urgent utilisation stays below its target, the urgent quote settles at the ordinary minimum fee and there is no premium. The premium rises with demand for Ranking Block space, which is also when tips, and so the reason to skip a certificate, would be largest.
5. This protection comes from a ledger rule, not from the mempool, so a mempool upgrade does not make this CIP unnecessary.

### Optional extensions

#### Tipping

The urgency signal stops discriminating once urgent demand itself exceeds Ranking Block capacity: every RB candidate already pays the urgent quote, so the flag can no longer separate them. In this case, users could use [nested transactions](https://github.com/cardano-foundation/CIPs/pull/862) to offer the block producer a tip that buys priority within the urgent lane. The nested-transactions proposal does not itself specify producer tips or selection priority. Specifying a tipping mechanism is outside the scope of this CIP; this section only points out that one is possible using existing proposals.

With the nested transactions [CIP-0118](https://github.com/cardano-foundation/CIPs/tree/master/CIP-0118) implemented, any user can create an incomplete transaction whose `produced` value 
is less than its `consumed` value. The funds
that make up the difference can be directed to any user running a nested transaction aggregator. The aggregator 
can then construct a complete transaction `tx'` containing `tx` directing the funds difference to the aggregator's
address. This schema for paying an aggregator and thereby incentivising them to include your
incomplete transaction in the next block they produce is how tipping is expected to work.  

The schema works regardless of which aggregator receives `tx`, but only the aggregator who successfully submits 
a block that contains `tx'` (and gets included in the chain) will receive the "tip". This way, the transaction author 
can tip whoever's completed transaction makes it on-chain, likely the same user that is running the aggregator alongside 
a node whose turn it happened to be to produce the block. Note here that the aggregator is not yet a standardized 
piece of software, however, we assume that it would be capable of identifying incomplete transactions that are 
offering a tip. The criteria would be as follows: any sub-transaction that (1) consumes more ada than it produces, 
and (2) does not require a top-level script. As an alternative to (2), specific analysis of required top-level scripts
may determine that the sub-transaction is offering a tip *conditionally*, but investigating the details of this
approach is outside the scope of this CIP.

## Path to Active

Mainnet activation uses the [initial compatibility settings](#initial-compatibility-settings), with dynamic pricing disabled. Governance may enable dynamic pricing later, independently for each lane.

### Acceptance Criteria

The proposal is active when all of the following are true:

- [ ] CIP-164 (linear Leios) is active on mainnet, or one hard fork activates both CIP-164 and this mechanism.
- [ ] The formal ledger specification of the new rules is complete and merged upstream. The rules are: RB lane eligibility, fee settlement, the per-lane quote update, and the EB certificate threshold with the age escape.
- [ ] The Agda mempool specifications for Leios with urgency signalling are complete and merged upstream.
- [ ] Simulation or testnet evidence covers the reference-script and execution-unit branches of the EB threshold rule.
- [ ] A peer-reviewed node implementation of the mempool changes, the block production policy, and the ledger rules is available.
- [ ] An implementation-independent conformance test suite covers the new rules, and the node implementation passes it. Tests include the urgent default, admission at the standard quote without headroom, fallback and recovery, and RB and EB fee checks.
- [ ] Compatibility tests confirm that otherwise valid existing transactions omitting the lane field and offering the ordinary minimum fee remain admissible and RB-eligible under the initial settings, including when EB production is unavailable.
- [ ] Load tests on a public testnet use the recommended dynamic operating settings and replay a published synthetic workload with assigned value-decay profiles against a flat-fee comparator. The metrics and pass margins are declared before the tests run, and they include both a central measure and a 95th-percentile measure of urgent-class inclusion delay in blocks. Under congestion, urgent-class results improve by at least the declared margins. At low and trickle load, standard-class and overall results stay within the declared regression bounds, and those bounds cover the 95th-percentile standard-class delay as well as its mean.
- [ ] An independent audit of the specification, the implementation, and the incentives analysis is published. Material findings from the audit are resolved.
- [ ] Wallets and transaction-construction libraries support the new lane-choice field and set posted fees from the current lane quotes.
- [ ] The community agrees on the initial values of the protocol parameters, consistent with [Initial compatibility settings](#initial-compatibility-settings).
- [ ] A hard fork enables the mechanism on mainnet.

### Implementation Plan

The work items, in approximate order:

- [ ] Merge the ledger and mempool specifications into their upstream repositories.
- [ ] Extend the experimental evidence to the reference-script and execution-unit branches of the EB threshold.
- [ ] Write a node-level technical specification, coordinated with the CIP-164 node work.
- [ ] Implement the changes in `cardano-node`, integrated with the linear Leios implementation.
- [ ] Develop implementation-independent conformance tests for the initial settings and independent activation of each lane's pricing, aligned with the CIP-164 blueprint work.
- [ ] Update wallets and libraries for the new CDDL fields.
- [ ] Publish the synthetic testnet workload, the metrics, and the pass margins. Then run compatibility and load tests on a Leios testnet, and compare the load-test results with the declared margins.
- [ ] Audit the specification, the implementation, and the incentives analysis.
- [ ] Schedule the hard-fork activation with, or after, the linear Leios rollout, using the initial compatibility settings.

## Versioning

Transaction urgency signalling changes the rules by which transactions are admitted to Ranking Blocks under linear Leios. Where this affects ledger validation, transaction format, fee calculation, or block validity, it requires a new major protocol version and a new ledger era, and [CIP-84](../CIP-0084) applies.

A hard-fork event enables the mechanism, either as part of the linear Leios hard fork or in a later hard fork. Incompatible changes require a successor CIP and a subsequent protocol version.

### Relationship to CIP-183: conflict-based fee priority

[CIP-183](https://github.com/cardano-foundation/CIPs/pull/1178) proposes a node-local replacement policy for transactions that conflict over spent or reference UTxOs. This CIP addresses a different scarcity: timely block inclusion under linear Leios. CIP-183 affects mutually conflicting transactions while leaving uncontested traffic under FIFO; this CIP assigns transactions to standard or urgent delivery paths and adjusts protocol quotes from lane utilisation. CIP-183 therefore does not provide a general urgency signal, while this CIP does not auction access to contested UTxOs.

The proposals could coexist in principle, but their current specifications cannot simply be layered. CIP-183 compares a fee that the winning transaction pays. Here the posted fee is also charged in full, so refundable headroom no longer stands in the way of comparing fees. The obstacle is the mempool: the reference policy in this CIP rejects an incoming urgent transaction when admitting it would evict a conflicting standard transaction, whereas such eviction is CIP-183's defining operation.

A combined design would need to define cross-lane replacement rules, descendant handling, fee settlement, and the point at which a transaction committed to an Endorser Block can no longer be replaced. CIP-183 is therefore neither a dependency nor an alternative to this proposal. It is related work on a separate fee-market dimension, and the experimental and prototype evidence in this CIP does not evaluate the combined mechanism.

### If the linear Leios mechanism changes

If a future linear Leios revision permits a certificate-bearing RB to also carry a transaction payload, the effective capacity for urgent-lane transactions increases.

Under this CIP, only urgent-paying transactions can enter a direct RB payload. Because of this rule, the change can only increase urgent-lane throughput. If the added capacity is not used, urgent-lane throughput does not change.

The change also decreases the opportunity cost of EB certification. As a result, a revision can relax or remove the announcement threshold and the age escape.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
