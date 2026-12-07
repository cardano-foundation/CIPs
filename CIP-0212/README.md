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

Using execution costs as an approval signal leaves the action ID ambiguous. A
different governance action could enact the same model. The application must
also trust a multisig to maintain the lifespan used to set proposal deadlines,
because scripts cannot read the ledger's governance-action lifetime directly.

## Specification

### Scope

The field covers all enactable actions under [CIP-1694](../CIP-1694/README.md):
protocol parameter changes, hard fork initiations, committee updates, motions of
no confidence, new constitutions, and treasury withdrawals. Information actions
do not enact.

### Ledger state

Add a `Set GovActionId` to governance state. At each epoch transition under the
new rules, insert the IDs of all actions whose enactment takes effect. In the
reference implementation, these are the keys of `enactedActions` returned by
[`proposalsApplyEnactment`][apply-enactment] and committed by the
[`EPOCH` rule][epoch-enactment]. Do not insert pending ratification results,
expired actions, or actions removed because a competing action enacted.

Retain IDs when later actions enact, including every action enacted at the same
boundary. The baseline stores only IDs; action contents and parent links are not
added. Include the set in ledger-state serialization and snapshots, and restore
it with the rest of the state on rollback.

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

Checking `required_enactments` for both values of `is_valid` follows the
[Dijkstra change](https://github.com/IntersectMBO/cardano-ledger/commit/a25d056f592b7f8ef16ea9f2536e36272fd48368)
that moved [Conway’s `current_treasury_value` check][treasury-check] before the validity branch.

### Plutus script context

In the new Plutus ledger language version, `TxInfo` carries the body's
declaration as a list.

```haskell
txInfoRequiredEnactments :: [GovernanceActionId]
```

For each compatible script, copy the IDs from the body in which it executes
into the Plutus Data list in CBOR array order, using the existing
`GovernanceActionId` encoding. Omission produces an empty list even if another
body declares requirements.

A compatible top-level guard also sees each child's list in the corresponding
`SubTxInfo` entry of `txInfoSubTxs`. Apply the same order and omission rules to
each entry. Together with the top-level list, these entries give the guard every
declaration in the batch. See [CIP-0118's script context](../CIP-0118/README.md#txinfo).

#### Enriched context — open design question

A desirable extension would let contracts inspect the original proposal contents
alongside proof of enactment. If adopted, it would replace the baseline list with:

```haskell
txInfoRequiredEnactments :: Map GovernanceActionId ProposalProcedure
```

For each body, emit one map entry per declared ID in the same order as its
baseline list. Each ID maps to its authenticated original proposal. Omitting
the field produces an empty map for that body. The same translation applies to
each child's entry in a top-level guard's context.

Values use the existing Plutus `ProposalProcedure` representation: the original
deposit, return credential, and governance action. Metadata anchors are omitted,
as in the existing [`transProposal` translation][proposal-translation]. The map
would use Plutus Data map encoding with the existing key and value encodings;
this requires no new UPLC primitive.

The enriched context uses the same phase-1 membership check, including when
`is_valid = false`. How to store and authenticate proposal contents for an
enacted ID remains open for review. The baseline can activate independently of
this extension. Empty initialization at activation and the exclusion of
pre-activation enactments apply to either design.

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

Starting with an empty set keeps activation independent of historical enactment
data.

In the baseline, each body's declaration fixes the list supplied to its scripts.
Ledger state determines whether the batch meets those requirements. The enriched
context would also require authenticated proposal contents for those IDs.

### Lookup and storage costs

A balanced [Haskell `Set`][set-complexity] supports membership checks in
`O(log N)` time, where `N` is the number of enacted IDs. For `k` IDs supplied
across all bodies in a batch, checking membership takes `O(k log N)` time
without scanning history. Transaction and block size limits bound `k`, but
validation costs must be benchmarked for large histories and transactions
filled with IDs, including unsuccessful lookups.

The set grows permanently with actual enactments. Submitting a proposal or
requiring an ID does not add an entry. Each entry stores a 32-byte transaction
hash and an action index, plus encoding and data-structure overhead. All full
validating nodes bear the storage cost; an in-memory set also increases RAM use
and snapshot read/write costs. There is no pruning rule.

The refundable `govActionDeposit` and the approval required for enactment limit
growth. Locking the deposit also carries an opportunity cost, including forgone
staking rewards during the lock. This is an economic barrier to abuse, not a
direct payment for storage or a bound on its lifetime cost. The deposit is an
updatable protocol parameter, and rewards are funded from [reserves and
transaction fees][reward-funding]. This CIP adds no storage fee.

### Supplying proposal contents

The existing ledger removes enacted proposal records from active proposal
storage. Their full records are available in the `enactedActions` result of
[`proposalsApplyEnactment`][apply-enactment] at the enactment transition, but the
baseline's permanent ID set cannot reconstruct those contents later.

Reviewers are invited to help choose a practical source of authenticated values
for the enriched context. The following approaches remain open:

| Approach | Benefit | Additional work or cost |
| --- | --- | --- |
| Retain enacted proposal records | Direct lookup and reuse of proposal translation; consuming transactions supply only IDs | Permanent storage of variable-size records |
| Retain a content hash per enacted ID | Fixed-size commitment per ID; consuming transactions supply proposal witnesses | Witness encoding, hashing, verification, and transaction data |
| Retain only enacted IDs | Preserves the baseline state representation | Authenticate supplied original transaction bodies against the transaction hash and select proposals by index; historical encodings and transaction size need consideration |

A governance action ID identifies a transaction and a proposal index. Supplying
a proposal record alone does not establish its association with that ID.

Existing proposal translation and Plutus Data maps can be reused. Each design
must make the same authenticated values available to context construction and
execution-budget estimation. The ID-only storage estimates above also do not
cover proposal payloads. A transaction containing a small set of IDs may resolve
to substantially more data, so context construction and resource accounting need
separate review.

### Compatibility

A body may declare `required_enactments` when it uses only key witnesses or
when it runs older Plutus scripts otherwise eligible under the ledger's
transaction and batching rules. Translate each script's context for its ledger
language version. Older contexts omit the field even when their body declares
it. Phase 1 enforces the declaration independently of whether any script reads it.

### Open Questions

- Assign the transaction-body key and activation protocol version.
- Select the Plutus ledger language version and field positions in `TxInfo`
  and `SubTxInfo`.
- Would limiting `required_enactments` to top-level bodies materially simplify
  implementation or validation? If so, would that benefit justify giving up a
  sub-transaction signer’s ability to require enactment directly?
- Should the desired enriched context be adopted, and which storage and
  authentication approach should supply the original proposal contents?
- If adopted, how should context construction, node queries, and off-chain
  execution-budget estimation obtain the same authenticated proposal data?
- What limits or fees should cover resolved proposal sizes and context
  construction if the enriched context is adopted?
- If an ID passes the membership check, how should the enriched context handle
  unavailable or mismatched proposal data when `is_valid = false`?

These choices, community review, and an implementation commitment are pending.
The enrichment questions are conditional on adopting that extension.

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
      large history sizes and maximum transaction and block sizes.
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
  `[C, A]` in one child. Omit the field in a second child. Compatible scripts
  see `[B, A]`, `[C, A]`, and `[]` respectively. A compatible top-level guard
  also sees `[C, A]` and `[]` in the corresponding `SubTxInfo` entries.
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

If the enriched context is adopted, additional validation must cover:

- For every enactable action type, each ID maps to its original proposal and
  the encoded keys match the baseline list element for element. Check both
  permutations with and without tag 258. Omission produces an empty map.
- For IDs that pass the membership check, exercise the selected authentication
  design with missing, mismatched, and forged proposal data on both validity
  branches.
- Identical proposal values after replay, snapshot restoration, and restart;
  rollback of the selected chain's enactments and any retained proposal data.
- Large resolved contexts, context-construction costs, and agreement between
  off-chain execution-budget estimates and ledger evaluation.

### Implementation Plan

1. Obtain Plutus and Ledger review and resolve the version and encoding
   assignments above.
2. Add the enacted set, empty-set initialization at the hard fork, epoch-transition
   updates, and state codecs for persistence and snapshots.
3. Extend both body codecs and check every declaration in phase 1 before
   applying either validity branch.
4. Translate each body's declaration in the Plutus interface, including the
   per-child entries for top-level guards. Update the Plutus specification and
   implementation, node queries, transaction builders, and script libraries.
5. Add test vectors, integration tests and benchmarks; verify empty initialization,
   subsequent enactment tracking, and snapshot/replay agreement on a test network.
6. Release the node and Plutus changes, then activate through a hard fork enabling
   the selected protocol version and new Plutus ledger language version.

## References

- [CIP-0001: CIP Process](../CIP-0001/README.md).
- [CIP-0035: Plutus Core Evolution](../CIP-0035/README.md).
- [CIP-0084: Cardano Ledger Evolution](../CIP-0084/README.md).
- [CIP-0118: Nested Transactions](../CIP-0118/README.md).
- [CIP-1694: A First Step Towards On-Chain Decentralized Governance](../CIP-1694/README.md).
- Reference ledger source below is pinned to commit
  [`d2e02427567ae650677ebf2e9c17f2a5e69c0dd4`][ledger-baseline].

[cost-model-workaround]: https://github.com/Anastasia-Labs/aiken-design-patterns/pull/31
[ledger-baseline]: https://github.com/IntersectMBO/cardano-ledger/tree/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4
[apply-enactment]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Governance/Proposals.hs#L492-L560
[epoch-enactment]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/Epoch.hs#L318-L329
[required-signers]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/cddl/data/conway.cddl#L621-L623
[ordered-set-encoding]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/cddl/data/conway.cddl#L429-L431
[treasury-check]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/Ledger.hs#L375-L379
[proposal-translation]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/TxInfo.hs#L732-L742
[set-complexity]: https://hackage-content.haskell.org/package/containers-0.8/docs/Data-Set.html
[reward-funding]: https://docs.cardano.org/about-cardano/learn/pledging-rewards

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
