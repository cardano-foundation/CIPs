---
CIP: "?"
Title: Post-Quantum Credential Migration
Category: Ledger
Status: Proposed
Authors:
    - Adam P. Rusch <adam.rusch@intersectmbo.org>
    - Ryan Wiley <rian222@gmail.com>
    - Samuel Leathers <sam@nixedge.com>
    - Adam Dean <adam@crypto2099.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1346
Solution To:
    - CPS-0027 | Approaches to post-quantum signatures: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0027
Created: 2026-12-03
License: CC-BY-4.0
---

## Abstract

Every signature that controls value or governance on Cardano today relies on Ed25519, which a sufficiently capable quantum computer, or a classical cryptanalytic advance against the discrete logarithm problem, would break. This CIP specifies how Cardano introduces quantum-resistant credentials and moves governance and staking onto them.

The algorithms are named in a companion CIP and activated or retired by CIP-1694 governance. The procedure has three stages, each triggered by a governance action. At Availability, a hard fork makes quantum-resistant credentials available for Constitutional Committee members, DReps and stake pool governance votes, and for payment and stake credentials. A holder can also attach a quantum-resistant key to an existing address or credential, so that neither value nor identity has to move. At the Governance Cutover, a second hard fork makes those credentials mandatory for governance, and legacy addresses stop receiving funds. At the Stake Cutover, stake credentials that have not migrated leave the stake distribution. They can no longer delegate to a stake pool or a DRep and they earn no further rewards, although their reward accounts can still be withdrawn from.

Migration of payment credentials is voluntary under this CIP. A legacy key can still spend what it holds after every stage. Switching off the legacy signature scheme, and the recovery of value left under it, are the subject of a separate proposal, Legacy Signature Retirement.

This CIP does not choose the post-quantum algorithms, does not specify quantum-resistant block production, and does not itself authorize any hard fork.

## Motivation: Why is this CIP necessary?

### What has to be secured first

Ed25519 protects three things on Cardano: the votes that decide what the ledger does, the stake that decides who produces blocks and how much each vote weighs, and the value that holders keep.

Forging one holder's payment key yields that holder's funds. Forging governance keys yields control of ratification. Forging stake keys yields control of delegation, which is where DReps and stake pools get their power. An adversary who can redirect delegated stake gains voting weight and a share of block production without taking a single coin. This CIP therefore sets a deadline for governance credentials and a deadline for stake credentials, and it sets none for payment credentials.

A holder who never migrates a payment key keeps full use of it under this CIP. Whether and when the legacy signature scheme is switched off is a separate decision, set out in the Legacy Signature Retirement proposal (the retirement CIP). This CIP can be accepted, implemented and completed without it.

### Prior work

**BIP-361.** This proposal was inspired by [BIP-361][BIP-361], "Post Quantum Migration and Legacy Signature Sunset", by Jameson Lopp, Christian Papathanasiou, Ian Smith, Joe Ross, Steve Vaile and Pierre-Luc Dallaire-Demers. BIP-361 argues that a migration of this kind needs a pre-announced, protocol-enforced deadline in order to finish. Two elements of this CIP come from it:

