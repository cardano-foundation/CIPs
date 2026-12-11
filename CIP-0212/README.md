---
CIP: 212
Title: Plutus Core Required Governance Outcomes
Category: Plutus
Status: Proposed
Authors:
    - keyanm <keyanmaskoot@gmail.com>
    - Philip DiSarro <phil@midgardlabs.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1326
Created: 2026-09-28
License: CC-BY-4.0
---

## Abstract

This CIP proposes an optional `required_governance_outcomes` field for top-level
and sub-transaction bodies. Starting at activation, the ledger permanently records
the ID and outcome of each concluded governance action except information actions.
A body can require that an action enacted (`true`) or concluded without enactment
(`false`). Phase 1 checks each declared outcome against the record. Compatible
Plutus scripts can read their own body's requirements.

## Motivation: Why is this CIP necessary?

Plutus scripts cannot directly check how a governance action concluded. A
contract could release funds if a proposal enacts or refund its contributors if
the proposal expires or a competing branch enacts. Both branches must wait while
the proposal is pending. Recording the outcome lets the contract check it and
spend the funds in one transaction, even after later actions in the same category
enact. A contract submitting a proposal can also require that its parent has
enacted.

A transaction body can require a signature by listing a key credential in its
[`guards` field][guards]. Similarly, `required_governance_outcomes` declares which
outcome a transaction requires for each action it names.

For a payment from a key-owned input, the signer can require action `A` to have
enacted by declaring `A → true` in the body they sign. For a refund, they can
declare `A → false`. This works for both top-level transactions and
sub-transactions. Changing either the ID or the flag invalidates the signature.

A batch builder can include the signed sub-transaction without repeating the
requirement in the top-level body or adding a guard.

### Existing cost-model workaround

