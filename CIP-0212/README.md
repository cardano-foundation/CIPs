---
CIP: 212
Title: Plutus Core Required Governance Enactments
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

Top-level and sub-transaction bodies may each declare `required_enactments`.
During phase 1 the ledger checks every declared governance action ID against a
permanent set of enacted actions. Compatible Plutus scripts can read the IDs
declared in their own body. The set starts empty at activation and records
enactments processed under the new rules.

## Motivation: Why is this CIP necessary?

Plutus scripts cannot directly check whether a governance action has enacted.
Requiring enactment in the transaction body lets a contract verify it and perform
its operation in one transaction, even after later actions in the same category
enact.

For proposals submitted in the transaction, contracts can require that a parent
action has enacted rather than remaining pending.

Like required signers, the field declares requirements that the ledger checks and
makes available to scripts.

A signer can require action `A` when signing a sub-transaction that pays from a
key-owned input. Any batch builder can include the signed payment without
repeating `A` in the top-level body or adding a guard. Changing the requirement
would invalidate the signature.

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
do not enact.

### Ledger state

Governance state holds a set of enacted action IDs. At each epoch transition
under the new rules, insert the ID of every action whose enactment takes effect
at that boundary. Exclude pending ratification results, expired actions, and
actions removed because a competing action enacted.

Retain IDs when later actions enact. The set stores only IDs, without action
contents or parent links. Include it in ledger-state serialization and snapshots,
and restore it with the rest of the state on rollback.

A top-level transaction and its sub-transactions, if any, form a batch. Validate
every body against the enacted set immediately before applying the batch, after
any epoch transition due for its block.

### Initialization

The hard-fork transition initializes the set to empty. From that point, insert
only IDs whose enactment is processed under the new rules. Actions enacted before
activation are not added, and their IDs fail membership checks. No historical
snapshot or retrieval of pre-activation enactments is required.

An action proposed or ratified before activation is included if its enactment is
processed under the new rules.

### Transaction-body field

