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

Every signature that controls value or governance on Cardano today relies on Ed25519, which a sufficiently capable quantum computer, or a classical cryptanalytic advance against the discrete logarithm problem, would break. This CIP specifies how Cardano introduces quantum-resistant credentials, and how governance makes them mandatory for the credentials that govern the chain.

The algorithms are named in a companion CIP and activated or retired by CIP-1694 governance. The procedure has two stages. At **PQ Readiness**, a hard fork makes quantum-resistant credentials, witnesses and addresses available to everyone, and lets DReps, Constitutional Committee members and stake pools move their existing identities onto keys of any accepted algorithm through the certificates they already use. Using them is voluntary. At **PQ Enabled**, governance retires Ed25519 for governance roles by ordinary protocol-parameter updates, without a further hard fork. A DRep, pool or committee member without a key of an accepted algorithm is then paused, not removed, until it rotates.

Migration of payment and stake credentials is voluntary under this CIP. Registration deadlines, forced migration of payment and stake credentials, blocking legacy addresses from receiving funds, and the recovery of value left under legacy keys are the subject of a separate proposal, Legacy Signature Retirement.

Two child CIPs carry the detail this CIP depends on. [Post-quantum migration: technical foundations and transition mechanisms][CIP-PR-1371] (hereafter #1371) sets out measured capacity costs, candidate constructions for operational certificates, KES and VRF, and checkpoints of chain history. [CIP-0175][CIP-0175] carries the pool changes: the hot credential for SPO votes and rotation of a pool's cold credential. This CIP specifies the ledger credential rules and refers to them for the rest. It does not choose the post-quantum algorithms, does not specify quantum-resistant block production, and does not itself authorize any hard fork.

## Motivation: Why is this CIP necessary?

### What has to be secured first

Ed25519 protects three things on Cardano: the votes that decide what the ledger does, the stake that decides who produces blocks and how much each vote weighs, and the value that holders keep.

Forging one holder's payment key yields that holder's funds. Forging governance keys yields control of ratification. Forging stake keys yields control of delegation, which is where DReps and stake pools get their power. #1371 (section 1.2, Figure 1) sets out these dependencies in full.

This CIP secures the authorization channel first. It makes quantum-resistant credentials available for every role at once, and gives governance a parameter with which to require them for governance roles as soon as it judges the threat warrants it. Requiring them for stake and payment credentials needs deadlines, a recovery mechanism and a decision about value that does not move, and those are left to the retirement CIP so that this one can be implemented and deployed first.

A holder who never migrates a payment key keeps full use of it under this CIP. Whether and when the legacy signature scheme is switched off for payments and staking is a separate decision, set out in the Legacy Signature Retirement proposal (the retirement CIP). This CIP can be accepted, implemented and completed without it.

### Child CIPs

This CIP is the parent of the post-quantum credential work, and refers to two child CIPs for detail it does not repeat:

- **[#1371][CIP-PR-1371], technical foundations.** It assesses candidate primitives, measures the effect of larger keys and signatures on transaction capacity, storage and block diffusion, and proposes migration paths for pool identities and operational certificates, KES, slot leader election, payment, stake and governance credentials, scripts, recovery and historical checkpoints. This CIP adopts its direction for governance credentials (section 2.5) and its credential format (section 2.4.1), with the addition that addresses carry the scheme, and cites its sections for the technical detail throughout.
- **[CIP-0175][CIP-0175], stake pool hot credentials.** By Ryan Wiley. A pool's cold credential authorizes a hot credential for governance votes by a ledger certificate. For post-quantum use it also lets the hot credential be of any accepted algorithm, and lets a pool rotate its cold credential while keeping its pool ID, through re-registration or a pool update certificate. This CIP depends on it for SPO votes and pool cold credentials and defines no pool certificate of its own.

### Prior work

**BIP-361.** This proposal was inspired by [BIP-361][BIP-361], "Post Quantum Migration and Legacy Signature Sunset", by Jameson Lopp, Christian Papathanasiou, Ian Smith, Joe Ross, Steve Vaile and Pierre-Luc Dallaire-Demers. BIP-361 argues that a migration of this kind needs a pre-announced, protocol-enforced deadline in order to finish, that vulnerable addresses should first stop receiving funds and only later lose anything else, and that value which did not move needs a rescue protocol. All three elements are taken up in the retirement CIP. This CIP provides what they build on: credentials to migrate to, addresses that show which scheme protects them, and a governance parameter that can retire a scheme role by role.

**Community discussion.** On 2 December 2026 Charles Hoskinson presented his thinking on cryptographic agility for Cardano in a public livestream ([Hoskinson, 2026][hoskinson-nsa]). Several elements of this CIP are in agreement with the priorities he proposed: an upgrade mechanism for signature algorithms as the first priority, hybrid signatures that pair Ed25519 with a post-quantum scheme, the use of more than one hardness family, and voluntary migration.

### Scope

This CIP covers the credentials that sign governance votes and the credentials that hold value: Constitutional Committee, DRep and stake pool voting credentials, pool cold credentials in their ledger role, and payment and stake credentials. It makes quantum-resistant credentials available for all of them. It makes them mandatory only for governance roles, and only when governance chooses.

It does not make Cardano quantum-resistant on its own, for three reasons.

**Block production.** Block production relies on KES keys, VRF keys and operational certificates, and replacing them is consensus-layer work. #1371 (sections 2.1 to 2.3) proposes the constructions: operational certificates that carry the cold key and signature only when introduced, a KES scheme identifier with classical KES kept until a governance parameter makes PQ KES mandatory, and a VRF whose post-quantum construction is still a research dependency. A consensus-layer CIP will specify them. This CIP follows the same pattern, in which a hard fork adds a scheme and a parameter enforces it, and requires nothing of the consensus-layer changes. Neither effort waits for the other.

**Retirement of Ed25519 for payments and staking.** This CIP carries no rule that switches off Ed25519 for payment or stake credentials, no registration deadlines, and no rule that stops legacy addresses from receiving funds. If Ed25519 were broken before the retirement CIP is adopted, governance would be protected, and value and delegation under legacy keys would not be. The retirement CIP uses the per-role statuses defined here, so its rules can follow without a change to this CIP.

**Scripts and related protocols.** Plutus scripts that verify classical signatures themselves, native minting policies under legacy keys, and protocols such as Hydra, Mithril, Peras and Leios have their own migration needs (#1371, sections 1.2 and 2.6). This CIP makes PQ key hashes usable in native scripts and as required signers, and leaves the rest to their own proposals.

### Relationship to CPS-0027

[CPS-0027][CPS-0027] establishes that Cardano script developers have no practical way to verify post-quantum signatures and asks which schemes should become Plutus builtins. It describes itself as one part of a larger effort to make Cardano ready for post-quantum security. This CIP addresses the ledger side of that effort. It depends on the same choice of schemes that CPS-0027 calls for, and it answers the questions CPS-0027 poses for solutions in the Rationale.

CPS-0027 also identifies a second use case: smart-contract wallets that would let holders protect themselves without ledger changes. #1371 (section 2.6.2) shows that hash-based signatures can already be verified within one transaction's execution budget. That approach helps holders who act, but it does nothing for pool votes or pool certificates, which cannot be scripts.

### The exposure surface on Cardano

Payment credentials on Cardano are Blake2b-224 hashes of verification keys, so an output's key is not on chain until the output is spent. The protection is partial, and it does not extend to the most important keys:

- Every spend publishes the verification key in the witness set. Any address that has spent once and still holds value has an exposed key.
- Stake credentials are exposed by delegation and withdrawal certificates. A majority of ada is delegated, so most stake keys are already on chain.
- Governance credentials are exposed every time they vote. DRep credentials, Constitutional Committee hot and cold credentials, and the stake pool cold keys that sign SPO votes are Ed25519 key hashes, or scripts built from them. An adversary who can forge enough of these keys can ratify or block any governance action, including the hard fork that would deploy a fix.
- Stake pool operators hold a cold key (pool identity, operational certificates, governance votes), a KES key (a key-evolving scheme built by the sum composition of Malkin, Micciancio and Miner over Ed25519) and a VRF key (ECVRF over Curve25519), in the roles that [Ouroboros Praos][praos] assigns to them. Forging the cold key lets an adversary issue an operational certificate for a KES key of its own and produce blocks as the pool.

#1371 (section 1.2, Table 2) gives the exposure and replacement direction for each component.

### Timing

[NIST IR 8547][NIST-IR-8547] proposes disallowing quantum-vulnerable digital signature algorithms, including EdDSA, after 2035 for United States federal systems, with lower-strength parameter sets deprecated after 2030. Cardano is not bound by that schedule, but it is a public reference point that procurement, custody and regulatory counterparts will apply.

Those dates assume a threat that arrives with quantum hardware. In December 2026 the Office of the National Cyber Director, the National Security Agency and the Cybersecurity and Infrastructure Security Agency stated jointly that frontier artificial intelligence models have solved previously unsolved problems in mathematics, and that the companies developing them "have disclosed discoveries that impact the security of some cryptography currently in use" ([joint statement][us-joint-statement]). The agencies assessed that these advances pose no immediate and widespread threat to that cryptography, and called for digital infrastructure to be upgraded expeditiously. One day later Cloudflare moved its target for completing its own migration to post-quantum cryptography, including authentication, from 2029 to 2027, citing AI-accelerated research and the joint statement ([Cloudflare][cloudflare-2027]). The NSA statement does not identify the cryptography affected, and this CIP does not assume that it includes Ed25519, but it does reinforce the need for prompt action. #1371 concludes that Cardano should prepare for post-quantum cryptography to be needed as early as 2027.

The relevant event is any method of recovering a private key from a public key, whether it is run on quantum hardware or comes from new classical mathematics. We cannot bound the date of this event with confidence. It may be next year or in ten years, and until it arrives larger post-quantum signatures cost capacity and fees for no benefit (#1371, section 1.4). This CIP therefore separates readiness from enforcement. The hard fork makes everything ready, and enforcement is a parameter that governance can set quickly if an attack looks viable, or never.

### Stakeholders

- **Ada holders**, who need a migration path and a clear statement of what this CIP does and does not require of them.
- **Constitutional Committee members, DReps and SPOs**, whose credentials authorize every later step and should move first.
- **Wallet, exchange and custody providers**, who carry most of the migration work for end users.
- **Ledger, consensus and node implementors**, including teams building alternative node implementations, who must implement identical acceptance rules.
- **dApp developers**, whose contracts may hold value under legacy credentials and who depend on the Plutus builtins CPS-0027 calls for.

## Specification

The key words "must", "must not", "should", and "may" in this document are to be interpreted as described in RFC 2119. CDDL fragments extend the Dijkstra-era ledger CDDL and have new indices that follow the last index used in that era and must be confirmed with the ledger team before implementation.

### Definitions

- **Algorithm identifier.** A two-byte identifier for a signature algorithm. A hybrid has an identifier of its own.
- **Role.** The purpose a credential serves: payment, stake, DRep, Constitutional Committee cold, Constitutional Committee hot, pool cold, or pool hot (the hot credential of CIP-0175).
- **Accepted-algorithm set.** A protocol parameter that assigns each implemented algorithm a class and, for each role, a status of active, deprecated, or retired.
- **Algorithm CIP.** A companion CIP on which this one depends. It assigns algorithm identifiers and specifies each algorithm.
- **Retirement CIP.** The Legacy Signature Retirement proposal. This CIP does not depend on it.
- **PQ key hash.** A key hash computed under the rule in Credential hashing below, for an algorithm other than Ed25519.
- **PQ credential.** A key-hash credential whose algorithm is quantum-resistant or a hybrid.
- **PQ witness.** An algorithm identifier, a verification key and a signature, carried in the transaction witness set.
- **Authorized key.** The credential that signs for a DRep, a Constitutional Committee member or a pool in place of the key it registered with. It may be of any algorithm accepted for the role, and it can be replaced.
- **Legacy key.** An Ed25519 key.
- **Legacy address.** An address in a CIP-0019 format without algorithm tags. Every bootstrap (Byron) address is a legacy address.
- **Tagged address.** An address in the format defined under Addresses below, which carries the algorithm identifier of each key-hash part.
- **PQ Readiness.** The stage that begins with the PQ Readiness hard fork.
- **PQ Enabled.** The state of a role once governance has retired Ed25519 for it.

### Algorithm identifiers and the accepted-algorithm set

This CIP names no specific target algorithm. It does, however, define the interface that every target must fit, the rule that the ledger uses to accept a target, and the procedure for retiring one, role by role.

**Identifiers.** Each signature algorithm the ledger can verify has a two-byte identifier. Ed25519 is assigned identifier 0. Identifiers for quantum-resistant algorithms are assigned by the algorithm CIP, which must define for each one its encoding, verification-key and signature sizes, verification procedure, and deterministic derivation from a wallet seed.

**Hybrids.** A hybrid that pairs a classical algorithm with a quantum-resistant one is a single algorithm with its own identifier, assigned by the algorithm CIP. Its verification key and signature are the encodings the algorithm CIP defines, and a hybrid signature is valid only if both components verify, so it stays secure while either component does. #1371 (section 2.1.3) gives the construction.

**Credential hashing.** Ed25519 key hashes are unchanged: Blake2b-224 of the verification key. A PQ key hash is Blake2b-224 over a fixed domain-separation tag, the two-byte algorithm identifier and the bytes of the verification key. The tag separates PQ key hashes from legacy ones, and binding the identifier into the hash prevents the same key from being presented under two algorithms. A PQ key hash is 28 bytes, like a legacy one, so it can stand wherever a key hash stands today (#1371, section 2.4.1).

**Accepted-algorithm set.** A new protocol parameter, `acceptedAlgorithms`, maps each implemented algorithm identifier to a class and to a status for each role. The class is classical, quantum-resistant or hybrid. It is fixed by the hard fork that adds the algorithm and cannot change. The status is active, deprecated or retired. A witness under an algorithm whose status is active or deprecated for a role satisfies a requirement for that role. A witness under an algorithm whose status is retired for a role does not, except as provided under Rotation after retirement.

**Changing a status.** A status is changed by a protocol-parameter-update governance action. `acceptedAlgorithms` belongs to the security group, so SPOs vote on changes to it. Under this CIP, the status of Ed25519 may be changed for the DRep, Constitutional Committee cold, Constitutional Committee hot, pool cold and pool hot roles. Its status for the payment and stake roles stays active, and only the retirement CIP may change it. The status of any other algorithm may be changed for any role, so that a quantum-resistant algorithm found to be weak can be retired once a hard fork has added its replacement. Adding an algorithm the ledger does not yet implement requires a hard fork, because the ledger must contain the verification code. A parameter update must not leave a role with no active algorithm.

**Requirements for a target.** The PQ Readiness hard fork must implement at least two quantum-resistant algorithms that rest on different hardness assumptions, so that a break in one family does not leave the chain without a target. Governance should mark an algorithm active only if: it is published as a standard or has received equivalent public review; its verification-key and signature sizes fall within the design envelope below; and it has a deterministic derivation from a wallet seed.

**Design envelope.** Witnesses are algorithm-tagged byte strings with generous CDDL bounds; exact sizes live in the algorithm CIP and its implementation. `maxTxSize`, `maxBlockBodySize` and `maxBlockHeaderSize` remain protocol parameters, to be set from benchmarks. The envelope is stated per transaction rather than per witness, because that is where the limit bites: under the current 16,384-byte `maxTxSize`, two SLH-DSA-SHA2-128s signatures (7,856 bytes each) leave about 672 bytes for the rest of the transaction, and a 2-of-3 multisignature spend does not fit. For a non-hybrid witness the envelope covers a verification key of up to 2,592 bytes and a signature of up to 7,856 bytes, which includes ML-DSA-44, ML-DSA-65 and ML-DSA-87 from FIPS 204 and SLH-DSA-SHA2-128s from FIPS 205. #1371 (section 1.4) measures the capacity cost: with today's block limits, ML-DSA-44 witnesses would leave about 19% of current transaction capacity and Falcon-512 about 36%.

```cddl
; Algorithm identifiers, assigned by the algorithm CIP. Hybrids have
; identifiers of their own.
alg_id    = uint .size 2        ; 0 = Ed25519

; Credentials are unchanged. A PQ key hash is
;   Blake2b-224(pq_domain_tag || alg_id as 2 bytes || verification key)
credential = [0, addr_keyhash]   ; Ed25519 or PQ key hash
           / [1, script_hash]

; New protocol parameter: accepted-algorithm set
alg_class  = 0 / 1 / 2          ; classical / quantum-resistant / hybrid
alg_status = 0 / 1 / 2          ; active / deprecated / retired
alg_role   = 0 / 1 / 2 / 3 / 4 / 5 / 6
             ; payment / stake / drep / cc_cold / cc_hot / pool_cold / pool_hot
accepted_algorithms = { * alg_id => [alg_class, { * alg_role => alg_status }] }
```

### Stages

The procedure has two stages. Each is started by a governance action, and every boundary is an epoch boundary determined by ledger state, so all nodes agree without off-chain judgment.

| Stage | Begins when | Ledger behavior |
|---|---|---|
| 1. PQ Readiness | The PQ Readiness hard fork activates (the accepted-algorithm set, PQ witnesses and tagged addresses, authorized keys for governance and pools, at least two active quantum-resistant algorithms). | PQ and hybrid credentials accepted everywhere, alongside legacy ones. Ed25519 active for every role. DReps, committee members and pools may move to authorized keys of any accepted algorithm. |
| 2. PQ Enabled | A parameter update retires Ed25519 for one or more governance roles. | Witnesses under Ed25519 no longer satisfy requirements for those roles. DReps, pools and committee members without an accepted key for a retired role are paused until they rotate. |

PQ Enabled can be reached for all governance roles in one parameter update or role by role, and quickly or never. This CIP sets no minimum notice period. The readiness evidence governance should look at before retiring a role is described under PQ Enabled.

**After PQ Enabled.** This CIP has no further stage. Legacy payment keys can spend, and legacy stake keys can delegate and withdraw, for as long as Ed25519 remains active for those roles. The retirement CIP specifies what follows.

**Bootstrap.** The PQ Readiness hard fork is authorized under classical credentials, because no other credentials exist before it. A parameter update that retires Ed25519 for a role is ratified under the credentials active when it is voted on, so governance should move its own members to accepted keys and retire Ed25519 for governance roles while classical signatures are still believed secure.

**Block production.** The stages do not depend on the consensus-layer changes described under Scope. Pool cold credentials in their ledger role, which is to sign pool certificates, follow this procedure. Their role in operational certificates is governed by the consensus-layer CIP (#1371, section 2.1).

### Governance and operator credentials

The PQ Readiness hard fork must introduce the following. It introduces PQ payment and stake credentials at the same time, as described in the next section.

**Authorized keys.** A DRep, a Constitutional Committee member or a pool may move its identity onto a key of any algorithm accepted for the role, by the certificates below. The identifier does not change, so delegations, deposits and voting records carry over and delegators do not need to act. A rotation is witnessed by the current signing credential and by the new credential, which proves possession of the new key. A later rotation replaces the authorized key in the same way. There is no rule that a rotation is one-way: a holder may move from one accepted algorithm to another, and security comes from governance retiring the algorithms that are no longer trusted. This follows the binding approach of #1371 (sections 2.1.4 and 2.5.1), using existing certificates in place of new binding certificates.

**DRep credentials.** DReps may register with a PQ credential. An existing DRep sets an authorized key with the DRep update certificate, which gains an optional field for it. From then on the authorized key, and not the registered credential, witnesses the DRep's votes, updates and retirement. The DRep ID, the deposit, the delegations and the voting record stay as they are.

**Constitutional Committee hot credentials.** A member's existing cold credential may authorize a PQ hot credential using the existing committee hot-key authorization certificate. No new certificate is required.

**Constitutional Committee cold credentials.** A member whose cold credential is a key hash is moved to a PQ credential by an Update Committee governance action, with the same term limit. A member whose cold credential is a script rotates the keys the script checks, through the script's own upgrade rules or a datum it reads, or is moved to a new script by an Update Committee action. A native script can name PQ key hashes directly (see Native scripts below). #1371 (section 2.5.2) notes that most sitting members already use Plutus script credentials.

**SPO governance voting credentials.** SPO governance votes move from the pool's cold key to a hot credential. [CIP-0175][CIP-0175] defines the mechanism: a certificate signed by the pool's cold credential authorizes a hot credential for the pool in ledger state, and an SPO vote states whether it is cast under the cold credential or under that hot credential. This CIP depends on CIP-0175 and adds one requirement: a hot credential may be a key or script of any algorithm accepted for the pool hot role.

**SPO cold credentials.** CIP-0175 also specifies how a pool rotates its cold credential while keeping its pool ID: by pool re-registration with an optional new cold credential, or by a pool update certificate that carries only the fields being changed. The pool ID remains the stable identifier for delegation and rewards, and the current cold credential signs pool certificates. It takes effect for operational certificates under the consensus-layer CIP, which checks them against the current cold credential (#1371, section 2.1).

**Calidus keys.** The Calidus key of [CIP-0151][CIP-0151] is an Ed25519 key registered in transaction metadata, which ledger rules do not read. It remains an off-chain identity for a pool, as CIP-0175 describes. Calidus keys should also be ensured as post-quantum, which requires a revision of CIP-0151 that lets a Calidus key be a PQ credential. A pool may use the same PQ key as its Calidus key and its hot credential.

**Native scripts and required signers.** A PQ key hash is a 28-byte key hash, so the existing native-script signature constructor and the existing required-signers field accept it. A requirement for the key hash `h` is met by a PQ witness whose PQ key hash is `h` and whose algorithm is accepted for the role the script or signer serves. No new native-script constructor and no new voter kinds are needed: a DRep or committee credential that is a PQ key hash uses the existing voter kinds. A script provides post-quantum protection only if every path through it requires PQ signatures (#1371, section 2.6.1).

```cddl
; DRep update certificate gains an optional authorized key.
update_drep_cert = (18, drep_credential, anchor / null, ? authorized_key : credential)
```

### PQ payment and stake credentials

PQ payment and stake credentials become available at the PQ Readiness hard fork, at the same time as PQ governance credentials. Using them is optional. A holder migrates by spending legacy outputs to a tagged address, and by registering and delegating a PQ stake credential, which wallets should present as one action. There is no authorization that lets an existing payment or stake key hash be signed for by a PQ key.

**Addresses.** The PQ Readiness hard fork adds tagged addresses, following CIP-0019. A tagged address has the same parts as the CIP-0019 address it extends, under a new header type, and each key-hash part is preceded by its two-byte algorithm identifier. Script-hash parts carry no tag. The header value and byte layout must be agreed with the CIP-0019 maintainers. This draft proposes a single new header type followed by a tagged encoding of each part, so that the number of header values does not grow with the number of credential combinations. The key hashes themselves are unchanged in size and form, so the credential a tagged address contains is the same credential used in certificates, native scripts and required signers.

**Spending under tagged and legacy addresses.** A key-hash part of a tagged address is satisfied only by a witness whose algorithm equals the part's tag and whose key hash matches. A key-hash part of a legacy address is satisfied only by an Ed25519 witness. A tag that does not match the key therefore makes the output unspendable, which harms only whoever created it, and the ledger and anyone reading the chain can rely on tags to tell which scheme protects each output.

**Why the tag matters.** Tags let later rules act on value by scheme: the retirement CIP can identify legacy outputs, stop payments to legacy addresses and treat value that did not move, and, if a quantum-resistant algorithm is found to be weak, governance can find the value it protects. Readiness tooling can count value under quantum-resistant keys before it moves.

**Witnesses.** The PQ Readiness hard fork adds a PQ witness entry to the transaction witness set. Ed25519 witnesses stay in entry 0.

```cddl
pq_witness = [alg_id, vkey : bytes, signature : bytes]

transaction_witness_set = {
    ? 0 : nonempty_set<vkeywitness>,
    ; ... existing entries 1-8 unchanged ...
    ? 9 : nonempty_set<pq_witness>
}
```

**Key derivation.** Wallets must derive PQ keys deterministically from the wallet seed under a new purpose value in the CIP-1852 hierarchy, with algorithm-specific derivation defined by the algorithm CIP.

**Collateral.** Outputs at tagged addresses whose payment part is a PQ key hash must be accepted as both collateral inputs and collateral return addresses.

**Fees.** Witness bytes count toward transaction size and fees in the usual way. Any change to `maxTxSize`, `maxBlockBodySize` or `maxBlockHeaderSize` follows from benchmarks under the design envelope.

### PQ Enabled

PQ Enabled is reached for a governance role when a parameter update sets the status of Ed25519 to retired for that role. It is ratified like any other security-group parameter update. From the epoch in which it is enacted, the following rules apply to that role.

**Witnesses.** A witness under Ed25519 no longer satisfies a requirement for the role. A vote, certificate or proposal that needs such a witness is invalid, except for the rotations below.

**Rotation after retirement.** A credential whose algorithm is retired for its role may still authorize a rotation of the same identity to an authorized key of an accepted algorithm, together with a witness under the new key. This is the only action it may authorize. It keeps a DRep or pool that was late paused rather than removed. The retirement CIP closes it by setting a deadline.

**DReps.** A DRep whose signing credential is under an algorithm retired for the DRep role is treated as inactive under the CIP-1694 rules. At each stake snapshot the stake delegated to it is left out of the DRep voting stake, which has the same effect as an abstention on every governance action, until the first snapshot after it rotates. Its delegations are kept.

**Pools.** If the pool hot role is retired for a pool's hot credential, or the pool has no hot credential and the pool cold role is retired for its cold credential, its stake is excluded from the SPO voting stake, both from the stake counted in favor and from the total, until it rotates. If the pool cold role is retired for its cold credential, the pool is also left out of every stake distribution built from a snapshot, including the leader schedule, until the first snapshot after it rotates its cold credential. Its registration and delegations are kept.

**Constitutional Committee.** A member whose hot or cold credential is under an algorithm retired for that role has no vote that counts, as if it had no hot credential, until it rotates.

**Readiness before retirement.** A retirement that leaves the committee without a quorum, or most DRep stake inactive, would leave governance unable to act. Governance should therefore retire a role only when the evidence on chain shows that participants have moved: every sitting committee member holding accepted hot and cold credentials, and DReps holding a large majority of active voting stake (this draft suggests 0.8 as a starting point) with accepted keys. Whether the ledger should enforce such conditions is posed in the Open Questions.

**Status of other roles.** Ed25519 stays active for the payment and stake roles. Legacy outputs remain spendable, legacy reward accounts withdrawable, and legacy stake credentials delegate and earn rewards.

### Protocol parameters

| Parameter | Type | Initial value | Changeable by |
|---|---|---|---|
| `acceptedAlgorithms` | map | Ed25519 active for every role, plus the algorithms of the algorithm CIP, active for every role | Security-group parameter update (statuses, within the limits under Changing a status); hard fork (new algorithms) |

`maxTxSize`, `maxBlockBodySize` and `maxBlockHeaderSize` are existing parameters, to be revised from benchmarks. The block-production scheme parameter is specified by the consensus-layer CIP.

### Versioning

Changes to `acceptedAlgorithms` within its limits are made by CIP-1694 parameter-update actions and do not require a new CIP. Adding an algorithm requires a companion CIP and a hard fork but no change to this CIP. Any change to the stages, the authorized-key rule, the rules under PQ Enabled or the roles whose Ed25519 status this CIP lets governance change requires a CIP that supersedes this one. The retirement CIP may change the Ed25519 status for the payment and stake roles without superseding this one.

## Rationale: How does this CIP achieve its goals?

### How this CIP addresses CPS-0027

CPS-0027 asks which post-quantum signature schemes Cardano should adopt and whether to adopt more than one. This CIP answers the second question and defers the first. It requires at least two active quantum-resistant algorithms from different hardness families, because a break in one family should not leave the chain without a target. It leaves the choice of algorithms to the algorithm CIP, because that choice needs cryptographic review that is different in kind from review of a ledger mechanism. #1371 (section 1.3) compares the candidates.

The design envelope is set from the two standardized schemes CPS-0027 names, ML-DSA (FIPS 204) and SLH-DSA (FIPS 205). Falcon, if finalized as FIPS 206, and SQIsign, if standardized, both fit within it. The requirements a target must meet mirror the CPS-0027 criteria: published security review, a reference implementation suitable for `cardano-base`, key and signature size, and adoption elsewhere.

The PQ verification code that the ledger needs for witnesses is the same code CPS-0027 asks to expose as Plutus builtins. The two efforts should share one implementation and one identifier registry.

### Why the target algorithms are named elsewhere

The algorithm choice and the migration mechanism have different reviewers, different evidence, and different rates of change. Fixing a scheme here would tie a long-lived mechanism to a decision the community may need to revisit, and would repeat the scope problem that ended the earlier attempt in issue #413 and PR #441. The identifier interface keeps this CIP complete without that coupling: an implementor knows how a target is identified, hashed, verified, accepted and retired, and the design envelope bounds the sizes.

The separation has one limit. Governance can activate only algorithms whose verification code a hard fork has already added. The algorithms of the algorithm CIP must therefore be implemented before the PQ Readiness hard fork.

### Why enforcement is a parameter, not a hard fork

Nobody can say whether a key-recovery attack on Ed25519 will arrive next year or in ten years. Until it does, post-quantum signatures cost capacity and fees and protect nothing that is under attack, so there is no reason to force them early. When it does arrive, governance needs to act within weeks, not wait for a hard fork to be scheduled, built and deployed.

Hard forks are also sequential. Tying enforcement to a protocol-version bump would entangle it with every unrelated feature in the same release, and force a choice between delaying both or shipping both. A security-group parameter avoids that: the hard fork ships the code and the parameter turns it on, role by role, when the evidence calls for it. The same parameter later retires a quantum-resistant algorithm that turns out to be weak, once a hard fork has added its replacement. #1371 proposes the same pattern for KES (section 2.2.5).

### Why governance credentials move first

Forging one holder's key yields that holder's funds. Forging enough Constitutional Committee, DRep and SPO keys yields control of ratification: the ability to pass a hard fork, block the response to a cryptographic break, or withdraw from the Treasury. The authorization channel must therefore be secured before anything it authorizes.

Governance credentials belong to a small, identifiable, and largely professional population that can be asked to rotate keys, and governance votes are infrequent, so witness size matters less than for payments (#1371, section 2.5.3). This makes the most conservative schemes, such as hash-based SLH-DSA, practical for them.

Unmigrated DReps are treated as inactive and unmigrated pools are left out of the tally, so that absent stake does not act as a vote against every later action. They are paused rather than removed, so a DRep or pool that moves late resumes where it left off and its delegators keep their delegation.

The SPO voting credential follows the cold/hot split the Constitutional Committee already uses, and it uses the hot credential certificate of CIP-0175. This CIP does not define a pool certificate of its own, and it does not tie the vote to the Calidus key of CIP-0151. CIP-0175 already specifies the certificate as ledger state, with rules for overwriting and invalidating votes, and it explains why a key registered in metadata cannot authorize a ledger vote. It lets SPO votes become quantum-resistant without waiting for consensus-layer work.

### Why existing identities move through existing certificates

An earlier draft of this CIP introduced a single PQ authorization certificate that attached a PQ key to any Ed25519 key hash. That rule kept every identifier, but it added an entry to ledger state for every key hash that used it, required a deposit, needed a one-way rule and per-role deadlines to be safe, and made the first hard fork larger than it needs to be.

The identities that matter most for governance already have certificates that can carry a new key: the DRep update certificate, the committee hot-key certificate and Update Committee action, and the pool certificates of CIP-0175. Using them keeps DRep IDs, committee seats and pool IDs, and their delegations, with no new certificate type. #1371 (sections 2.1.4 and 2.5.1) reaches the same goal with binding certificates; the existing certificates do the same job here.

Allowing an authorized key to be replaced by one of any accepted algorithm, rather than making the move one-way, keeps the mechanism useful after the first migration. A holder can choose a scheme for its cost and security, and move again if that scheme is later retired.

### Why payment keys need no authorization

A payment key controls only its owner's value, and a holder can protect it with an ordinary transaction to a tagged address. An authorization rule for every payment key hash would add ledger state for every key a wallet has ever used, for a protection the holder can get by moving.

Dropping it has a cost, which this CIP states plainly. Value cannot be protected in place: an exchange deposit address, a key hash written into a native script, a datum or a Plutus required-signer check, all keep depending on the Ed25519 key until their owners move to new credentials or new scripts. Holders and applications in that position need to migrate actively, and the retirement CIP must give them notice before Ed25519 is retired for payments.

### Why stake migration is left to the retirement CIP

Delegated stake is the source of power on Cardano, and an adversary who can forge stake keys can redirect it without stealing anything. A stake cutover, which removes legacy stake credentials from the stake distribution, closes that route. It needs a deadline, a notice period and a rule for what happens to stake that misses it, and it changes pool rankings and saturation at one boundary.

Those decisions belong with the other forced and permanent rules in the retirement CIP. This CIP makes PQ stake credentials available from the PQ Readiness hard fork, so holders and pools can move voluntarily, and gives the retirement CIP the per-role status it needs to enforce the move. The dependency also runs the other way: a forged payment key can move the funds and change their stake association whatever the stake credential is (#1371, section 2.4), so stake protection is only complete once payments are protected too.

### Why addresses carry the scheme

#1371 (section 2.4.1) considers two formats. Putting an explicit scheme identifier in the address shows the scheme before authorization but changes the address format. Keeping the address unchanged and revealing the scheme only in the witness avoids that, but then the ledger cannot tell from an address which scheme protects it.

This CIP takes from both. The credential stays a 28-byte key hash, so nothing that handles credentials changes: certificates, native scripts, required signers, Plutus signatories and governance voters all accept PQ key hashes as they are. The address carries the scheme as a tag, so later rules can act on value by scheme, readiness can be measured before value moves, and the retirement CIP can stop payments to legacy addresses. The ledger checks the tag against the witness at spend time, so a tag cannot misrepresent the scheme without locking its own output. The cost is a new address type, which wallets, exchanges and explorers must parse.

### Why hybrids are accepted

A hybrid credential is a valid migration target. It lets cautious holders and institutions move without relying on a single new algorithm, and it stays secure while either of its components is. Giving each hybrid its own identifier keeps the ledger rules uniform: a hybrid is accepted, deprecated or retired like any other algorithm, and its verification is a single function in the cryptographic library. A hybrid is retired only if its quantum-resistant component is broken. Hybrids cost two signatures in every witness, so holders who want smaller witnesses can move to a quantum-resistant algorithm alone.

### Why each step is triggered by governance

No step in this procedure occurs on a date written into this CIP. The PQ Readiness hard fork and each retirement are governance actions. If the threat develops faster, governance can act at once. If adoption lags, governance can wait. This CIP sets no minimum notice periods: they would only bind governance at the moment it most needs to move. Notice periods for rules that take something away from holders, such as deadlines, belong in the retirement CIP.

### What this CIP does not fix

The ledger accepts a rotation signed by an identity's current credential. It cannot tell whether that signature was made by the owner or by someone who forged the key. Because this CIP sets no registration deadline, and lets a retired credential authorize its own rotation, an adversary who can forge a DRep's or pool's legacy key can rotate it to a key of their own, before or after Ed25519 is retired for the role, as long as they do so before the owner.

For a governance credential the loss is wide: the adversary would hold that DRep's identifier, voting record and delegations, or that pool's governance vote. This CIP relies on the following, and none of them is a ledger rule that tells a rightful rotation from a forged one:

- Governance participants are expected to move while Ed25519 is still believed secure, and readiness should be checked before any role is retired.
- Rotations are public. A DRep, pool operator or committee member who sees a rotation they did not make can say so, and delegators can move their stake.
- The retirement CIP adds a deadline after which a legacy credential can no longer rotate, and a recovery route for owners who hold the wallet seed (#1371, section 2.7).
- Checkpoints of chain history should anchor the rotations made while classical signatures were trusted, so that a later forged history cannot replace them (#1371, section 2.8).

Whether governance needs stricter protection than this is posed in the Open Questions.

### Alternatives considered

- **A PQ authorization certificate for every key hash.** The earlier draft of this CIP. Replaced by existing certificates for governance identities and by moving value for payment and stake keys, for the reasons under Why existing identities move through existing certificates.
- **Enforcement by hard fork.** Rejected because hard forks are sequential and slow to schedule, and enforcement may be needed quickly or not at all.
- **Registration deadlines and a stake cutover in this CIP.** Moved to the retirement CIP, so that this CIP can ship first and the forced rules can be decided with their notice periods and recovery mechanism.
- **Scheme only in the witness**, as in #1371's second option. Rejected on its own because later rules could not tell from an address which scheme protects it.
- **A new credential constructor carrying the algorithm.** Rejected because every structure that holds a credential would change: certificates, native scripts, voters and the Plutus script context.
- **A one-way rule on authorized keys.** Rejected because retirement by governance gives the same protection and leaves holders free to move again.
- **Script-based post-quantum wallets only**, as described in CPS-0027. Complementary but insufficient on its own, as it protects holders who act but does not cover pool votes, pool certificates or the credentials of holders who do not.

### Backward compatibility

PQ Readiness is additive. Existing credentials, addresses, witnesses, and certificates remain valid, and existing tooling continues to work for legacy credentials. Tagged addresses are a new address type that wallets, exchanges and explorers must learn to parse before their users can receive at them. A rotation to an authorized key changes no identifier. A retirement under PQ Enabled changes the meaning of governance witnesses for the role retired, which affects DReps, pools and committee members that have not moved. No stage of this CIP prevents a legacy key from spending, withdrawing or delegating.

### Open Questions

The design decisions in this CIP are made in the Specification. The questions below need answers from reviewers and the teams named before the Specification is final.

1. **Readiness conditions.** Should the ledger refuse to enact a retirement for a governance role unless readiness conditions hold, such as every sitting committee member holding accepted credentials and DReps holding a set share of active voting stake (0.8 is suggested)? A ledger condition protects against a retirement that leaves governance unable to act, at the price of letting a minority delay it.
2. **Pending votes and thresholds at retirement.** When Ed25519 is retired for a governance role, do votes cast earlier under it on actions still pending keep counting? And how should paused participants count toward thresholds, so that excluding their stake does not concentrate authority among those who moved (#1371, section 2.5.3)? This draft proposes that votes recorded before the retirement keep counting and that paused DReps are treated as inactive.
3. **All governance roles at once, or role by role.** The parameter allows either. Should the committee, DReps and pools be retired together, so that no body votes under weaker keys than the others?
4. **Stricter protection for governance.** Rotations cannot tell a rightful owner from an adversary who has already forged the key (see What this CIP does not fix). Candidates are a waiting period before a rotation of a governance credential takes effect, during which delegators are notified, or a second factor that a forger cannot reproduce, such as committee approval for its own members. Each makes rotation slower or more demanding.
5. **CIP-0175.** CIP-0175's author has agreed to carry the pool hot credential, cold-credential rotation keeping the pool ID, and a pool update certificate with optional fields. The ledger team should confirm that it can ship in or before the PQ Readiness hard fork and how its rule that a cold vote overrides a hot vote applies after the pool roles are retired.
6. **Address encoding.** The header value and byte layout for tagged addresses need agreement with the CIP-0019 maintainers, and the Plutus script context needs a representation of the tag.
7. **Outputs locked by scripts.** A Plutus script cannot be classified by signature algorithm. Classical-signature checks inside Plutus scripts are not addressed by this CIP, and script authors must migrate their contracts using post-quantum Plutus builtins (#1371, section 2.6.2). Native minting policies under legacy keys need a separate mechanism if their policy IDs are to be kept (#1371, section 2.6.1).
8. **Interim governance protection.** Constitutional Committee and DRep credentials can already be Plutus script hashes, and hash-based signatures can be verified with Plutus's existing builtins within one transaction's budget (#1371, section 2.6.2; measurements posted to this CIP's discussion). Governance bodies could adopt such credentials before the PQ Readiness hard fork.

## Path to Active

### Acceptance Criteria

- [ ] The algorithm CIP, specifying at least two quantum-resistant algorithms from different hardness families, is merged with status Proposed.
- [ ] CIP-0175 allows a hot credential of any accepted algorithm and cold-credential rotation keeping the pool ID, and is implemented in or before the PQ Readiness hard fork.
- [ ] The PQ Readiness hard fork is ratified and enacted on mainnet.

This CIP will become Active when the PQ Readiness hard fork is enacted on mainnet. PQ Enabled is a governance decision under the parameter this CIP defines, and may never be needed. Wallet and exchange support for PQ credentials is not a precondition: the hard fork needs their support for the new era, and PQ features can follow it.

### Implementation Plan

This proposal requires one hard fork, the PQ Readiness hard fork, which carries every rule in this CIP. PQ Enabled is reached by parameter updates. CIP-0175 also needs a hard fork, which may be the PQ Readiness hard fork. Quantum-resistant block production is specified by the consensus-layer CIP, on its own schedule.

- [ ] Enlist core developers of the ledger for the ledger rules, certificates and parameter changes.
- [ ] Enlist each active node implementation team, so that algorithm identifiers and acceptance rules behave identically in every node.
- [ ] Coordinate with the authors of the child CIP #1371 and the consensus and research teams working on quantum-resistant operational certificates, KES and VRF, so that the two efforts proceed in parallel and share one algorithm registry.
- [ ] Coordinate with the author of the child CIP CIP-0175 on hot credentials and cold-credential rotation, and with the authors of CIP-0151 on post-quantum Calidus keys.
- [ ] Coordinate with the CIP-0019 maintainers on the tagged address format.
- [ ] Coordinate with Intersect committees on governance-credential tooling and readiness reporting before any retirement.
- [ ] Coordinate with the authors of CPS-0027 and of any Plutus builtin CIP, so that ledger witnesses and Plutus builtins share one implementation and one identifier registry.
- [ ] Enlist wallet vendors for key derivation, tagged addresses, migration tooling, and hybrid support.
- [ ] Run a public campaign with wallet vendors, exchanges, stake pool operators, Intersect and community groups, so that every DRep, pool operator and committee member moves to an accepted key before governance retires Ed25519 for their role, and every holder knows how to protect their value voluntarily.
- [ ] Coordinate off-chain release signing for node software, so that releases are not distributed under classical-only signatures.

## References

- [CIP-0001: CIP Process][CIP-0001]
- [CPS-0027: Approaches to post-quantum signatures][CPS-0027]
- [CIP-0019: Cardano Addresses][CIP-0019]
- [CIP-1852: HD Wallets for Cardano][CIP-1852]
- [CIP-1694: A First Step Towards On-Chain Decentralized Governance][CIP-1694]
- [CIP-0151: On-Chain Registration - Stake Pools][CIP-0151]
- Wiley, R. [CIP-0175: Stake Pool Hot Credentials][CIP-0175]. Cardano Improvement Proposal, 2026.
- Kaidalov, D., Liu, J., Diaz Vico, J., Badertscher, C., and Toledo, R. [Post-quantum migration: technical foundations and transition mechanisms][CIP-PR-1371]. Draft CIP, 2026.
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
[CIP-PR-1371]: https://github.com/cardano-foundation/CIPs/pull/1371
[issue-413]: https://github.com/cardano-foundation/CIPs/issues/413
[pr-441]: https://github.com/cardano-foundation/CIPs/pull/441
[FIPS-204]: https://csrc.nist.gov/pubs/fips/204/final
[FIPS-205]: https://csrc.nist.gov/pubs/fips/205/final
[NIST-IR-8547]: https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8547.ipd.pdf
[us-joint-statement]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/
[cloudflare-2027]: https://blog.cloudflare.com/project-quantum-leap/
[praos]: https://eprint.iacr.org/2017/573
[BIP-361]: https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki
