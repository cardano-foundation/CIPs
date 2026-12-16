---
CIP: 175
Title: Stake Pool Hot Credentials
Category: Ledger
Status: Proposed
Authors:
    - Ryan Wiley <rian222@gmail.com>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1140
    - CIP-0151 PR: https://github.com/cardano-foundation/CIPs/pull/999
    - Post-Quantum Credential Migration (this CIP is a companion underneath it): https://github.com/cardano-foundation/CIPs/pull/1346
Created: 2026-01-22
License: CC-BY-4.0
---

## Abstract

Stake Pool Operators (SPOs) currently sign on-chain governance votes with pool
cold keys. This CIP introduces a new on-chain certificate that lets a pool cold
key authorize a hot credential for a stake pool. It also makes SPO vote
authorization explicit in the voter representation:

- `StakePoolVoter poolId Nothing` requires the pool cold key witness.
- `StakePoolVoter poolId (Just hotCred)` requires witnesses that satisfy
  `hotCred`, and the ledger verifies that `hotCred` matches the pool's
  currently authorized hot credential.

Hot credentials are defined as `Credential` values (key hash or
script hash), so native and Plutus script voting paths are supported. For each
`(govActionId, poolId)`, the ledger only needs to track the latest SPO vote and
whether it was cast as `Cold` or `Hot`. The proposal requires a future hard
fork for activation.