In one transaction, an application registers its proposal in a shared list and
submits a CIP-1694 parameter change to raise or lower the cost of a rarely used
Plutus builtin by one unit. To mint a `PASS` token before expiry, the validator
reconstructs the transaction body and script-data hash to verify that the full
proposed cost model is in effect. The application burns the token to authorize
its operation. See [Aiken Design Patterns PR #31][cost-model-workaround].

Using execution costs as an approval signal leaves the action ID ambiguous.
While unlikely, a different governance action could enact the same model. The
application must also trust a multisig to maintain the lifespan used to set
proposal deadlines, because scripts cannot read the ledger's governance-action
lifetime directly.

## Specification

### Scope

The field covers all enactable actions under [CIP-1694](../CIP-1694/README.md):
protocol parameter changes, hard fork initiations, committee updates, motions of
no confidence, new constitutions, and treasury withdrawals. Information actions
do not enact. Information actions never enter the outcome map, so a requirement
naming one fails for either Boolean value.

### Ledger state

Governance state holds a permanent map from governance action ID to Boolean.
A covered action concludes at the epoch boundary that removes it from the live
proposals. For each covered action removed under the new rules, insert one entry
according to the reason for removal.

| What happened at the boundary | Recorded value |
| --- | --- |
| The action enacted. | `true` |
| The action expired, or the ledger removed it because an ancestor expired. | `false` |
| The ledger pruned the action, or the branch containing it, when a competing action enacted. | `false` |

A pending action has no entry, including while its ratification result awaits
application. A recorded `false` certifies that the action concluded and conveys
no information about its vote tally.

Store only the ID and Boolean. Retain each entry and its value across subsequent
epoch transitions. Include the map in ledger-state serialization and snapshots,
and restore it with the rest of the state on rollback.

A top-level transaction and its sub-transactions, if any, form a batch. Validate
every body against the same outcome map immediately before applying the batch,
after any epoch transition due for its block.

### Initialization

Under the proposed rule, the hard-fork transition initializes the map to empty.
From that point, insert only the IDs and outcomes of covered actions that
conclude under the new rules.
Actions that concluded before activation are not added, and their IDs fail
checks for either outcome. No historical snapshot or retrieval of pre-activation
outcomes is required.

A covered action proposed or ratified before activation is included if its
enactment, expiry, or pruning is processed under the new rules.

Whether to seed the map with the current proposal root IDs at activation remains
an [open question](#open-questions).

### Transaction-body field

Insert `governance_outcome_fields` into both the top-level `transaction_body`
map and the `sub_transaction_body` map defined by [CIP-0118](../CIP-0118/README.md#cddl).
Key `30` is a placeholder. The field is a nonempty CBOR map keyed by
`gov_action_id`, as in Dijkstra's [voting procedures][voting-procedures].
See [governance-outcomes.cddl](./governance-outcomes.cddl).

```cddl
governance_outcome_fields = (
  ? 30 : required_governance_outcomes
)

required_governance_outcomes = {+ gov_action_id => bool}

gov_action_id = [
  transaction_id : transaction_id,
  gov_action_index : uint .size 2
]

transaction_id = bytes .size 32
```

A body that omits the field imposes no outcome requirement. If present, the map
must contain at least one well-formed ID and a native CBOR Boolean for each ID.
Reject an empty map, `nil`, malformed IDs, non-Boolean values, and duplicate
IDs within a body, even when their values agree. Entries may appear in any order.
Different bodies may declare the same ID.

### Phase-1 validation

For every `(id, expected)` declared by any body, the history must contain
`id` with value `expected`. An absent ID fails both expectations. If any check
fails, report the missing IDs and mismatched outcomes and reject the entire batch
in phase 1 before collateral collection. Apply this check for both values of
`is_valid`, including for key-only bodies and bodies that run otherwise eligible
older Plutus scripts.

For example, suppose a sub-transaction declares `A → false` and the batch has
`is_valid = false`. If `A` is pending or enacted, phase 1 rejects the batch.
If `A` has a recorded `false` and all other requirements pass, the usual
collateral rules apply. If another body in the batch declares `A → true`, the
two requirements can never pass together.

### Plutus script context

For scripts using the new Plutus ledger language, `TxInfo` exposes the outcome
requirements declared in the body where the script executes.

```haskell
txInfoRequiredGovernanceOutcomes :: Map GovernanceActionId Bool
```

Translate the entries to a Plutus Data map in ascending ledger key order
(transaction ID bytes lexicographically, then action index numerically), as for
[governance votes][vote-translation]. Use the existing `GovernanceActionId` and
`Bool` encodings. The Boolean is `Constr 0 []` for `False` and `Constr 1 []`
for `True`. Omission produces an empty map.

A refund script can require that looking up `A` yields `Just False`. Phase 1
has verified that outcome. A lookup yielding `Nothing` means this body made no
declaration about `A`.

In a top-level guard's `TxInfo`, the field contains only the top-level body's
requirements. To read the children's declarations, the guard traverses
`topTxInfoSubTransactions` in sub-transaction order and reads
`txInfoRequiredGovernanceOutcomes` from each child's `TxInfo`. A child that
omits the field contributes an empty map. This follows the
[guard visibility rules in CIP-0118](../CIP-0118/README.md#required-top-level-guards)
and the [V4 guard layout proposed in CIP-0195][v4-context].

A version that also [supplies the original proposal](#supplying-proposal-contents)
would let a script verify, for example, the recipient and amount of an enacted
treasury withdrawal.

### Versioning and activation

This CIP targets a hard fork after Dijkstra. Adding a field to
`TxInfo` changes the ledger-script interface, so exposing the field to scripts
at that fork requires a new Plutus ledger language under
[CIP-0035](../CIP-0035/README.md).

After activation, changes to the specified encoding or validation rules require a
new CIP that supersedes this one. The replacement CIP must define its protocol
activation and any further ledger language change.

From the activating protocol version onward, nodes must support body codecs,
phase-1 outcome checks, and context translation for both top-level and
sub-transaction bodies. The hard-fork transition initializes the outcome map
as specified in [Initialization](#initialization).

## Rationale: How does this CIP achieve its goals?

Keeping each outcome makes it available after subsequent enactments and covers
actions such as treasury withdrawals, which have no stored proposal root.
Both the proposed empty map and the alternative of seeding current root IDs
can be initialized from the ledger state at the fork. The reference ledger
already returns the records needed at each epoch
boundary. After filtering out information actions, take the IDs in
`enactedActions` as `true` and those in `expiredActions` and
`removedDueToEnactment` as `false`. These collections include the descendants
removed with an expired or competing proposal. See
[`proposalsApplyEnactment`][apply-enactment] and the [`EPOCH` rule][epoch-outcomes].

Checking outcomes for both values of `is_valid` follows Dijkstra's treatment
of `current_treasury_value`. See [the Conway check][treasury-check] and
[the change that moved it before the validity branch](https://github.com/IntersectMBO/cardano-ledger/commit/a25d056f592b7f8ef16ea9f2536e36272fd48368).

### Lookup and storage costs

A balanced map checks the `k` requirements declared across a batch against
`N` recorded outcomes in `O(k log N)` time. Transaction and block size limits
bound `k`. Each entry adds a 32-byte transaction hash, an action index, and a
Boolean. The flag carries one bit of information. Its physical size and the
per-entry overhead depend on the implementation. Full nodes retain every entry,
increasing snapshot costs and, for an in-memory map, RAM use.

The [ten-year node overhead estimate](./node-overhead.md) projects storage growth
from mainnet governance history and measures in-memory lookup time for a 16 KiB
transaction filled with outcome requirements.

Every concluded non-information action grows the history. A proposal can receive
zero votes, expire, leave a permanent entry, and have its deposit refunded.
The existing transaction fee and deposit rules apply. Submitters lock the
refundable `govActionDeposit`, an updatable protocol parameter, and can forgo
staking rewards while it is locked. Full nodes bear the lifetime storage cost.

### Supplying proposal contents

As an option for review, the context could also expose the authenticated
original proposal alongside each verified outcome.

```haskell
txInfoRequiredGovernanceOutcomes :: Map GovernanceActionId (Bool, ProposalProcedure)
```

The extension would use the same per-body keys, ordering, initialization, and
phase-1 outcome checks as the Boolean map. Plutus exposes the deposit, return
credential, and governance action from the original proposal and omits metadata
anchors. See the [proposal translation][proposal-translation].

The ledger has the original record at conclusion and then removes it from active
storage. A later transaction that supplies a proposal must prove it belongs to
the declared ID. Three approaches are open for review.

| What the ledger retains | How the proposal would be verified and what it costs |
| --- | --- |
| ID, outcome, and original proposal | Look up the proposal directly. Transactions declare only IDs and expected outcomes, but nodes store variable-size proposals permanently. |
| ID, outcome, and proposal content hash | Verify a transaction-supplied proposal against the stored hash. Each entry grows by a fixed amount, and transactions carry the witnesses. |
| ID and outcome only | Verify the supplied original transaction body against the transaction hash in the ID, then select the proposal by index. Historical encodings and transaction size matter. |

If root seeding is adopted, each inherited root supplies an enacted action ID.
The first two approaches would need an authenticated source for that proposal
or its content hash at activation. The third could verify the original
transaction body when a later transaction supplies it.

A few IDs could resolve to large proposals. What limits or fees should cover
their size and the cost of building the context? How would node queries and
off-chain budget estimates obtain the same authenticated data as the ledger?
If the required outcome matches, how should validation handle missing or
mismatched proposal data when `is_valid = false`?

### Compatibility

A body may declare `required_governance_outcomes` when it uses only key
witnesses or when it runs older Plutus scripts otherwise eligible under the
ledger's transaction and batching rules. Translate each script's context for its
ledger language version. Older contexts omit the field even when their body
declares it. Phase 1 enforces the declaration independently of whether any
script reads it.

### Open Questions

- Should the ledger seed the outcome map at activation with a `true` entry for
  each populated proposal root? With the proposed empty initialization, inherited
  root IDs have no corresponding entries in the outcome map. Each later enactment
  that installs a root records the same ID in two places, both as the current
  proposal root and as a `true` entry in the outcome map. Seeding would give
  inherited roots that same representation.
- Would limiting `required_governance_outcomes` to top-level bodies materially
  simplify implementation or validation? If so, would that benefit justify giving
  up a sub-transaction signer’s ability to require an outcome directly?
- Should the context expose outcomes only, as proposed, or also supply original
  proposal contents? If it includes proposal contents, which of the
  [three alternatives](#supplying-proposal-contents) should be adopted?

These choices, community review, and an implementation commitment are pending.

## Path to Active

### Acceptance Criteria

- [ ] Assign the body key, activation version, and position of the new `TxInfo` field.
- [ ] Implement the outcome map and its state codecs. Demonstrate body encoding,
      decoding, phase-1 checks, and context translation for both top-level and
      sub-transaction bodies.
- [ ] Verify that the outcome map at activation contains exactly the entries
      specified by the [initialization rule](#initialization). At subsequent epoch
      transitions, check enactment, expiry, and pruning of competing branches and
      descendants, including for proposals submitted before activation. Check
      that information and pending actions have no entries and that earlier
      outcomes survive subsequent transitions, snapshot restoration, and replay.
- [ ] Test matching, missing, and mismatched outcomes for both `is_valid` values.
      Cover key-only bodies, older scripts, repeated and conflicting requirements
      across bodies, collateral handling, and per-body guard visibility.
- [ ] Update the `plutus` repository's interface specification and implementation.
- [ ] Provide node queries that distinguish `true`, `false`, and no entry for
      supplied IDs. Support the outcome field in transaction builders and script libraries.
- [ ] Publish body and Plutus encoding vectors for both Boolean values, a mixed
      map in different wire orders, and omission. Include rejection cases for
      duplicate IDs, an empty map, malformed IDs, and non-Boolean values.
      Pass ledger integration tests for the specified rules.
- [ ] Benchmark lookup, memory, snapshot size, and snapshot read/write costs at
      large history sizes and maximum transaction and block sizes. Include
      matching, mismatched, and missing outcomes in transactions filled with
      requirements, and histories dominated by `false` entries.
      If proposal contents are adopted, benchmark context construction for large
      proposals and compare off-chain budget estimates with ledger evaluation.
- [ ] Implementation present within block producing nodes used by 80%+ of stake.
- [ ] Activate the protocol change on Cardano mainnet.

### Implementation Plan

1. Obtain Plutus and Ledger review and resolve the version and encoding
   assignments above.
2. Implement the ledger rules, Plutus interface, node queries, and external tooling.
3. Run integration tests and benchmarks on a test network, including replay
   and snapshot restoration.
4. Release the node and Plutus changes and activate the new versions through a hard fork.

## References

- [CIP-0001: CIP Process](../CIP-0001/README.md).
- [CIP-0035: Plutus Core Evolution](../CIP-0035/README.md).
- [CIP-0084: Cardano Ledger Evolution](../CIP-0084/README.md).
- [CIP-0118: Nested Transactions](../CIP-0118/README.md).
- [CIP-0195: Data Encoding of Plutus V4 Ledger Types][v4-context].
- [CIP-1694: A First Step Towards On-Chain Decentralized Governance](../CIP-1694/README.md).
- Reference ledger source below is pinned to commit
  [`d2e02427567ae650677ebf2e9c17f2a5e69c0dd4`][ledger-baseline].

[cost-model-workaround]: https://github.com/Anastasia-Labs/aiken-design-patterns/pull/31
[v4-context]: https://cips.cardano.org/cip/CIP-0195#plutus-v4-script-context-and-encoding-rules
[ledger-baseline]: https://github.com/IntersectMBO/cardano-ledger/tree/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4
[apply-enactment]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Governance/Proposals.hs#L492-L560
[epoch-outcomes]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Epoch.hs#L179-L199
[guards]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/cddl/data/dijkstra.cddl#L643
[voting-procedures]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/cddl/data/dijkstra.cddl#L647-L658
[vote-translation]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/TxInfo.hs#L717-L724
[treasury-check]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/Ledger.hs#L375-L379
[proposal-translation]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/TxInfo.hs#L732-L742

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