Insert `enactment_fields` into both the top-level `transaction_body` map and the
`sub_transaction_body` map defined by [CIP-0118](../CIP-0118/README.md#cddl).
Key `30` is a placeholder. The field uses the ledger's
[nonempty ordered set][ordered-set-encoding] of `gov_action_id`, with the same
tagged and untagged array forms as [required signers][required-signers].
See [enactment.cddl](./enactment.cddl).

```cddl
enactment_fields = (
  ? 30 : required_enactments
)

required_enactments = nonempty_oset<gov_action_id>

nonempty_oset<a0> = #6.258([+ a0]) / [+ a0]

gov_action_id = [
  transaction_id : transaction_id,
  gov_action_index : uint .size 2
]

transaction_id = bytes .size 32
```

A body that omits the field imposes no enactment requirement. A present
field must contain at least one action ID. Empty collections, `nil`, malformed
IDs, and duplicate IDs within one body are always rejected. Different bodies
may require the same ID. The field does not assert that an action is the latest
or that another action has not enacted.

### Phase-1 validation

Check every ID declared by the top-level body and by each sub-transaction body
for both `is_valid = true` and `is_valid = false`. If any ID is absent from the
enacted set, report the missing IDs and reject the entire batch in phase 1,
before any collateral is collected. The same rule applies to key-only bodies
and bodies that run otherwise eligible older Plutus scripts.

### Plutus script context

In the new Plutus ledger language version, each body's `TxInfo` carries its own
declaration as a list.

```haskell
txInfoRequiredEnactments :: [GovernanceActionId]
```

For each compatible script, copy the IDs from the body in which it executes
into the Plutus Data list in CBOR array order, using the existing
`GovernanceActionId` encoding. Omission produces an empty list even if another
body declares requirements.

A compatible top-level guard sees the top-level body's list and one list per
child, in sub-transaction order. A child that omits the field contributes an
empty list. See [CIP-0118 for guard visibility](../CIP-0118/README.md#required-top-level-guards)
and [CIP-0195 for the proposed context layout][v4-context].

The ID list can activate independently of the [optional proposal map](#supplying-proposal-contents).

### Repeated reads and availability

Recorded IDs remain available after newer actions enact and can be required
repeatedly. Contracts can enforce single use through their own state. A rollback
removes enactments that are no longer part of the selected chain.

### Versioning and activation

This ledger-script interface change requires a hard fork and a new Plutus ledger
language version under [CIP-0035](../CIP-0035/README.md).

After activation, changes to the specified encoding or validation rules require a
new CIP that supersedes this one. The replacement CIP must define its protocol
activation and any further ledger language change.

From the activating protocol version onward, nodes must support body codecs,
phase-1 membership checks, and context translation for both top-level and
sub-transaction bodies. The hard-fork transition initializes the enacted set
as specified above.

## Rationale: How does this CIP achieve its goals?

Retaining enacted IDs keeps proofs available after subsequent enactments and
covers treasury withdrawals, which have no stored proposal root. This requires
permanent state beyond the latest roots currently retained by the ledger.
Starting empty avoids a dependency on historical enactment data. The reference
ledger already identifies the enacted IDs as the keys of `enactedActions` at
the epoch boundary. See [`proposalsApplyEnactment`][apply-enactment] and the
[`EPOCH` rule][epoch-enactment].

Checking membership for both values of `is_valid` follows Dijkstra's treatment
of `current_treasury_value`. See [the Conway check][treasury-check] and
[the change that moved it before the validity branch](https://github.com/IntersectMBO/cardano-ledger/commit/a25d056f592b7f8ef16ea9f2536e36272fd48368).

### Lookup and storage costs

A [balanced set][set-complexity] checks the `k` IDs declared across a batch
against `N` enacted IDs in `O(k log N)` time. Transaction and block size limits
bound `k`. Only enactment grows the set. Each entry adds a 32-byte transaction
hash and an action index, plus storage overhead. Full nodes retain every entry,
increasing snapshot costs and, for an in-memory set, RAM use.

Governance approval and the refundable `govActionDeposit` limit growth.
Locking the deposit can mean forgoing staking rewards. Its amount is an
updatable protocol parameter. Full nodes bear the lifetime storage cost, and
this CIP adds no storage fee.

### Supplying proposal contents

Contracts could also inspect the original proposal if the script context
replaced each body's list with a Plutus Data map.

```haskell
txInfoRequiredEnactments :: Map GovernanceActionId ProposalProcedure
```

Each body would have one map entry per declared ID, encoded in declaration
order. Omission would yield an empty map. The same rules would apply to each
child in a top-level guard's context. The map would use the existing encodings
for IDs and their authenticated original proposals. Plutus exposes the deposit,
return credential, and governance action, and omits metadata anchors. See the
[proposal translation][proposal-translation]. The empty-set initialization and
phase-1 membership checks would also apply, including when `is_valid = false`.

The ledger has the original record at enactment and then removes it from active
storage. A later transaction that supplies a proposal must prove it belongs to
the declared ID. Three approaches are open for review.

| What the ledger retains | How the proposal would be verified and what it costs |
| --- | --- |
| Original proposal per enacted ID | Look it up directly. Transactions supply only IDs, but nodes store variable-size records permanently. |
| Content hash per enacted ID | Verify a transaction-supplied proposal against the stored hash. Each entry grows by a fixed amount, and transactions carry the witnesses. |
| Enacted IDs only | Verify the supplied original transaction body against the transaction hash in the ID, then select the proposal by index. Historical encodings and transaction size matter. |

A few IDs could resolve to large proposals. What limits or fees should cover
their size and the cost of building the context? How would node queries and
off-chain budget estimates obtain the same authenticated data as the ledger?
If an ID passes the membership check, how should validation handle missing or
mismatched proposal data when `is_valid = false`?

### Compatibility

A body may declare `required_enactments` when it uses only key witnesses or
when it runs older Plutus scripts otherwise eligible under the ledger's
transaction and batching rules. Translate each script's context for its ledger
language version. Older contexts omit the field even when their body declares
it. Phase 1 enforces the declaration independently of whether any script reads it.

### Open Questions

- Assign the transaction-body key and activation protocol version.
- Select the Plutus ledger language version and the position of
  `txInfoRequiredEnactments` in `TxInfo`.
- Would limiting `required_enactments` to top-level bodies materially simplify
  implementation or validation? If so, would that benefit justify giving up a
  sub-transaction signer’s ability to require enactment directly?
- Should the [proposal map](#supplying-proposal-contents) be adopted?

These choices, community review, and an implementation commitment are pending.

## Path to Active

### Acceptance Criteria

- [ ] Assign the body key, activation version, and Plutus context encoding.
- [ ] Implement the enacted set and its state codecs. Demonstrate body encoding,
      decoding, phase-1 checks, and context translation for both top-level and
      sub-transaction bodies.
- [ ] Verify empty-set initialization at activation and accumulation of enactments
      processed under the new rules.
- [ ] Update the `plutus` repository's interface specification and implementation.
- [ ] Provide node queries for membership of supplied IDs and support in external
      transaction builders and script libraries.
- [ ] Publish encoding vectors and pass ledger integration tests covering the
      cases below.
- [ ] Benchmark lookup, memory, snapshot size, and snapshot read/write costs at
      large history sizes and maximum transaction and block sizes. Include
      successful and unsuccessful lookups in transactions filled with IDs.
- [ ] Implementation present within block producing nodes used by 80%+ of stake.
- [ ] Activate the protocol change on Cardano mainnet.

Required test cases:

- At each level, test omission and both accepted set encodings. On both
  validity branches, reject empty collections, `nil`, malformed IDs, and
  duplicate IDs within a body.
- Sign a sub-transaction that pays from a key-owned input and requires `A`.
  Have an independent builder include it in a key-only batch whose top-level
  body omits the field. The batch passes with `A` enacted and fails in phase 1
  with `A` missing. Removing the declaration invalidates the child's signature.
  Verify the same two membership outcomes for a key-only top-level payment.
- With `A`, `B`, and `C` enacted, require `[B, A]` at the top level and
  `[C, A]` in the first child. Omit the field in the second child. Compatible
  scripts see their own body's list. The top-level guard sees `[B, A]` for
  itself and `[C, A]` and `[]` for the children, in that order.
- In an otherwise eligible mixed-version batch, declare IDs in both the
  top-level body running an older script and a child running a compatible
  script. Check that the older context omits the field and the child's context
  contains its declared IDs. An unmet requirement in the older script's body
  still fails phase 1.
- For each value of `is_valid`, add a missing ID to otherwise satisfied
  requirements, first in the top-level body and then only in a child. In all
  four cases, phase 1 rejects the whole batch and reports the missing ID. With
  all IDs enacted, an otherwise admissible phase-2-invalid batch follows the
  usual collateral rule.
- Require the same enacted IDs in two orders, `[A#1, B#0, A#0]` and
  `[B#0, A#0, A#1]`, where `A` and `B` are distinct transaction hashes and the
  number after `#` is the action index. With `is_valid = true`, test each order
  with and without tag 258 at both body levels. In each case, the membership
  check passes and `txInfoRequiredEnactments` lists the IDs in the supplied order.
- Every enactable action type, including treasury withdrawals; repeated reads and
  reads after subsequent enactments; all actions enacted at the same boundary
  under the new rules remain available.
- Merely proposed or ratified actions, expired actions, removed competitors,
  information actions and unknown IDs fail membership checks; pending ratification
  and pulser progress do not add IDs.
- Empty-set initialization at activation; pre-activation enactments fail membership
  checks; enactments processed under the new rules accumulate, including actions
  proposed or ratified before activation.
- Equivalent results after replay, snapshot restoration, restart, and rollback,
  including removal of enactments from an abandoned branch.

If the proposal map is adopted, verify that each value is the original proposal
and that the encoded keys match the baseline list for both encodings and orders.
Check that omission yields an empty map. Cover every enactable action type and
repeat the replay, snapshot, restart, and rollback tests for retained proposal data.
Test missing, mismatched, and forged data for enacted IDs on both validity
branches. Measure context-construction costs for large proposals and compare
off-chain budget estimates with ledger evaluation.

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
[epoch-enactment]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/Epoch.hs#L318-L329
[required-signers]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/cddl/data/conway.cddl#L621-L623
[ordered-set-encoding]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/cddl/data/conway.cddl#L429-L431
[treasury-check]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/Ledger.hs#L375-L379
[proposal-translation]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/TxInfo.hs#L732-L742
[set-complexity]: https://hackage-content.haskell.org/package/containers-0.8/docs/Data-Set.html

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