This CIP is also a companion CIP underneath the Post-Quantum Credential
Migration CIP ([CIP PR #1346][pq-migration]). For post-quantum readiness it lets a hot
credential be of any signature algorithm the ledger accepts for the pool hot
role, and lets a pool rotate its cold credential while keeping its Pool ID.
As an optional extension, it proposes a pool update certificate that changes
only the pool parameters it names.

## Motivation: Why is this CIP necessary?

CIP-1694 gave SPOs an on-chain voting role, but cold-key-only operation is
high-friction and increases operational risk because cold keys are meant to
remain offline.

Authorization for consensus-critical voting must be ledger-visible and
ledger-validated. Existing Calidus keys from CIP-0151 rely on transaction
metadata, but metadata is not the right substrate for on-chain voting.
A certificate-based design provides explicit state transitions,
deterministic validation, and consistent tooling semantics.

This CIP enables day-to-day governance operation through authorized hot
credentials while preserving cold-key voting. It does so with explicit voter
contents rather than by inferring authorization mode indirectly during witness
validation.

The same certificates are the natural place for a pool to move its keys to
post-quantum algorithms. Today a pool cannot replace its cold key without
registering a new pool, and every delegator would have to redelegate. A pool
that wants to protect its governance vote and its pool certificates against a
key-recovery attack on Ed25519 needs a hot credential under a post-quantum
algorithm and a way to rotate its cold credential under the same Pool ID. The
Post-Quantum Credential Migration CIP, #1346, relies on this CIP for both and defines no pool
certificate of its own. Cold-credential rotation also fixes a long-standing
problem with pool sales, where a buyer has to keep trusting the seller's cold
key.

## Specification

### Terminology

- **Pool cold key**: The Ed25519 key whose hash defines the Pool ID.
- **Pool ID**: The blake2b-224 hash of the pool cold verification key at
  registration. It does not change when the cold credential is rotated.
- **Cold credential**: The key hash credential whose witness authorizes pool
  certificates and cold votes for a pool. It is the pool cold key's hash until
  the pool rotates it (see Post-Quantum Readiness).
- **Accepted algorithm**: A signature algorithm whose status for a role is
  active or deprecated in the `acceptedAlgorithms` protocol parameter of
  #1346. The roles used here are pool hot and pool cold.
- **Hot credential**: A governance `Credential` authorized for a pool's
  governance voting role. It may be either a key hash credential or script hash
  credential.
- **SPO voter**: `StakePoolVoter !(KeyHash 'StakePool) (Maybe (Credential Hot))`.
- **Cold vote**: An SPO vote with `StakePoolVoter poolId Nothing`.
- **Hot vote**: An SPO vote with `StakePoolVoter poolId (Just hotCred)`.
- **Hot authorization map**: Ledger state map
  `poolGovHotCreds : Map PoolId Credential`.
- **Vote source**: Authorization source for a recorded SPO vote:
  `Cold | Hot`.

### Certificate Semantics

This CIP introduces one new stake-pool governance certificate:

- `AssignStakePoolHotCredential(poolId, hotCredOpt)`

`hotCredOpt` semantics:

- If `hotCredOpt = hotCred` (a `Credential`), the pool's hot credential is
  set to `hotCred` (overwrite allowed).
- If `hotCredOpt = null`, any existing hot credential for `poolId` is revoked.
  If none exists, this is a valid no-op.

### Certificate CDDL

```cddl
; Numeric certificate tag allocation is TBD in Ledger CDDL integration.
assign_stake_pool_hot_credential_tag = uint

assign_stake_pool_hot_credential_cert = [
  assign_stake_pool_hot_credential_tag,
  pool_id : pool_keyhash,
  hot_credential : null / credential
]
```

### Certificate Validation Rules

For `AssignStakePoolHotCredential(poolId, hotCredOpt)`:

1. `poolId` MUST identify a currently registered pool.
2. The transaction MUST include a valid witness by that pool's cold key.
3. If multiple `AssignStakePoolHotCredential` certificates for the same
   `poolId` appear in one transaction, they are processed in transaction order;
   the last one determines the final hot credential state for that `poolId`.

### Ledger State Extension

Introduce:

```
poolGovHotCreds : Map PoolId Credential
```

State transitions:

- `AssignStakePoolHotCredential(poolId, hotCredOpt)` with
  `hotCredOpt = hotCred` sets `poolGovHotCreds[poolId] = hotCred`
  (overwrite allowed).
- `AssignStakePoolHotCredential(poolId, hotCredOpt)` with
  `hotCredOpt = null` removes `poolId` from the map if present (otherwise
  no-op).

Assignment and revocation MUST take effect immediately when the transaction is
applied to the ledger state; they MUST NOT be deferred to an epoch boundary.
This differs from updates to regular stake pool parameters through a `RegPool`
certificate, which are staged for the next epoch, and is why hot-credential
authorization uses a distinct certificate rather than extending `RegPool`.

No uniqueness constraint is imposed on `hotCred`. The same hot credential MAY be
authorized for multiple pools.

Pool retirement lifecycle:

- If a pool has a retirement certificate scheduled but not yet enacted, its hot
  credential remains valid.
- When retirement is enacted, the ledger clears the pool's entire stake pool
  state, including its `poolGovHotCreds` entry.

### SPO Voter Representation and Authorization

This CIP changes the SPO voter representation to:

```haskell
StakePoolVoter !(KeyHash 'StakePool) (Maybe (Credential Hot))
```

Authorization semantics:

1. `StakePoolVoter poolId Nothing` is a cold-authorized SPO vote. The
   transaction MUST include a valid witness by the pool cold key for `poolId`.
2. `StakePoolVoter poolId (Just hotCred)` is a hot-authorized SPO vote. The
   transaction MUST include witnesses that satisfy `hotCred`, and the ledger
   MUST verify that `poolGovHotCreds[poolId] = hotCred`.

Hot credential satisfaction rules:

- If `hotCred` is a key credential, the corresponding vkey witness is required.
- If `hotCred` is a script credential, a valid governance voting script witness
  is required under existing governance voting-script rules for
  `StakePoolVoter poolId (Just hotCred)`.
- Both native scripts and Plutus scripts are supported.
- Existing `Voting` script purpose will be used for Plutus script execution, since it was unused for stake pools before

All other vote semantics (vote options, anchors, role structure, timing windows,
and tallying model) remain as defined by CIP-1694 unless explicitly modified by
this CIP.

### Vote Type and Overwrite Rules

For each active `(govActionId, poolId)` vote slot, the ledger records only the
latest SPO vote together with its `VoteSource` (`Cold` or `Hot`). Historical
overwritten SPO votes do not need to be retained.

Overwrite rules:

1. A `Cold` vote MAY replace the current vote (`Cold` or `Hot`) for the same
   `(govActionId, poolId)`.
2. A `Hot` vote MAY replace the current `Hot` vote for the same
   `(govActionId, poolId)`.
3. A `Hot` vote MUST NOT replace the current `Cold` vote for the same
   `(govActionId, poolId)`. An attempt to do so SHOULD result in a predicate failure, instead of being silently ignored.

Effectively, once any cold-authorized vote exists for a given
`(govActionId, poolId)`, that pair is locked against hot-authorized overwrites.

### Authorization-Change Vote Invalidation

If `AssignStakePoolHotCredential(poolId, hotCredOpt)` results in an actual
authorization-state change for `poolId`, the ledger MUST exclude the current SPO
votes for that `poolId` across still-active governance actions whose recorded
`VoteSource` is `Hot`.

If `AssignStakePoolHotCredential(poolId, hotCredOpt)` does not change the
resulting authorization state for `poolId`, no vote invalidation occurs.

Current `Cold` votes remain valid.

These invalidation rules apply only while votes can affect ratification. Once a
governance action is ratified, neither a hot-credential authorization change nor
a vote change during the one-epoch delay before enactment can affect that
enactment. The same restriction applies to vote changes by DReps and
Constitutional Committee members.


### Post-Quantum Readiness

This section applies from the hard fork that introduces the accepted-algorithm
set of [#1346][pq-migration]. Technical detail on post-quantum
pool identities and operational certificates is in the companion CIP
[#1371][pq-foundations], section 2.1.

#### Hot credentials of any accepted algorithm

A hot credential is a `Credential` as before. A key hash credential may be the
hash of a key of any algorithm accepted for the pool hot role, computed under
the credential-hashing rule of #1346, so post-quantum key hashes are
28 bytes and the certificate CDDL is unchanged. A hot vote is satisfied by a
witness whose key hash matches `hotCred` and whose algorithm is accepted for
the pool hot role. A script hot credential may require post-quantum
signatures through native-script key hashes or Plutus verification.

#### Cold-credential rotation

Ledger state gains:

```
poolColdCreds : Map PoolId Credential
```

A pool with no entry uses the hash of its original cold key. A cold credential
MUST be a key hash credential, because operational certificates need a
signature from a key, and its algorithm MUST be accepted for the pool cold
role.

Wherever this CIP or existing rules require a witness by the pool cold key for
`poolId` (pool certificates, `AssignStakePoolHotCredential`, cold votes), the
ledger requires a witness that satisfies the pool's current cold credential
instead.

A rotation names the new cold credential and MUST be witnessed by the current
cold credential and by the new one, which proves possession of the new key.
Pool owners do not sign a rotation. A rotation may move to any accepted
algorithm and can be repeated; there is no one-way rule. A rotation is made
either:

- by pool re-registration with a new optional `cold_credential` field, in
  which case it takes effect at the next epoch boundary with the other staged
  pool parameters; or
- by the pool update certificate below, if adopted, in which case it takes
  effect immediately.

Rotation does not change the Pool ID, delegations, rewards or the pool's
`poolGovHotCreds` entry. A rotation counts as an authorization-state change for
the purposes of Authorization-Change Vote Invalidation, so current `Hot` votes
are excluded and can be recast. Operational certificates are checked against
the current cold credential under the consensus-layer CIP, with the issue
counter kept per Pool ID ([#1371][pq-foundations], section 2.1).

#### Retirement of Ed25519 for pool roles

When governance retires an algorithm for the pool hot role under #1346, a hot
vote witnessed under that algorithm is invalid, and a pool whose hot
credential is under it has no hot vote until it assigns a new one. When an
algorithm is retired for the pool cold role, pool certificates and cold votes
witnessed under it are invalid, except that the current cold credential may
still authorize a rotation to an accepted algorithm, together with a witness
by the new credential. #1346 specifies how such pools are paused in
the stake distributions. The rule that a `Cold` vote locks out later `Hot`
votes is unchanged: a cold vote counts only if it is witnessed under an
accepted algorithm.

#### Optional extension: pool update certificate

This extension can be adopted or dropped on its own. Nothing else in this CIP,
or in #1346, depends on it: without it, pools change parameters and
rotate their cold credential by re-registration.

Re-registration repeats every pool parameter exactly and needs every owner to
sign, which turns a key change into a coordination problem. A pool update
certificate names the pool and carries only the fields being changed. A field
that is absent is unchanged, as in a protocol-parameter update.

```cddl
; Numeric certificate tag allocation is TBD in Ledger CDDL integration.
update_stake_pool_tag = uint

update_stake_pool_cert = [
  update_stake_pool_tag,
  pool_id : pool_keyhash,
  pool_update
]

pool_update = {
  ? 0 : credential          ; cold_credential
  , ? 1 : vrf_update        ; VRF key(s), as defined by the consensus-layer CIP
  , ? 2 : [* relay]         ; relays
  , ? 3 : pool_metadata / null
  , ? 4 : coin              ; pledge
  , ? 5 : coin              ; cost
  , ? 6 : unit_interval     ; margin
  , ? 7 : reward_account
  , ? 8 : set<addr_keyhash> ; owners
}
```

The fields present decide who signs and when the change takes effect:

| Field | Witnesses required | Takes effect |
| --- | --- | --- |
| Cold credential | Current cold credential and the new one | Immediately |
| VRF keys, relays, metadata | Cold credential | VRF at the next epoch boundary; relays and metadata immediately |
| Pledge, cost, margin, reward account, owners | Cold credential and the owners | Next epoch boundary, as staged pool parameters today |

When owners change, both the current and the new owners sign. The registration
certificate goes back to doing only registration; re-registration remains
valid for compatibility, and tooling should move to the update certificate.

## Rationale: How does this CIP achieve its goals?

- **Certificates, not metadata**: Governance authorization must be explicit
  ledger state with deterministic rule evaluation.
- **Deterministic vote validation**: The SPO vote itself states whether it uses
  cold authorization or a specific hot credential, and the ledger checks that
  claim directly.
- **Operational security**: Day-to-day activity uses hot credentials while cold
  keys remain available for high-assurance override and recovery.
- **Compatibility**: The SPO governance role remains `StakePoolVoter`, while
  its payload is extended to carry hot-credential information explicitly.
- **Future-proofing**: Credential-based payload supports key and script custody
  models without a second hard-fork change.
- **MPO support**: Explicitly permitting hot credential reuse across pools
  supports multi-pool operational workflows.
- **Simplicity**: A single certificate with nullable payload reduces complexity
  in specification, validation, and tooling, and the ledger only needs the
  latest vote and its type.
- **Post-quantum readiness without new identities**: Letting hot credentials
  be of any accepted algorithm, and letting the cold credential rotate under
  the same Pool ID, moves a pool to post-quantum keys without asking any
  delegator to act. Algorithm choice and retirement stay with #1346's
  accepted-algorithm set, so this CIP does not need revising when a new
  algorithm is added or an old one retired.
- **Owners sign only economic changes**: The optional update certificate lets
  the operator change keys, relays and metadata alone, and keeps owner
  signatures for the fields that affect owners.

### Backward Compatibility

- Existing cold-key SPO voting remains valid through
  `StakePoolVoter poolId Nothing`.
- This CIP extends the SPO voter payload to include
  `Maybe (Credential Hot)` explicitly.
- This CIP introduces no dependency on transaction metadata.
- CIP-0151 remains compatible as an off-chain identity/authentication mechanism.
  Operators MAY reuse the same underlying key material for both systems, but it
  is not required by consensus.

### Security Considerations

- **Hot credential compromise near deadline**:
  If hot keys are suspected to be compromised, changing or revoking the
  authorized hot credential immediately invalidates current hot-authorized SPO
  votes for that pool on still-active governance actions, while current
  cold-authorized votes remain valid. Operators can then recast under current
  authorization (including with the cold key). Additionally, large stake pool
  groups can mitigate this risk further by choosing to use a multisig hot
  credential.
- **Blast radius for shared hot credentials across multiple pools**:
  This is allowed by design. Operators should consider script credentials (for
  example multisig and timelock designs) to reduce single-key compromise risk.
- **Intentional delegation via shared or third-party hot credentials**:
  A pool cold key can authorize any `Credential`, including one controlled by a
  different operator or reused across multiple pools. Many votes with different
  `poolId`s, but the same `hotPoolCred` can be submitted like this: 
  `StakePoolVoter poolId (Just hotPoolCred)`. In fact as many as there are pools 
  that authorized that `hotPoolCred`. Note that there is no requirement for all 
  those votes to be the same, eg. for some pools it could be Yes, for others No.
  This representative behavior is an intentional capability, not a validation
  flaw, but it can concentrate SPO voting influence. If that outcome is
  undesirable, pool operators can revoke/replace the hot credential or replace
  the vote by hot credential for the current governance action with a 
  coldkey-authorized vote.
- **Compromised cold key and rotation**:
  The ledger accepts a rotation witnessed by the current cold credential. It
  cannot tell whether that witness was made by the operator or by someone who
  forged the key, so whoever rotates first holds the pool. Operators should
  rotate to a post-quantum cold credential while Ed25519 is still believed
  secure. Rotations are public, and delegators can move if they see one the
  operator did not make. The security argument for permanent cold-key
  rotation is to be covered by the consensus-layer CIP's review
  ([#1371][pq-foundations], section 2.1.4).

## Path to Active

### Acceptance Criteria

- [ ] Ledger implementation merged in at least one node client.
- [ ] Ledger implementation includes:
      `AssignStakePoolHotCredential`,
      `poolGovHotCreds` state management, the explicit SPO voter
      representation, latest-vote-plus-type tracking, and cold/hot overwrite
      plus authorization-change invalidation behavior.
- [ ] Compatible tooling available to create/submit new certificates and submit
      SPO votes using either cold authorization or key/script hot credentials.
- [ ] Post-quantum readiness: hot credentials of any accepted algorithm,
      `poolColdCreds` and cold-credential rotation, and (if adopted) the pool
      update certificate.
- [ ] Integrated in a hard fork release.
- [ ] Implementation present within block producing nodes used by 80%+ of stake.

### Implementation Plan

- Add certificate constructors and semantic validation for pool hot
  credential assignment/revocation via a nullable payload.
- Add and maintain `poolGovHotCreds` in ledger state.
- Extend the SPO voter representation to carry `Maybe (Credential Hot)` and
  validate explicit cold/hot vote authorization.
- Implement latest-vote-plus-type tracking, cold/hot overwrite behavior, and
  hot-vote invalidation on authorization-state changes.
- Update tooling and documentation for certificate flows and hot credential
  voting.
- Add `poolColdCreds`, cold-credential rotation by re-registration, and
  checks of pool certificates and cold votes against the current cold
  credential; coordinate operational-certificate checks with the
  consensus-layer CIP.
- If adopted, add the pool update certificate and its witness rules.
- Deploy in a future hard fork, ideally the one that introduces #1346's
  accepted-algorithm set.

## References

- [CIP-1694: On-chain decentralized governance](https://github.com/cardano-foundation/CIPs/tree/master/CIP-1694)
- [CIP-0151: On-chain registration for stake pools (Calidus keys)](https://github.com/cardano-foundation/CIPs/tree/master/CIP-0151)
- [Cardano CLI governance vote submission](https://developers.cardano.org/docs/get-started/cardano-cli/governance/submit-votes/)
- [Post-Quantum Credential Migration (#1346)][pq-migration]
- [Post-quantum migration: technical foundations and transition mechanisms][pq-foundations]

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[pq-migration]: https://github.com/cardano-foundation/CIPs/pull/1346
[pq-foundations]: https://github.com/cardano-foundation/CIPs/pull/1371