- the deadline, which turns quantum security into a reason for each holder to act, and which this CIP applies to governance and stake credentials;
- the order of the restrictions, in which vulnerable addresses first stop receiving funds and only later lose anything else (the rule that begins at the governance cutover corresponds to BIP-361's Phase A).

BIP-361's third element, a rescue protocol for value that did not move, is taken up in the retirement CIP. This CIP adapts the design to fit Cardano's ledger and CIP-1694 governance, where each step is determined by an on-chain action.

**Hot credentials.** [CIP-0175][CIP-0175], by Ryan Wiley, lets a pool's cold key authorize a hot credential for governance votes by a ledger certificate. This CIP depends on it for SPO votes and applies the same pattern to every legacy key, as PQ authorization.

**Community discussion.** On 2 December 2026 Charles Hoskinson presented his thinking on cryptographic agility for Cardano in a public livestream ([Hoskinson, 2026][hoskinson-nsa]). Several elements of this CIP are in agreement with the priorities he proposed: an upgrade mechanism for signature algorithms as the first priority, hybrid signatures that pair Ed25519 with a post-quantum scheme, and the use of more than one hardness family. The presentation favored voluntary migration. This CIP follows that for payment credentials and sets deadlines only for governance and stake credentials, for the reasons given in the Rationale.

### Scope

This CIP covers the credentials that sign governance votes and the credentials that hold value: Constitutional Committee, DRep and stake pool voting credentials, and payment and stake credentials.

It does not make Cardano quantum-resistant on its own, for two reasons.

**Block production.** Block production relies on KES keys, VRF keys and operational certificates, and replacing them is consensus-layer work. That work belongs to the core development teams, who will propose and implement whatever constructions they judge best for sustained consensus, in a CIP of their own. The two efforts should proceed in parallel, and neither should wait for the other. Nothing in this CIP requires the consensus-layer changes to ship first.

**Retirement of Ed25519.** This CIP carries no rule that switches off Ed25519. Under this CIP alone, governance has no parameter with which to stop spends under legacy keys. If Ed25519 were broken before the retirement CIP is adopted, governance and staking would be protected, value under legacy payment keys would not be, and the response would need a hard fork. The retirement CIP is written so that its rules can ship in the same hard fork as Availability if they are ready.

### Relationship to CPS-0027

[CPS-0027][CPS-0027] establishes that Cardano script developers have no practical way to verify post-quantum signatures and asks which schemes should become Plutus builtins. It describes itself as one part of a larger effort to make Cardano ready for post-quantum security. This CIP addresses the ledger side of that effort. It depends on the same choice of schemes that CPS-0027 calls for, and it answers the questions CPS-0027 poses for solutions in the Rationale.

CPS-0027 also identifies a second use case: smart-contract wallets that would let holders protect themselves without ledger changes. While that approach helps holders who act, it does nothing for governance credentials or stake credentials, the subjects of this proposal.

### The exposure surface on Cardano

Payment credentials on Cardano are Blake2b-224 hashes of verification keys, so an output's key is not on chain until the output is spent. The protection is partial, and it does not extend to the most important keys:

- Every spend publishes the verification key in the witness set. Any address that has spent once and still holds value has an exposed key.
- Stake credentials are exposed by delegation and withdrawal certificates. A majority of ada is delegated, so most stake keys are already on chain.
- Governance credentials are exposed every time they vote. DRep credentials, Constitutional Committee hot and cold credentials, and the stake pool cold keys that sign SPO votes are Ed25519 key hashes, or native scripts built from them. An adversary who can forge enough of these keys can ratify or block any governance action, including the hard fork that would deploy a fix.
- Stake pool operators hold a cold key (pool identity, operational certificates, governance votes), a KES key (a key-evolving scheme built by the sum composition of Malkin, Micciancio and Miner over Ed25519) and a VRF key (ECVRF over Curve25519), in the roles that [Ouroboros Praos][praos] assigns to them. Forging the cold key lets an adversary issue an operational certificate for a KES key of its own and produce blocks as the pool.

### Timing

[NIST IR 8547][NIST-IR-8547] proposes disallowing quantum-vulnerable digital signature algorithms, including EdDSA, after 2035 for United States federal systems, with lower-strength parameter sets deprecated after 2030. Cardano is not bound by that schedule, but it is a public reference point that procurement, custody and regulatory counterparts will apply.

Those dates assume a threat that arrives with quantum hardware. In December 2026 the Office of the National Cyber Director, the National Security Agency and the Cybersecurity and Infrastructure Security Agency stated jointly that frontier artificial intelligence models have solved previously unsolved problems in mathematics, and that the companies developing them "have disclosed discoveries that impact the security of some cryptography currently in use" ([joint statement][us-joint-statement]). The agencies assessed that these advances pose no immediate and widespread threat to that cryptography, and called for digital infrastructure to be upgraded expeditiously. One day later Cloudflare moved its target for completing its own migration to post-quantum cryptography, including authentication, from 2029 to 2027, citing AI-accelerated research and the joint statement ([Cloudflare][cloudflare-2027]). The NSA statement does not identify the cryptography affected, and this CIP does not assume that it includes Ed25519, but it does reinforce the need for prompt action.

The relevant event is any method of recovering a private key from a public key, whether it is run on quantum hardware or comes from new classical mathematics. We cannot bound the date of this event with confidence, so no step in this CIP depends on a forecast. Governance starts each stage, and fixed minimum notice periods bound how quickly it can do so.

A migration of this kind takes years from specification to completion. Cardano's own governance transition took several years from proposal to ratification. Starting the design work now is what makes a completed migration within the next decade possible.

### Stakeholders

- **Ada holders**, who need a migration path, advance notice, and a clear rule for what happens if they do not move.
- **Constitutional Committee members, DReps and SPOs**, whose credentials authorize every later step and must move first.
- **Wallet, exchange and custody providers**, who carry most of the migration work for end users.
- **Ledger, consensus and node implementors**, including teams building alternative node implementations, who must implement identical acceptance rules.
- **dApp developers**, whose contracts may hold value under legacy credentials and who depend on the Plutus builtins CPS-0027 calls for.

## Specification

The key words "must", "must not", "should", and "may" in this document are to be interpreted as described in RFC 2119. CDDL fragments extend the Dijkstra-era ledger CDDL and have new indices that follow the last index used in that era and must be confirmed with the ledger team before implementation.

### Definitions

- **Algorithm reference.** An identifier for a signature algorithm, or a pair of identifiers for a hybrid.
- **Accepted-algorithm set.** A protocol parameter that assigns each implemented algorithm a status of active, deprecated, or retired.
- **Algorithm CIP.** A companion CIP on which this one depends. It assigns algorithm identifiers and specifies each algorithm.
- **Retirement CIP.** The Legacy Signature Retirement proposal, which specifies how Ed25519 is retired and how value left under legacy keys is recovered. This CIP does not depend on it.
- **PQ credential.** A credential under an algorithm reference that is active and either quantum-resistant or a hybrid with an active quantum-resistant component.
- **PQ witness.** A verification key and a signature under an algorithm reference, carried in the transaction witness set (see PQ payment and stake credentials).
- **PQ authorization.** A record in ledger state, created by a certificate, under which a PQ credential signs in place of a legacy key (see PQ authorization of existing credentials).
- **Legacy key.** An Ed25519 key. The term applies whether or not the key's hash has a PQ authorization.
- **Authorized credential.** An Ed25519 key-hash credential with a PQ authorization. Unless a rule says otherwise, an authorized credential is treated as a PQ credential and not as a legacy credential, and no address or output is a legacy address or a legacy output on account of it.
- **Legacy credential.** Every Ed25519 key-hash credential that is not an authorized credential, and every bootstrap (Byron) address.
- **Legacy stake credential.** A legacy credential in the stake position of an address, or registered as a stake credential.
- **Legacy reward account.** The reward account of a legacy stake credential. Its balance is a legacy reward balance.
- **Legacy address.** An address that contains a legacy credential in either position. Every bootstrap address is a legacy address.
- **PQ address.** An address that contains at least one PQ credential and no legacy credential.
- **Legacy output.** An unspent transaction output whose payment credential is a legacy credential. Every output at a bootstrap address is a legacy output.
- **Script-locked output.** An output whose payment credential is a script hash. It is not a legacy output, whatever the script checks, because the ledger cannot tell from a script hash which signatures the script requires.
- **Availability.** The stage that begins with the Availability hard fork, from which PQ credentials can be used everywhere.
- **Governance cutover.** The hard fork after which only PQ credentials are active for governance and legacy addresses no longer receive funds.
- **Stake cutover.** The epoch, set by governance, from which legacy stake credentials have no stake rights.

### Algorithm identifiers and the accepted-algorithm set

This CIP names no specific target algorithm. It does, however, define the interface that every target must fit, the rule that the ledger uses to accept a target, and the procedure for retiring one.

**Identifiers.** Each signature algorithm the ledger can verify has a two-byte identifier. Ed25519 is assigned identifier 0. Identifiers for quantum-resistant algorithms are assigned by the algorithm CIP, which must define for each one its encoding, verification-key and signature sizes, verification procedure, and deterministic derivation from a wallet seed.

**Hybrids.** A hybrid algorithm reference is an ordered pair of a classical identifier and a quantum-resistant identifier. A hybrid witness carries both signatures, and both must verify, until the classical component is retired. After that, the ledger verifies only the quantum-resistant component and ignores the classical signature if present.

**Credential hashing.** A PQ credential hash is Blake2b-224 over the CBOR encoding of the algorithm reference followed by the bytes of the verification key. For a hybrid, the key bytes are the classical verification key followed by the quantum-resistant verification key. Binding the identifier into the hash prevents the same key from being presented under two algorithms.

**Accepted-algorithm set.** A new protocol parameter, `acceptedAlgorithms`, maps each implemented algorithm identifier to a class and a status. The class is classical or quantum-resistant. It is fixed by the hard fork that adds the algorithm and cannot change. The status is active, deprecated or retired. A witness under an active or deprecated algorithm is accepted. A transaction is invalid if it presents a witness under an algorithm whose status is retired, except for the classical half of a hybrid as described above. A hybrid has no entry of its own: it is active while its quantum-resistant component is active.

Changing a status is an ordinary protocol-parameter-update governance action, with one exception. The status of Ed25519 cannot be set by a parameter update under this CIP. It is active from Availability and is marked deprecated at the governance cutover. The retirement CIP specifies how it becomes retired. Adding an algorithm the ledger does not yet implement requires a hard fork, because the ledger must contain the verification code.

**Requirements for a target.** The Availability hard fork must implement at least two quantum-resistant algorithms that rest on different hardness assumptions, so that a break in one family does not leave the chain without a target. Governance should mark an algorithm active only if: it is published as a standard or has received equivalent public review; its verification-key and signature sizes fall within the design envelope below; and it has a deterministic derivation from a wallet seed.

**Design envelope.** Ledger size limits, fee parameters and block-size analysis must accommodate a non-hybrid witness with a verification key of up to 2,592 bytes and a signature of up to 7,856 bytes. These bounds cover ML-DSA-44, ML-DSA-65 and ML-DSA-87 from FIPS 204 and SLH-DSA-SHA2-128s from FIPS 205 without committing to any of them. For reference, ML-DSA-65 has a 1,952-byte verification key and a 3,309-byte signature, and SLH-DSA-SHA2-128s has a 32-byte verification key and a 7,856-byte signature, against 32 and 64 bytes for Ed25519.

```cddl
; Algorithm identifiers, assigned by the algorithm CIP.
alg_id         = uint .size 2        ; 0 = Ed25519
alg_hybrid     = [classical : alg_id, pq : alg_id]
alg_ref        = alg_id / alg_hybrid

; New protocol parameter: accepted-algorithm set
alg_class      = 0 / 1            ; 0 = classical, 1 = quantum-resistant
alg_status     = 0 / 1 / 2        ; active / deprecated / retired
accepted_algorithms = { * alg_id => [alg_class, alg_status] }

; PQ credential: algorithm reference plus Blake2b-224(cbor(alg_ref) || vkey bytes)
pq_keyhash     = hash28
credential     = [0, addr_keyhash]               ; existing: Ed25519 key hash
               / [1, script_hash]                ; existing: script hash
               / [2, alg_ref, pq_keyhash]        ; new: PQ or hybrid key hash
```

### Stages

The procedure has three stages. Every step is triggered by a governance action, and every boundary is an epoch boundary determined by ledger state, so all nodes agree without off-chain judgment.

| Stage | Begins when | Ledger behavior |
|---|---|---|
| 1. Availability | The Availability hard fork activates (the accepted-algorithm set, PQ credential types for governance, payment and stake, the PQ authorization certificate, at least two active quantum-resistant algorithms). | PQ and hybrid credentials accepted everywhere. Legacy and PQ outputs both spendable, and both may receive funds. Legacy and PQ governance votes both count. |
| 2. Governance Cutover | The governance cutover hard fork is enacted, no sooner than `availabilityMinEpochs` after Availability begins. | Only PQ credentials are active for governance. Legacy addresses can be spent from but must not receive funds. Legacy stake credentials still delegate and still earn rewards. |
| 3. Stake Cutover | `stakeCutoverEpoch`, which governance can set only after the governance cutover. | Legacy stake credentials are outside the stake distribution, cannot delegate, and earn no rewards. Legacy reward accounts can still be withdrawn from. Legacy outputs remain spendable under legacy keys. |

**Triggers.** The steps of the procedure and the governance actions that trigger them are:

1. the Availability hard fork, which makes PQ credentials available;
2. the governance cutover hard fork, which makes them mandatory for governance and stops legacy addresses from receiving funds;
3. a parameter update that sets `stakeCutoverEpoch`, which makes them mandatory for staking.

The notice periods in this CIP are minimums that bound those actions. They are not dates.

**After the stake cutover.** This CIP has no further stage. A legacy payment key can spend the outputs it holds, and a legacy stake key can withdraw its reward balance, for as long as Ed25519 remains accepted. No rule in this CIP ends that.

**Bootstrap.** Two steps in this procedure are authorized under classical credentials: the Availability hard fork, because no other credentials exist before it, and the governance cutover, because legacy and PQ votes both count until it is enacted. This is the reason the governance cutover must be completed while classical signatures are still believed secure.

**Block production.** The stages do not depend on the consensus-layer changes described under Scope. Pool cold keys in their ledger role, which is to sign pool certificates, are legacy credentials like any other and follow this procedure. Their role in operational certificates is governed by the consensus-layer CIP.

### PQ authorization of existing credentials

The Availability hard fork adds a certificate that attaches a PQ credential to an existing Ed25519 key hash. From then on the PQ credential signs in place of the legacy key, and the legacy key no longer signs for that key hash. The address, the stake credential, the DRep ID or the pool ID does not change, and no output has to move.

**Certificate.** A PQ authorization certificate names an Ed25519 key hash `h` and a PQ key-hash credential `c`. The same certificate form registers an authorization and replaces the authorized credential, and the table below gives the witnesses each case requires. The key hash may be a payment, stake, DRep, Constitutional Committee or pool cold key hash. Bootstrap (Byron) addresses and script hashes cannot take a PQ authorization in this draft.

**Effect.** An authorization takes effect when the certificate is included, and from then `h` is an authorized credential. Wherever the ledger requires a witness under the key with hash `h`, only a PQ witness under `c` satisfies the requirement. A signature under the legacy key is no longer sufficient. This applies to spending, withdrawals, certificates, the required signers of a transaction, key-hash conditions in native scripts, governance votes and governance proposals.

**One-way.** An authorization cannot be revoked, and the legacy key cannot change or cancel it. A certificate witnessed under `c` may replace `c` with another PQ credential at any time. No certificate under this CIP returns `h` to the legacy key.

**Deadlines for registration.** A legacy key can register an authorization only until the deadline for the role its key hash plays:

- for a key hash that is a registered DRep credential, a Constitutional Committee hot or cold credential, or a pool's cold key hash, until the governance cutover;
- for a key hash that is a legacy stake credential, until the stake cutover;
- for any other key hash, at any time under this CIP. The retirement CIP closes this case when Ed25519 is retired.

After its deadline a legacy key can no longer vouch for a PQ key. The Governance Cutover and Stake Cutover sections say what an owner who missed a deadline does instead.

**Deposit.** A deposit of `pqAuthDeposit` is taken when the authorization is registered. It is held for as long as the authorization exists, which prices the entry it adds to ledger state, and it is not returned.

**Summary of the certificate.** The ledger tells the two cases apart by whether an authorization already exists for `h`.

| Case | Certificate | Valid when | Witnesses required | Deposit |
|---|---|---|---|---|
| Register | Names `c`, and `h` has no authorization | Until the deadline for the role of `h` | A signature under the legacy key for `h`, and a PQ witness under `c` | Taken |
| Replace | Names a new credential `c2`, and `h` is authorized to `c` | Any time | A PQ witness under `c`, and a PQ witness under `c2` | Unchanged |

**What an authorized credential is not subject to.** An address whose key-hash credentials are all authorized credentials or PQ credentials is not a legacy address. It may receive funds after the governance cutover. Its outputs are not legacy outputs, and its stake stays in the stake distribution after the stake cutover.

**What an authorization does not establish.** The ledger accepts the first valid authorization for a key hash. It cannot tell whether the legacy signature on it was made by the owner or by someone who forged the key. An authorization is therefore only as trustworthy as Ed25519 was at the moment it was registered (see the Rationale).

```cddl
; PQ authorization certificate (index to be assigned after the latest
; certificate in the Dijkstra-era CDDL).
pq_credential         = [2, alg_ref, pq_keyhash]
pq_authorization_cert = (19, legacy : hash28, authorized : pq_credential)
```

### Governance and operator credentials

The Availability hard fork must introduce the following for governance and pool operation. It introduces PQ payment and stake credentials at the same time (as described in the next section).

**DRep credentials.** DReps may register with a PQ credential. An existing DRep registers a PQ authorization for its DRep key. The DRep ID, the deposit, the delegations and the voting record stay as they are, and delegators do not need to redelegate.

**Constitutional Committee hot credentials.** A member's existing cold credential may authorize a PQ hot credential using the existing committee hot-key authorization certificate. No new certificate is required.

**Constitutional Committee cold credentials.** A member whose cold credential is a key hash registers a PQ authorization for it. A member whose cold credential is a native script either registers a PQ authorization for every key hash in the script, or is moved by an Update Committee governance action to a native script whose signature checks are under PQ credentials, with the same term limit. The second route requires the native-script extension below.

**SPO governance voting credentials.** SPO governance votes move from the pool's cold key to a hot credential. [CIP-0175][CIP-0175] defines the mechanism: a certificate signed by the pool's cold key authorizes a hot credential for the pool in ledger state, and an SPO vote states whether it is cast under the cold key or under that hot credential. This CIP depends on CIP-0175 and defines no certificate of its own for the purpose. It adds one requirement: a hot credential may be a PQ credential.

A pool has a PQ voting credential when its hot credential under CIP-0175 is a PQ credential, or when its cold key has a PQ authorization. After the governance cutover, a hot vote counts only if the hot credential is a PQ credential, and a cold vote counts only if it is witnessed under the PQ credential authorized for the cold key. This separates governance voting from block production, so SPO votes become quantum-resistant on the same schedule as DRep and Constitutional Committee votes, without waiting for the consensus-layer changes.

**Calidus keys.** The Calidus key of [CIP-0151][CIP-0151] is an Ed25519 key registered in transaction metadata, which ledger rules do not read. It remains an off-chain identity for a pool, as CIP-0175 describes. Calidus keys should also be ensured as post-quantum, which requires a revision of CIP-0151 that lets a Calidus key be a PQ credential under an algorithm reference. A pool may use the same PQ key as its Calidus key and its hot credential.

**SPO cold keys.** A pool registers a PQ authorization for its cold key. The pool ID remains the stable identifier for delegation and rewards, and the authorized PQ credential signs pool certificates in place of the cold key. It takes effect for operational certificates only when the consensus-layer CIP accepts PQ-signed operational certificates.

**Native scripts.** A new native script constructor requires a signature under a PQ credential.

```cddl
; New voter kinds. CIP-0175 extends kind 4 with the hot credential.
voter  = [0, addr_keyhash]     ; existing kinds 0-4 unchanged by this CIP
       / [1, script_hash]
       / [2, addr_keyhash]
       / [3, script_hash]
       / [4, pool_keyhash]
       / [5, alg_ref, pq_keyhash]   ; CC hot, PQ
       / [6, alg_ref, pq_keyhash]   ; DRep, PQ

; New native script constructor
native_script = existing_native_script   ; constructors 0-6 unchanged
              / [7, alg_ref, pq_keyhash]   ; script_pq_pubkey
```

### PQ payment and stake credentials

PQ payment and stake credentials become available at the Availability hard fork, at the same time as PQ governance credentials. Using them is optional. From the governance cutover a legacy address can no longer receive funds, and from the stake cutover a legacy stake credential has no stake rights.

**Addresses.** The Availability hard fork adds address types whose payment credential, stake credential, or both are PQ credentials, following CIP-0019. The address header and byte layout must be agreed with the CIP-0019 maintainers. This draft proposes a single new header type followed by a tagged encoding of each credential, so that the number of header values does not grow with the number of credential combinations.

**Witnesses.** The Availability hard fork adds a PQ witness entry to the transaction witness set.

```cddl
pq_witness = [alg_ref, vkey : pq_part, signature : pq_part]
pq_part    = bytes              ; single algorithm
           / [bytes, bytes]     ; hybrid, classical component first

transaction_witness_set = {
    ? 0 : nonempty_set<vkeywitness>,
    ; ... existing entries 1-8 unchanged ...
    ? 9 : nonempty_set<pq_witness>
}
```

**Key derivation.** Wallets must derive PQ keys deterministically from the wallet seed under a new purpose value in the CIP-1852 hierarchy, with algorithm-specific derivation defined by the algorithm CIP.

**Collateral.** Outputs locked by a PQ key-hash credential must be accepted as both collateral inputs and collateral return addresses.

**Fees.** Witness bytes count toward transaction size and fees in the usual way. The algorithm CIP should propose any change to `maxTxSize` or `maxBlockBodySize` required by the design envelope.

### Governance Cutover

The governance cutover is the hard-fork initiation governance action that targets the protocol version which the Availability hard fork designates for it. It is ratified under the legacy rules: Constitutional Committee members, DReps and SPOs may vote on it with either legacy or PQ credentials. After it is enacted, only PQ credentials are active for governance.

**Conditions.** The ledger must not ratify the governance cutover unless all of the following hold at that epoch boundary:

- At least `availabilityMinEpochs` (36 epochs, about six months) have passed since the epoch in which Availability began, so that wallets, exchanges and custodians can support PQ addresses before legacy addresses stop receiving funds.
- Every sitting member of the Constitutional Committee has both a PQ hot credential and a PQ cold credential.
- DReps holding at least `governanceCutoverDRepThreshold` of active delegated voting stake have PQ credentials.

For the last two conditions, an authorized credential counts as a PQ credential. This draft proposes 0.8 for the DRep threshold as a starting point for discussion.

**Script credentials.** The ledger cannot tell from a script hash what a script checks, so a governance credential that is a script hash, native or Plutus, is not a legacy credential. It does not prevent ratification of the governance cutover, it counts toward the DRep condition, and its votes continue to count afterwards. After the governance cutover, a key-hash condition in a native script used as a governance credential is met only by a PQ witness under an authorization for that key hash. A Plutus script is evaluated as before, and its author is responsible for the signatures it checks.

From the epoch in which the governance cutover is enacted, the following rules apply.

**Vote counting.** Only PQ governance credentials are active. The ledger counts no vote cast by a legacy governance credential for any governance action.

A DRep whose credential is a legacy credential at the governance cutover is treated as inactive under the CIP-1694 rules. The stake delegated to it is left out of the active voting stake, which has the same effect as an abstention on every governance action. Such a DRep cannot register a PQ authorization afterwards. Its operator registers a new DRep under a PQ credential, and its delegators must delegate to the new DRep.

The stake of a pool that has no PQ voting credential is excluded from the SPO voting stake, both from the stake counted in favor and from the total. It is not counted as a vote against. Such a pool cannot obtain a PQ voting credential under its legacy cold key: from the governance cutover, neither a PQ authorization nor a CIP-0175 hot credential certificate signed by a legacy cold key is valid. The pool continues to produce blocks and its delegators continue to earn rewards. It regains a governance vote only by registering a new pool whose cold key has a PQ authorization, or by the recovery route of the retirement CIP.

Every sitting member of the Constitutional Committee holds PQ credentials at this point, because the governance cutover cannot be ratified otherwise.

**Status of Ed25519.** The ledger marks Ed25519 deprecated in `acceptedAlgorithms`. Witnesses under it are still accepted.

**No new legacy outputs.** A transaction must not create an output (including a collateral return output) to a legacy address. If a transaction spends legacy outputs, it must send every output (including change) to an address that is not a legacy address.

**No new legacy accounts.** A transaction must not register a legacy stake credential, and a Treasury withdrawal must not name a legacy reward account.

**No new legacy governance credentials.** A transaction must not register a DRep under a legacy credential, and an Update Committee action must not name a legacy credential as a member's cold credential.

**Spending and withdrawal.** Legacy outputs remain spendable, and legacy reward accounts remain withdrawable, under legacy keys and at full value.

**Staking.** Legacy stake credentials stay in the stake distribution, can still delegate, and continue to earn rewards until the stake cutover.

**Migration by owners.** An owner migrates in one of two ways. The first is to spend every legacy output to a PQ address, withdraw the balance of every legacy reward account to a PQ address, and delegate from a PQ stake credential. The second is to register a PQ authorization for every legacy payment and stake key the owner holds, within the deadlines for registration. Wallets should present either route as one workflow. Because the change from any spend has to go to an address that is not a legacy address, an active wallet migrates its payment keys through ordinary use.

### Stake Cutover

`stakeCutoverEpoch` is a protocol parameter that is initially unset. A parameter update may set it only after the governance cutover has been enacted, so that the decision is made under PQ credentials. It must be at least `stakeCutoverNoticeEpochs` (36 epochs, about six months) after the epoch in which the action that sets it is ratified. A further parameter update may change it under the same conditions until that epoch is reached, and not afterwards.

From `stakeCutoverEpoch`, the following rules apply.

**Stake distribution.** Legacy stake credentials are left out of every stake snapshot taken from `stakeCutoverEpoch`. Stake under a legacy stake credential then adds nothing to the pool it was delegated to, in leader election or in SPO voting stake, and nothing to the voting weight of the DRep it was delegated to. The test is the stake credential, not the payment credential of the output that holds the stake.

**Delegation.** A certificate that delegates a legacy stake credential to a stake pool or to a DRep is invalid. Delegations that legacy stake credentials made earlier have no effect.

**Rewards.** A legacy stake credential earns no rewards on any snapshot taken from `stakeCutoverEpoch`. Rewards earned on earlier snapshots are paid as usual.

**Reward accounts stay open.** A legacy reward account is not locked. Its balance can be withdrawn under the legacy key at full value, to an address that is not a legacy address. The legacy stake credential can be deregistered and its deposit returned. The CIP-1694 rule that a reward account must be delegated to a DRep before it can be withdrawn from does not apply to a legacy reward account from `stakeCutoverEpoch`, because such an account can no longer delegate.

**Restoring stake rights.** An owner regains stake rights by moving the value. The owner spends the outputs to an address whose stake credential is a PQ credential, withdraws the legacy reward balance to that address, and delegates from the PQ stake credential. A legacy stake credential cannot regain stake rights in place: from `stakeCutoverEpoch` a PQ authorization cannot be registered for it.

**Authorized stake credentials.** A stake credential that had a PQ authorization before `stakeCutoverEpoch` is an authorized credential. It stays in the stake distribution and continues to earn rewards. As from the moment of authorization, only the authorized PQ credential signs for it.

**Stake pools.** From `stakeCutoverEpoch`, a pool registration or update certificate must not name a legacy reward account or an owner that is a legacy stake credential. Rewards due to a pool whose registered reward account is a legacy reward account are not paid and stay in the reserves. Stake under an owner that is a legacy stake credential does not count toward the pool's pledge, so a pool that no longer meets its pledge earns no rewards, as under the existing rule. Operators should move the reward account and owner keys of their pools to PQ credentials before the stake cutover.

**What does not change.** Legacy outputs remain spendable under legacy keys at full value. A stake credential that is a script hash is not a legacy credential and is not affected. Enterprise addresses and bootstrap addresses carry no stake rights and are not affected.

**Example (informative).** A base address with a legacy payment key and a legacy stake key holds 10,000 ada, delegated to a pool, when the stake cutover takes effect. The 10,000 ada stops counting toward the pool and the owner's DRep, and it stops earning rewards. Nothing else changes: the owner can spend the 10,000 ada and withdraw the rewards already earned. A year later the owner restores the wallet in software that supports PQ credentials, sends the 10,000 ada and the reward balance to a PQ address, and delegates from the new stake credential. Rewards resume under the usual snapshot schedule.

### Protocol parameters

| Parameter | Type | Initial value | Changeable by |
|---|---|---|---|
| `acceptedAlgorithms` | map | Ed25519 active, plus the algorithms of the algorithm CIP | Parameter update (status, except that of Ed25519); hard fork (new algorithms) |
| `governanceCutoverDRepThreshold` | unit interval | 0.8 | Parameter update |
| `pqAuthDeposit` | lovelace | Equal to `stakeAddressDeposit` | Parameter update |
| `stakeCutoverEpoch` | epoch | unset | Parameter update after the governance cutover, at least `stakeCutoverNoticeEpochs` ahead |
| `availabilityMinEpochs` | epochs | 36 | Superseding CIP only |
| `stakeCutoverNoticeEpochs` | epochs | 36 | Superseding CIP only |

The two minimums are listed for completeness. They are constants of this CIP, not ledger parameters.

### Versioning

Changes to the parameters above within their limits are made by CIP-1694 parameter-update actions and do not require a new CIP. Adding an algorithm requires a companion CIP and a hard fork but no change to this CIP. Any change to the stages, the PQ authorization rule, the rules that begin at the governance cutover or the stake cutover, or the minimums requires a CIP that supersedes this one.

## Rationale: How does this CIP achieve its goals?

### How this CIP addresses CPS-0027

CPS-0027 asks which post-quantum signature schemes Cardano should adopt and whether to adopt more than one. This CIP answers the second question and defers the first. It requires at least two active quantum-resistant algorithms from different hardness families, because a break in one family should not leave the chain without a target. It leaves the choice of algorithms to the algorithm CIP, because that choice needs cryptographic review that is different in kind from review of a ledger mechanism.

The design envelope is set from the two standardized schemes CPS-0027 names, ML-DSA (FIPS 204) and SLH-DSA (FIPS 205). Falcon, if finalized as FIPS 206, and SQIsign, if standardized, both fit within it. The requirements a target must meet mirror the CPS-0027 criteria: published security review, a reference implementation suitable for `cardano-base`, key and signature size, and adoption elsewhere.

The PQ verification code that the ledger needs for witnesses is the same code CPS-0027 asks to expose as Plutus builtins. The two efforts should share one implementation and one identifier registry.

### Why the target algorithms are named elsewhere

The algorithm choice and the migration mechanism have different reviewers, different evidence, and different rates of change. Fixing a scheme here would tie a long-lived mechanism to a decision the community may need to revisit, and would repeat the scope problem that ended the earlier attempt in issue #413 and PR #441. The identifier interface keeps this CIP complete without that coupling: an implementor knows how a target is identified, hashed, verified, accepted and retired, and the design envelope bounds the sizes.

The separation has one limit. Governance can activate only algorithms whose verification code a hard fork has already added. The algorithms of the algorithm CIP must therefore be implemented before the Availability hard fork.

### Why governance credentials move first

Forging one holder's key yields that holder's funds. Forging enough Constitutional Committee, DRep and SPO keys yields control of ratification: the ability to pass a hard fork, block the response to a cryptographic break, or withdraw from the Treasury. The authorization channel must therefore be secured before anything it authorizes.

Governance credentials belong to a small, identifiable, and largely professional population that can be asked to rotate keys on a schedule. The cost is that DReps and SPOs that do not migrate lose their votes after the governance cutover. Delegators to a DRep that has not attached a PQ credential must be told in time, because their stake counts for nothing until the DRep does so or they delegate to another DRep.

The governance cutover is a hard fork and does not happen automatically at a threshold. The three governance bodies decide together, under the rules they are leaving, that enough voting weight has moved. Unmigrated DReps are then treated as inactive and unmigrated pools are left out of the tally, so that absent stake does not act as a vote against every later action.

The SPO voting credential follows the cold/hot split the Constitutional Committee already uses, and it uses the hot credential certificate of CIP-0175. This CIP does not define a pool voting certificate of its own, and it does not tie the vote to the Calidus key of CIP-0151. CIP-0175 already specifies the certificate as ledger state, with rules for overwriting and invalidating votes, and it explains why a key registered in metadata cannot authorize a ledger vote. It lets SPO votes become quantum-resistant without waiting for consensus-layer work.

### Why stake credentials have a deadline

Delegated stake is the source of power on Cardano. A pool's share of block production follows the stake delegated to it, an SPO's vote weighs what its pool holds, and a DRep's vote weighs what is delegated to the DRep. All of that delegation is set by stake keys, and most stake keys are already exposed on chain, because every delegation and every withdrawal publishes the key.

An adversary who can forge stake keys does not need to steal anything. Redelegating other people's stake to pools and DReps the adversary controls would move block production and voting weight while every coin stayed where it was. Securing the credentials that cast votes is not enough if the weight behind those votes can still be redirected with forged keys. The stake cutover closes that route: after it, only stake under PQ credentials counts.

The deadline costs the owner of a legacy stake key the rewards from the cutover onwards, and nothing else. The balance of the reward account and the value at the address are untouched. That is a strong reason to migrate and a small penalty for being late, since the owner can return at any time by moving the value.

### Why a late stake credential must move its funds

After the stake cutover a legacy stake credential cannot take a PQ authorization. If it could, the route this stage closes would stay open: whoever can forge the legacy key could sign the authorization, attach a PQ key of their own, and then delegate the stake. A legacy key is not secure enough to decide where stake goes, and that includes deciding which PQ key speaks for it.

Moving the value to an address with a PQ stake credential has no such weakness. The stake then sits under a credential that was quantum-resistant from the start. An adversary who can forge the owner's payment key could move the value too, but that is theft of the value, which this CIP does not claim to prevent and which the retirement CIP addresses.

Authorizations registered before the stake cutover are honored, because they were made while the legacy key was still trusted for the purpose and with notice of the deadline.

### Why payment credentials have no deadline here

A payment key controls only its owner's value. Leaving it under Ed25519 puts that value at risk and nothing else, so the case for forcing it to move is weaker than the case for governance and stake credentials, and the cost of forcing it is higher. A deadline for payment keys needs an answer to what happens to value that misses it, and that answer needs a recovery mechanism which does not yet exist in quantum-resistant form.

This CIP therefore makes the migration of payment keys possible, makes it the path of least resistance once legacy addresses stop receiving funds, and leaves the deadline to the retirement CIP. The two can be judged separately. A reader may accept that governance and staking must move and still want to debate how, and whether, legacy value is locked.

The separation has a cost, which the Scope section states: until the retirement CIP is adopted, governance cannot stop spends under legacy keys without a hard fork.

### Why existing credentials can take a PQ authorization

Moving to a new address is the cleanest migration, but it is not always the cheapest one, and for some holders it is not possible. The alternative to that route would be a separate rotation certificate for each kind of credential, such as DReps and pool cold keys. PQ authorization is one rule for every Ed25519 key: the owner attaches a PQ credential, which signs in place of the old key from then on.

The reasons are these:

- **Nothing has to move.** An exchange deposit address, a DRep ID, a pool ID, and a key hash written into a native script or a script datum all stay valid. Plutus scripts that check a required signer by key hash continue to work, because the ledger accepts the authorized PQ credential for that key hash.
- **Protection starts at once.** From the moment the authorization is registered, the legacy key signs nothing for that key hash, so a later break of Ed25519 cannot touch it.
- **Delegations and voting records carry over.** A DRep or a pool keeps its identifier, so delegators do not have to act.

The pattern is not new to Cardano. A Constitutional Committee cold credential authorizes a hot credential in the same way, and CIP-0175 extends that to pools.

PQ authorization has costs. Each authorization is an entry in ledger state, which the deposit prices. Every signature after it is a PQ signature. An ML-DSA-65 witness is about 5,300 bytes against about 100 for Ed25519, which adds roughly 0.23 ada to a transaction for each signature at the current fee of 44 lovelace per byte. A hardware wallet can use an authorization only if the device can hold the PQ key and sign with it.

### Why an authorization is one-way and has a deadline

The alternative is to let the legacy key keep signing after an authorization, so that the larger PQ signatures can be put off. That would leave an authorized credential exactly as exposed as an unauthorized one until Ed25519 is retired. An owner who has taken the trouble to attach a PQ key should be protected from that moment, so the legacy key stops signing as soon as the authorization is registered, and nothing returns control to it.

The deadlines follow from the same reasoning as the stages. Each role has a point after which this CIP no longer trusts Ed25519 for it: the governance cutover for governance credentials and the stake cutover for stake credentials. A legacy key that is not trusted to vote or to delegate cannot be trusted to name the PQ key that will vote or delegate in its place. Authorizations registered before the deadline are honored, because they were made while the legacy key was still trusted for the purpose and with notice of the deadline.

The deadline may be hard on a DRep or a pool that misses the governance cutover. The DRep would have to register again and win back its delegators, and the pool has no governance vote until it registers again or proves its seed under the retirement CIP. However, the notice is long enough for anyone who is actively engaged in governance. This CIP requires at least `availabilityMinEpochs` (proposed 36 epochs, about six months) between Availability and the governance cutover. The DRep activity period, the protocol parameter `dRepActivity`, is 20 epochs on mainnet at the time of writing (epoch 672), and a DRep that neither votes nor updates its registration for that long is already treated as inactive. The shortest possible wait before the cutover is therefore almost twice the period within which an engaged DRep has to act in any case, so an engaged DRep will be aware of the deadline and able to move before it. The governance cutover cannot be ratified until DReps holding `governanceCutoverDRepThreshold` of voting stake have moved, which limits how much voting weight is affected.

### What PQ authorization does not fix

The ledger accepts the first valid authorization for a key hash, and the legacy signature on it is the only evidence of who registered it. If a key has already been compromised when its authorization is registered, the adversary can attach a PQ key of their own. Because an authorization is one-way, the rule that protects an owner who acts first then protects the adversary: the owner's legacy key no longer signs, and the owner cannot displace the adversary's PQ key under this CIP.

For a payment key the loss is the owner's funds, which a forged key could have taken in any case. For a governance credential the loss is wider. An adversary who authorized a PQ key for a DRep would hold that DRep's identifier, its voting record and every delegation made to it, and would keep them after the governance cutover. An adversary who did the same to enough DReps, pools or Constitutional Committee members before the cutover would carry forged control of governance across it, into the period in which this CIP treats governance as secure.

This CIP relies on three things to prevent that, and none of them is a ledger rule that tells a rightful authorization from a forged one:

- The governance cutover is meant to be completed while Ed25519 is still believed secure. The deadlines mean that no authorization for a governance credential can be made after it.
- Authorizations are public. A DRep, a pool operator or a committee member who sees an authorization they did not make can say so, and delegators can move their stake.
- The retirement CIP lets an owner who holds the wallet's seed replace any authorization with a recovery proof. That remedy is not available until the retirement CIP is in the ledger, and never for a key that has no seed phrase.

Whether governance needs stricter protection than this is posed in the Open Questions.

### Why each step is triggered by governance

No step in this procedure occurs on a date written into this CIP. The Availability hard fork, the governance cutover and the stake cutover are each a governance action, and the periods in this CIP are minimums that bound those actions. If the threat develops faster, governance can act as soon as the minimums allow. If adoption lags, governance can wait. The fixed minimums tell holders the least notice they will receive, whatever governance decides.

### Why legacy addresses stop receiving at the governance cutover

If legacy addresses can still receive funds, the legacy set does not shrink. Wallets and exchanges keep paying to old addresses, and each payment creates another output to migrate. Blocking new legacy outputs makes every spend a migration: the change has to go to an address that is not a legacy address, so an active wallet moves through ordinary use. Nothing is taken from anyone by this rule, since every legacy output stays spendable.

The rule begins at the governance cutover because that is the point at which the network has declared Ed25519 unfit for its own decisions. It would be inconsistent to keep creating new value under a scheme the ledger no longer trusts for a vote. The minimum length of Availability exists so that PQ addresses are widely supported before the rule applies. The rule also fixes the set of legacy outputs, which can only shrink from that point.

### Why hybrids are accepted

A hybrid credential is a valid migration target. It is not a legacy credential, so none of the rules for legacy credentials apply to it. This lets cautious holders and institutions move without relying on a single new algorithm. Hybrids are not treated as an end state, because they keep the classical component in every witness and pay for two signatures. The accepted-algorithm set gives the classical component its own retirement epoch, after which the ledger verifies only the quantum-resistant half, and hybrid holders need not act.

### Alternatives considered

- **Voluntary migration for every credential.** Rejected for governance and stake credentials, because unmigrated voting weight and unmigrated stake are a risk to everyone and not only to their owners. Adopted for payment credentials.
- **A deadline for payment credentials in this CIP.** Left to the retirement CIP, because it needs a recovery mechanism and a decision about unrecovered value, and neither should delay the protection of governance and staking.
- **Stopping rewards but leaving legacy stake in the stake distribution.** Rejected because the stake would still count toward pools and DReps, which is the risk the stake cutover exists to remove.
- **Letting a late stake credential return by PQ authorization.** Rejected for the reasons given above: the authorization would be signed by the key that is no longer trusted.
- **Letting the legacy key keep signing after a PQ authorization.** Rejected because the authorized credential would then be no safer than before until Ed25519 was retired.
- **Locking legacy reward accounts at the stake cutover.** Rejected because it takes from the owner more than the risk requires. The risk is in delegation, not in withdrawal.
- **Script-based post-quantum wallets only**, as described in CPS-0027. Complementary but insufficient on its own, as it protects holders who act but does not cover governance credentials or stake credentials.

### Backward compatibility

Availability is additive for holders. Existing credentials, addresses, witnesses, and certificates remain valid, and existing tooling continues to work for legacy credentials. A PQ authorization changes no address and no identifier. The governance cutover changes the meaning of governance votes, which affects DReps and SPOs that do not migrate, and it prevents legacy addresses from receiving funds, which affects every wallet, exchange, and dApp that still pays to them. The stake cutover removes legacy stake credentials from the stake distribution, which affects every delegator, pool operator and staking service that has not moved. Each of these is announced in advance, with the schedule visible in ledger state. No stage of this CIP prevents a legacy key from spending or withdrawing.

### Open Questions

The design decisions in this CIP are made in the Specification. The questions below are about implementation and parameters, and they need answers from the teams named before the Specification is final.

1. **Governance cutover threshold.** The 0.8 threshold for DReps is a proposal for discussion. Too high a threshold lets a minority delay the procedure; too low a threshold leaves a large share of voting weight under classical keys. This draft sets no threshold for SPOs. If few pools have PQ voting credentials at the governance cutover, SPO votes after that point rest on a small share of pool stake.
2. **Stricter protection for governance.** PQ authorization cannot tell a rightful owner from an adversary who has already forged the key (see What PQ authorization does not fix). The question is whether governance credentials should be held to a stricter rule than other credentials, and at what cost. Candidates are:
    - **No authorization for governance credentials.** Every DRep registers anew under a PQ credential, every pool takes a PQ hot credential or registers anew, and delegators delegate again. A forged key then inherits nothing, because delegations do not carry over. The cost is that every delegator must act, and stake that does not move drops out of governance.
    - **An earlier deadline.** Authorizations for governance credentials close at a fixed point well before the governance cutover, so that the cutover vote can take into account any authorization that has been disputed.
    - **A waiting period.** An authorization for a governance credential takes effect only after a number of epochs, during which delegators are notified and can move. The legacy key cannot be allowed to cancel it, since a forger holds that key too.
    - **A second factor.** An authorization for a governance credential must also be endorsed in some way a forger cannot reproduce, such as a vote of the Constitutional Committee for its own members, or a threshold of a DRep's delegated stake.
   Each of these makes the cutover slower or more demanding. The authors want reviewers' views on whether the protection is worth that.
3. **Stake cutover and the reward calculation.** The ledger team should confirm how the exclusion of legacy stake credentials fits the snapshot schedule, what happens to rewards due to a pool whose reward account is a legacy reward account, and whether the exemption from the DRep-delegation requirement for withdrawals is acceptable.
4. **Size of the stake that leaves.** If a large share of stake has not migrated by the stake cutover, active stake falls sharply at one boundary, which changes pool rankings, saturation and the security margin of consensus. A threshold condition on the stake cutover, like the one on the governance cutover, would guard against that, at the price of letting inaction delay it.
5. **Who approves the stake cutover.** In this draft `stakeCutoverEpoch` is set by an ordinary parameter update. The question is whether it should be a security-relevant parameter, so that SPOs also vote on it.
6. **Dependency on CIP-0175.** This draft relies on CIP-0175 for SPO hot credentials. CIP-0175 has status Proposed and needs a hard fork of its own. Its author and the ledger team should confirm that it can ship in or before the Availability hard fork, that a hot credential can be a PQ credential, and how its rule that a cold vote overrides a hot vote applies after the governance cutover.
7. **Address encoding.** The header value and byte layout for PQ addresses need agreement with the CIP-0019 maintainers.
8. **Outputs locked by scripts.** A Plutus script cannot be classified by signature algorithm. Classical-signature checks inside Plutus scripts are not addressed by this CIP, and script authors must migrate their contracts using post-quantum Plutus builtins. A PQ authorization keeps a key hash usable as a required signer, which covers Plutus scripts that check signers by key hash, but it does not help a script that verifies an Ed25519 signature itself.
9. **Interim governance protection.** Constitutional Committee and DRep credentials can already be Plutus script hashes. Hash-based one-time or few-time signatures can be verified with Plutus's existing hash builtins. If benchmarking shows the cost fits within execution budgets, governance bodies could adopt such credentials before the Availability hard fork.
10. **PQ authorization.** The ledger team should confirm the size of the state that PQ authorizations add, given one entry for each key hash and wallets that hold many payment keys, and whether many authorizations can be registered compactly in one transaction. The deposit is a proposal for discussion. An authorization takes effect at once and is never returned to the legacy key in this draft, and the ledger team should confirm that a deposit which is never refunded is acceptable. Further questions are whether bootstrap (Byron) addresses can take an authorization and whether the authorized credential may be a script.

## Path to Active

### Acceptance Criteria

- [ ] The algorithm CIP, specifying at least two quantum-resistant algorithms from different hardness families, is merged with status Proposed.
- [ ] CIP-0175 allows a hot credential to be a PQ credential, and is implemented in or before the Availability hard fork.
- [ ] The Availability hard fork is ratified and enacted on mainnet.
- [ ] At least three widely used wallets and two major exchanges support PQ credentials.
- [ ] The governance cutover conditions hold, and the governance cutover is ratified and enacted on mainnet.
- [ ] `stakeCutoverEpoch` is set on mainnet by a parameter update that counts only PQ credential votes.

This CIP will become Active when the stake cutover takes effect on mainnet. Thereafter the procedure is governed by the ledger state and governance parameters, and not by further changes to this document.

### Implementation Plan

This proposal requires two hard forks: the Availability hard fork, which carries the rules for every stage (the later rules activate from ledger state and protocol parameters), and the governance cutover. CIP-0175 also needs a hard fork, which may be the Availability hard fork. Quantum-resistant block production requires its own hard fork under the consensus-layer CIP, on its own schedule.

- [ ] Enlist core developers of the ledger for the ledger rules, certificates and parameter changes.
- [ ] Enlist each active node implementation team, so that algorithm identifiers and acceptance rules behave identically in every node.
- [ ] Coordinate with the consensus and research teams working on quantum-resistant KES, VRF and operational certificates, so that the two efforts proceed in parallel.
- [ ] Coordinate with the author of CIP-0175 on PQ hot credentials, and with the authors of CIP-0151 on post-quantum Calidus keys.
- [ ] Coordinate with Intersect committees on governance-credential tooling and the governance cutover.
- [ ] Coordinate with the authors of CPS-0027 and of any Plutus builtin CIP, so that ledger witnesses and Plutus builtins share one implementation and one identifier registry.
- [ ] Enlist wallet vendors for key derivation, migration tooling, and hybrid support.
- [ ] Run a public migration campaign with wallet vendors, exchanges, stake pool operators, Intersect and community groups. It must tell every delegator that stake under a legacy stake key stops earning rewards at the stake cutover, and that the remedy is either to register a PQ authorization before that epoch or to move the value to a PQ address at any time. It must tell every DRep, pool operator and Constitutional Committee member that a PQ authorization for a governance credential can be registered only before the governance cutover.
- [ ] Coordinate off-chain release signing for node software, so that the governance cutover is not distributed under classical-only signatures.

## References

- [CIP-0001: CIP Process][CIP-0001]
- [CPS-0027: Approaches to post-quantum signatures][CPS-0027]
- [CIP-0019: Cardano Addresses][CIP-0019]
- [CIP-1852: HD Wallets for Cardano][CIP-1852]
- [CIP-1694: A First Step Towards On-Chain Decentralized Governance][CIP-1694]
- [CIP-0151: On-Chain Registration - Stake Pools][CIP-0151]
- Wiley, R. [CIP-0175: Stake Pool Hot Credentials][CIP-0175]. Cardano Improvement Proposal, 2026.
- [Issue #413: Post-quantum Signatures][issue-413] and [PR #441: Post Quantum signatures and native wallets][pr-441] (earlier attempt, closed)
- [FIPS 204: Module-Lattice-Based Digital Signature Standard][FIPS-204]
- [FIPS 205: Stateless Hash-Based Digital Signature Standard][FIPS-205]
- [NIST IR 8547: Transition to Post-Quantum Cryptography Standards][NIST-IR-8547]
- Office of the National Cyber Director, National Security Agency, and Cybersecurity and Infrastructure Security Agency. [Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities][us-joint-statement]. 2 December 2026.
- Cloudflare. [Cloudflare will be fully post-quantum in 2027][cloudflare-2027]. 3 December 2026.
- David, B., Gaži, P., Kiayias, A., and Russell, A. [Ouroboros Praos: An adaptively-secure, semi-synchronous proof-of-stake blockchain][praos]. EUROCRYPT 2018.
- Malkin, T., Micciancio, D., and Miner, S. Efficient Generic Forward-Secure Signatures with an Unbounded Number of Time Periods. EUROCRYPT 2002.
- Lopp, J., Papathanasiou, C., Smith, I., Ross, J., Vaile, S., and Dallaire-Demers, P.-L. [BIP-361: Post Quantum Migration and Legacy Signature Sunset][BIP-361]. Bitcoin Improvement Proposal, 2026.
- Hoskinson, C. [Midnight and Cardano's Response to the NSA Announcement][hoskinson-nsa]. YouTube livestream, 2 December 2026.
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. Legacy Signature Retirement (draft CIP).

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[CIP-0001]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0001
[CPS-0027]: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0027
[CIP-0019]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0019
[hoskinson-nsa]: https://www.youtube.com/watch?v=qXiUB42jSjY
[CIP-1852]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-1852
[CIP-1694]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-1694
[CIP-0151]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0151
[CIP-0175]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0175
[issue-413]: https://github.com/cardano-foundation/CIPs/issues/413
[pr-441]: https://github.com/cardano-foundation/CIPs/pull/441
[FIPS-204]: https://csrc.nist.gov/pubs/fips/204/final
[FIPS-205]: https://csrc.nist.gov/pubs/fips/205/final
[NIST-IR-8547]: https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8547.ipd.pdf
[us-joint-statement]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/
[cloudflare-2027]: https://blog.cloudflare.com/project-quantum-leap/
[praos]: https://eprint.iacr.org/2017/573
[BIP-361]: https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki
