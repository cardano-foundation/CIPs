---
CIP: "?"
Title: Post-Quantum Credential Migration
Category: Ledger
Status: Proposed
Authors:
    - Adam P. Rusch <adam@rusch.me>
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

Every key-based signature that controls value or governance on Cardano today relies on Ed25519, which would be broken by a sufficiently capable quantum computer or a classical cryptanalytic advance against the discrete logarithm problem. This CIP specifies how Cardano introduces quantum-resistant credentials, and how governance makes them mandatory for the credentials that govern the chain.

The algorithms must be named in a companion CIP and should be activated or retired by CIP-1694 governance. The procedure has two stages, each started by a governance action:

1. At **PQ Readiness**, a hard fork makes quantum-resistant credentials, witnesses and addresses available to everyone, and lets DReps, Constitutional Committee members and stake pools move to credentials of any accepted algorithm. A DRep or pool that moves receives a new identifier, and the ledger moves its delegations to it. Using them is voluntary.
2. At **PQ Enabled**, governance retires Ed25519 for governance roles by ordinary protocol-parameter updates, without a further hard fork. A DRep, pool or committee member that has not moved by then becomes inactive, its retired key can sign nothing, and every governance action still pending is removed and must be submitted again.

Migration of payment and stake credentials is voluntary under this CIP. Forced migration of payment and stake credentials, blocking legacy addresses from receiving funds, and the recovery of value left under legacy keys are the subject of a separate proposal, [Legacy Signature Retirement][CIP-PR-1347].

Two companion CIPs carry details this CIP depends on. [Post-quantum migration: technical foundations and transition mechanisms][CIP-PR-1371] (hereafter #1371) sets out measured capacity costs, candidate constructions for operational certificates, KES and VRF, and checkpoints of chain history. [CIP-0175][CIP-0175] carries pool changes: the hot credential for SPO votes and rotation of a pool's cold credential. This CIP specifies the ledger credential rules and refers to them for the rest. It does not choose the post-quantum algorithms, does not specify quantum-resistant block production, and does not itself authorize any hard fork.

## Motivation: Why is this CIP necessary?

### What has to be secured first

Ed25519 keys are used throughout Cardano: in payment and stake credentials, in DRep and Constitutional Committee credentials, in the pool cold keys that sign certificates, operational certificates and SPO votes, in the KES keys that sign blocks, and in the native scripts, Plutus contracts and related protocols that verify signatures. For the order of migration, three functions of these keys matter most: authorizing governance actions, directing the stake that decides who produces blocks and how much each vote weighs, and controlling the value that holders keep.

Forging one holder's payment key yields that holder's funds. Forging governance keys yields control of ratification. Forging stake keys yields control of delegation, which is where DReps and stake pools get their power. #1371 sets out these dependencies in full.

This CIP secures the authorization channel first. It makes quantum-resistant credentials available for every role at once, and gives governance a parameter with which to require them for governance roles as soon as it judges the threat warrants it. Requiring them for stake and payment credentials needs deadlines, a recovery mechanism and a decision about value that does not move, and those are left to the retirement CIP so that this one can be implemented and deployed first.

A holder who never migrates a payment key keeps full use of it under this CIP. Whether and when the legacy signature scheme is switched off for payments and staking is a separate decision, set out in the [Legacy Signature Retirement][CIP-PR-1347] proposal (the retirement CIP). This CIP can be accepted, implemented and completed without it.

### Companion CIPs

This CIP proposes the post-quantum credential work for governance, payments and staking, and refers to two companion CIPs for detail it does not repeat:

- **[#1371][CIP-PR-1371], technical foundations.** It assesses candidate primitives, measures the effect of larger keys and signatures on transaction capacity, storage and block diffusion, and proposes migration paths for pool identities and operational certificates, KES, slot leader election, payment, stake and governance credentials, scripts, recovery and historical checkpoints. This CIP adopts its direction for governance credentials and its credential format, with the addition that addresses carry the scheme, and cites it for the technical detail throughout.
- **[CIP-0175][CIP-0175], stake pool hot credentials.** By Ryan Wiley. A pool's cold credential authorizes a hot credential for governance votes by a ledger certificate. An open revision ([PR #1373][CIP-PR-1373]) lets the hot credential be of any accepted algorithm and adds rotation of the pool's cold credential. This CIP depends on it for SPO votes and pool cold credentials and defines no pool certificate of its own. The revision currently keeps the pool ID when the cold credential changes, and would need to follow the rule set here, under which the pool receives a new one.

### Prior work

**BIP-361.** This proposal was inspired by [BIP-361][BIP-361], "Post Quantum Migration and Legacy Signature Sunset", by Jameson Lopp, Christian Papathanasiou, Ian Smith, Joe Ross, Steve Vaile and Pierre-Luc Dallaire-Demers. BIP-361 argues that a migration of this kind needs a pre-announced, protocol-enforced deadline in order to finish, that vulnerable addresses should first stop receiving funds and only later lose anything else, and that value which did not move needs a rescue protocol. All three elements are taken up in the retirement CIP. This CIP provides what they build on: credentials to migrate to, addresses that show which scheme protects them, and a governance parameter that can retire a scheme role by role.

**Community discussion.** On 2 December 2026 Charles Hoskinson presented his thinking on cryptographic agility for Cardano in a public livestream ([Hoskinson, 2026][hoskinson-nsa]). Several elements of this CIP are in agreement with the priorities he proposed: an upgrade mechanism for signature algorithms as the first priority, hybrid signatures that pair Ed25519 with a post-quantum scheme, the use of more than one hardness family, and voluntary migration.

### Scope

This CIP covers the credentials that sign governance votes and the credentials that hold value: Constitutional Committee, DRep and stake pool voting credentials, pool cold credentials in their ledger role, and payment and stake credentials. It makes quantum-resistant credentials available for all of them. It makes them mandatory only for governance roles, and only when governance chooses.

It does not make Cardano quantum-resistant on its own, for three reasons.

**Block production.** Block production relies on KES keys, VRF keys and operational certificates, and replacing them is consensus-layer work. #1371 proposes the constructions: operational certificates that carry the cold key and signature only when introduced, a KES scheme identifier with classical KES kept until a governance parameter makes PQ KES mandatory, and a VRF whose post-quantum construction is still a research dependency. A consensus-layer CIP will specify them. This CIP follows the same pattern, in which a hard fork adds a scheme and a parameter enforces it, and depends on the consensus-layer changes in one place only: a pool cannot move its cold key to a quantum-resistant algorithm, and Ed25519 should not be retired for that role, until the consensus layer accepts such keys. Everything else can proceed without waiting.

**Retirement of Ed25519 for payments and staking.** This CIP carries no rule that switches off Ed25519 or Ed448 for payment or stake credentials, no registration deadlines, and no rule that stops legacy addresses from receiving funds. If Ed25519 were broken before the retirement CIP is adopted, governance would be protected, and value and delegation under legacy keys would not be. The retirement CIP uses the per-role statuses defined here, so its rules can follow without a change to this CIP.

**Scripts and related protocols.** Plutus scripts that verify classical signatures themselves, native minting policies under legacy keys, and protocols such as Hydra, Mithril, Peras and Leios have their own migration needs (#1371). This CIP makes PQ key hashes usable in native scripts and as required signers, and leaves the rest to their own proposals.

### Relationship to CPS-0027

[CPS-0027][CPS-0027] establishes that Cardano script developers have no practical way to verify post-quantum signatures and asks which schemes should become Plutus builtins. It describes itself as one part of a larger effort to make Cardano ready for post-quantum security. This CIP addresses the ledger side of that effort. It depends on the same choice of schemes that CPS-0027 calls for, and it answers the questions CPS-0027 poses for solutions in the Rationale.

CPS-0027 also identifies a second use case: smart-contract wallets that would let holders protect themselves without ledger changes. #1371 shows that hash-based signatures can already be verified within one transaction's execution budget. That approach helps holders who act, but it does nothing for pool votes or pool certificates, which cannot be scripts.

### The exposure surface on Cardano

Payment credentials on Cardano are Blake2b-224 hashes of verification keys, so an output's key is not on chain until the output is spent. The protection is partial, and it does not extend to the most important keys:

- Every spend publishes the verification key in the witness set. Any address that has spent once and still holds value has an exposed key.
- Stake keys are exposed by every transaction they sign: delegation certificates, reward withdrawals, and transactions that name them as a required signer, whether or not the ada is delegated now. Registration alone does not always expose the key, because the original stake registration certificate needs no signature and shows only the key hash. A majority of ada is delegated, and delegating needs the stake key's signature, so most stake keys in use are already on chain.
- Governance credentials are exposed every time they vote. DRep credentials, Constitutional Committee hot and cold credentials, and the stake pool cold keys that sign SPO votes are Ed25519 key hashes, or scripts built from them. An adversary who can forge enough of these keys can ratify or block any governance action, including the hard fork that would deploy a fix.
- Stake pool operators hold a cold key (pool identity, operational certificates, governance votes), a KES key (a key-evolving scheme built by the sum composition of Malkin, Micciancio and Miner over Ed25519) and a VRF key (ECVRF over Curve25519), in the roles that [Ouroboros Praos][praos] assigns to them. Forging the cold key lets an adversary issue an operational certificate for a KES key of its own and produce blocks as the pool.

#1371 gives the exposure and replacement direction for each component.

### Timing

[NIST IR 8547][NIST-IR-8547] proposes disallowing quantum-vulnerable digital signature algorithms, including EdDSA, after 2035 for United States federal systems, with lower-strength parameter sets deprecated after 2030. Cardano is not bound by that schedule, but it is a public reference point that procurement, custody and regulatory counterparts will apply.

Those dates assume a threat that arrives with quantum hardware. In December 2026 the Office of the National Cyber Director, the National Security Agency and the Cybersecurity and Infrastructure Security Agency stated jointly that frontier artificial intelligence models have solved previously unsolved problems in mathematics, and that the companies developing them "have disclosed discoveries that impact the security of some cryptography currently in use" ([joint statement][us-joint-statement]). The agencies assessed that these advances pose no immediate and widespread threat to that cryptography, and called for digital infrastructure to be upgraded expeditiously. One day later Cloudflare moved its target for completing its own migration to post-quantum cryptography, including authentication, from 2029 to 2027, citing AI-accelerated research and the joint statement ([Cloudflare][cloudflare-2027]). The NSA statement does not identify the cryptography affected, and this CIP does not assume that it includes Ed25519, but it does reinforce the need for prompt action. #1371 concludes that Cardano should prepare for post-quantum cryptography to be needed as early as 2027.

The relevant event is any method of recovering a private key from a public key, whether it is run on quantum hardware or comes from new classical mathematics. We cannot bound the date of this event with confidence. It may be next year or in ten years, and until it arrives larger post-quantum signatures cost capacity and fees for no benefit (#1371). This CIP therefore separates readiness from enforcement. The hard fork makes everything ready, and enforcement is a parameter that governance can set quickly if an attack looks viable, or never.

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
- **Retirement CIP.** The [Legacy Signature Retirement][CIP-PR-1347] proposal. This CIP does not depend on it.
- **PQ key hash.** A key hash computed under the rule in Credential hashing below, for an algorithm other than Ed25519. The hash of an Ed448 key is computed and used in the same way, although Ed448 is not quantum-resistant.
- **PQ credential.** A key-hash credential whose algorithm is quantum-resistant or a hybrid.
- **PQ witness.** An algorithm identifier, a verification key and a signature, carried in the transaction witness set.
- **Credential migration.** The replacement of the credential a DRep or pool is registered under with a new one, by a certificate that both credentials witness. The new credential gives the DRep or pool its new identifier.
- **Inactive registration.** The registration of a DRep, pool or committee member whose credential is under an algorithm retired for its role. Its credential can sign nothing, and it has no voting weight.
- **Legacy key.** A key of a classical algorithm, which is Ed25519 or Ed448.
- **Legacy address.** An address in a CIP-0019 format without algorithm tags. Every bootstrap (Byron) address is a legacy address.
- **Tagged address.** An address in the format defined under Addresses below, which carries the algorithm identifier of each key-hash part.
- **PQ Readiness.** The stage that begins with the PQ Readiness hard fork.
- **PQ Enabled.** The state of a role once governance has retired Ed25519, and Ed448 with it, for that role.

### Algorithm identifiers and the accepted-algorithm set

This CIP names no specific target algorithm. It does, however, define the interface that every target must fit, the rule that the ledger uses to accept a target, and the procedure for retiring one, role by role.

**Identifiers.** Each signature algorithm the ledger can verify has a two-byte identifier. Ed25519 is assigned identifier 0 and Ed448 identifier 1. Identifiers for quantum-resistant algorithms are assigned by the algorithm CIP, which must define for each one its encoding, verification-key and signature sizes, verification procedure, and deterministic derivation from a wallet seed.

**Hybrids.** A hybrid that pairs a classical algorithm with a quantum-resistant one is a single algorithm with its own identifier, assigned by the algorithm CIP. Its verification key and signature are the encodings the algorithm CIP defines, and a hybrid signature is valid only if both components verify, so it stays secure while either component does. #1371 gives the construction.

**Credential hashing.** Ed25519 key hashes are unchanged: Blake2b-224 of the verification key. A PQ key hash is Blake2b-224 over a fixed domain-separation tag, the two-byte algorithm identifier and the bytes of the verification key. The domain-separation tag is a constant byte string, the same for every algorithm, placed in front of the other inputs. It separates PQ key hashes from Ed25519 ones, so that no input hashed for a PQ key is also a valid input for an Ed25519 key. Its value is still to be set (see Open Questions). Binding the identifier into the hash prevents the same key from being presented under two algorithms. A PQ key hash is 28 bytes, like a legacy one, so it can stand wherever a key hash stands today (#1371). Ed448 key hashes are computed under the same rule.

**Ed448.** The PQ Readiness hard fork also adds Ed448 ([RFC 8032][RFC-8032]) to the accepted-algorithm set, as a further option wherever a credential can be an Ed25519 key today. Its class is classical, because a quantum computer that breaks Ed25519 would break it too, and it does not count toward the two quantum-resistant algorithms the hard fork must implement. The following rules apply to it:

- it is active for every role;
- a parameter update that retires Ed25519 for a role must also retire Ed448 for that role, so that no classical key can act in a role after Ed25519 is retired for it;
- a pool must not move its cold key to Ed448 until the consensus layer accepts such keys, because block validation checks the signature on a pool's operational certificate with that key, and the block header fixes the sizes of both;
- it does not extend to KES and VRF keys, which are left to the consensus-layer CIP.

An Ed448 witness is carried in the same form as a PQ witness, and an Ed448 key hash in an address is tagged like a PQ key hash. The algorithm CIP must define how an Ed448 key is derived from a wallet seed, because the derivation Cardano wallets use today is specific to Ed25519. That derivation must include a hardened step, so that a recovery proof under the retirement CIP can exist for the key. Wallets should offer a quantum-resistant algorithm ahead of Ed448, because value moved to Ed448 has to be moved again.

**Accepted-algorithm set.** A new protocol parameter, `acceptedAlgorithms`, maps each implemented algorithm identifier to a class and to a status for each role. The class is classical, quantum-resistant or hybrid. It is fixed by the hard fork that adds the algorithm and cannot change. The status is active, deprecated or retired. A witness under an algorithm whose status is active or deprecated for a role satisfies a requirement for that role. A witness under an algorithm whose status is retired for a role does not.

**Deprecated algorithms.** Deprecation stops new use of an algorithm in a governance role while existing use continues. While an algorithm is deprecated for a role:

- a DRep must not register with a key of that algorithm;
- a DRep or pool must not migrate to a key of that algorithm, and a committee member must not authorize a hot key of that algorithm;
- a new committee cold credential of that algorithm must not be proposed (see Committee credential identifiers);
- a new pool must not register with a cold key of that algorithm;
- credentials already in use keep working, and may move to a key of an active algorithm.

Ed25519 should not be deprecated for the pool cold role until the consensus-layer changes allow a new pool to produce blocks with a quantum-resistant cold key, because no new pool could start before then. The rule does not reach algorithms checked inside a script. For the payment and stake roles, deprecation has no effect on ledger rules under this CIP.

**Changing a status.** A status is changed by a protocol-parameter-update governance action. `acceptedAlgorithms` belongs to the security group, so SPOs vote on changes to it. Under this CIP, the status of Ed25519 may be changed for the DRep, Constitutional Committee cold, Constitutional Committee hot, pool cold and pool hot roles. Its status for the payment and stake roles stays active, and only the retirement CIP may change it. The same limits apply to the status of Ed448. The status of any other algorithm may be changed for any role, so that a quantum-resistant algorithm found to be weak can be retired once a hard fork has added its replacement. Adding an algorithm the ledger does not yet implement requires a hard fork, because the ledger must contain the verification code. A parameter update must not leave a role with no active algorithm.

**Requirements for a target.** The PQ Readiness hard fork must implement at least two quantum-resistant algorithms that rest on different hardness assumptions, so that a break in one family does not leave the chain without a target. Governance should mark an algorithm active only if: it is published as a standard or has received equivalent public review; its verification-key and signature sizes fall within the design envelope below; and it has a deterministic derivation from a wallet seed.

**Design envelope.** Witnesses are algorithm-tagged byte strings with generous CDDL bounds; exact sizes live in the algorithm CIP and its implementation. `maxTxSize`, `maxBlockBodySize` and `maxBlockHeaderSize` remain protocol parameters, to be set from benchmarks. The envelope is stated per transaction rather than per witness, because that is where the limit bites: under the current 16,384-byte `maxTxSize`, two SLH-DSA-SHA2-128s signatures (7,856 bytes each) leave about 672 bytes for the rest of the transaction, and a 2-of-3 multisignature spend does not fit. For a non-hybrid witness the envelope covers a verification key of up to 2,592 bytes and a signature of up to 7,856 bytes, which includes ML-DSA-44, ML-DSA-65 and ML-DSA-87 from FIPS 204 and SLH-DSA-SHA2-128s from FIPS 205. #1371 measures the capacity cost: with today's block limits, ML-DSA-44 witnesses would leave about 19% of current transaction capacity and Falcon-512 about 36%.

```cddl
; Algorithm identifiers, assigned by the algorithm CIP. Hybrids have
; identifiers of their own.
alg_id    = uint .size 2        ; 0 = Ed25519, 1 = Ed448

; Credentials are unchanged. A PQ key hash is
;   Blake2b-224(pq_domain_tag || alg_id as 2 bytes || verification key)
credential = [0, addr_keyhash]   ; Ed25519, Ed448 or PQ key hash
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
| 1. PQ Readiness | The PQ Readiness hard fork activates (the accepted-algorithm set, PQ witnesses and tagged addresses, credential migration for DReps and pools, committee credential identifiers, at least two active quantum-resistant algorithms). | PQ and hybrid credentials accepted everywhere, alongside legacy ones. Ed25519 and Ed448 active for every role. DReps, committee members and pools may move to credentials of any accepted algorithm. |
| 2. PQ Enabled | A parameter update retires Ed25519, and Ed448 with it, for one or more governance roles. | Witnesses under Ed25519 and Ed448 no longer satisfy requirements for those roles. DReps, pools and committee members that have not moved become inactive. Pending governance actions are removed. |

PQ Enabled can be reached for all governance roles in one parameter update or role by role, and quickly or never. Which roles to retire together is left to governance. The committee can move with a few certificates or one governance action, while DReps and pools are likely to take longer. Each retirement removes every pending governance action, which is a reason to retire several roles together. This CIP sets no minimum notice period. The readiness evidence governance should look at before retiring a role is described under PQ Enabled.

**After PQ Enabled.** This CIP has no further stage. Legacy payment keys can spend, and legacy stake keys can delegate and withdraw, for as long as Ed25519 and Ed448 are not retired for those roles. The retirement CIP specifies what follows.

**Bootstrap.** The PQ Readiness hard fork is authorized under classical credentials, because no other credentials exist before it. A parameter update that retires Ed25519 for a role is ratified under the credentials active when it is voted on, so governance should move its own members to accepted keys and retire Ed25519 for governance roles while classical signatures are still believed secure.

**Block production.** The stages do not depend on the consensus-layer changes described under Scope, except for the pool cold role. A pool cold key signs pool certificates, which follow this procedure, and operational certificates, which are governed by the consensus-layer CIP (#1371). A pool uses one key for both, so it can move that key only once the consensus layer accepts the new algorithm.

### Governance and operator credentials

The PQ Readiness hard fork must introduce the following. It introduces PQ payment and stake credentials at the same time, as described in the next section.

**Credential migration.** A DRep or pool may replace the credential it is registered under with a key of any algorithm accepted for the role. A DRep may also move to a script; a pool's cold credential must be a key, because operational certificates need one. The certificate names the new credential and is witnessed by both the current credential and the new one, so the holder of each consents and the new one is shown to be usable. The DRep ID or pool ID is derived from the new credential, so it changes.

**Timing.** A migration takes effect at the end of the epoch after the one in which its certificate is accepted. A certificate accepted in epoch `n` is included in the snapshot the ledger takes at the start of epoch `n + 1` and processes during that epoch, and the change takes effect at the boundary that begins epoch `n + 2`. The certificate does not name an epoch. This gives at least one full epoch, about five days, of notice. Until then the old credential and identifier stay in use, and the pending migration is public ledger state. Wallets and explorers should show it, so that delegators who do not trust the change can move first.

**Changing a pending migration.** A DRep or pool has at most one pending migration. Until it takes effect, a certificate witnessed by the current credential may withdraw it, and a new migration certificate, witnessed by the current credential and the new one it names, may replace it. The timing of a replacement is counted from its own certificate.

**When a migration takes effect.** At the boundary that begins epoch `n + 2`, the ledger:

- replaces the old identifier with the new one in every delegation that points to it;
- carries the registration, its deposit, its metadata and, for a pool, its hot credential over to the new identifier;
- drops the votes cast under the old identifier on governance actions that are still open, which the DRep or pool may cast again under the new one;
- removes the old identifier, so that a later delegation to it is invalid.

The ledger links the old identifier to the new one only while the migration is pending. Delegators do not need to act. Explorers and wallets should record the link, so that users can follow a DRep or pool through the change.

**Stake snapshots.** Leader election and rewards use stake snapshots taken before the current epoch. Snapshots taken before a pool's migration name the old pool ID, and blocks made under them need an operational certificate from the old cold key. Snapshots taken afterwards name the new pool ID and need the new key. An operator must therefore keep the old cold key until the older snapshots are no longer in use.

**Reuse of an old identifier.** Once a migration has taken effect, the holder of the old key can register the old identifier again as a new DRep or pool, as with a retired pool today. It has none of the earlier delegations. This ends when the algorithm of the old key is deprecated or retired for the role, because the registration is then invalid. The ledger keeps no list of identifiers that have migrated, because the list would be permanent and could grow without limit.

**No return to a classical key.** A credential that is quantum-resistant or hybrid must not be replaced by a key of a classical algorithm. Within that limit a holder may move from one accepted algorithm to another.

**Limits of the rule against returning to a classical key.** The rule covers keys only. A script credential shows the ledger a script hash and not the algorithms the script checks, so the ledger cannot stop a holder from moving from a quantum-resistant key to a script that accepts Ed25519 signatures. Anyone relying on a script credential must read the script to know whether it is quantum-resistant. The rule also does not reach pool credentials through this CIP alone, because CIP-0175 defines their certificates. It applies to pools only if CIP-0175 adopts the same rule.

**DRep credentials.** DReps may register with a PQ credential. An existing DRep migrates with the DRep update certificate, which gains an optional field for the new credential. An update without the field leaves a pending migration unchanged.

```cddl
; DRep update certificate gains an optional migration.
update_drep_cert = (18, drep_credential, anchor / null, ? migration)
migration = credential          ; the new credential
          / null                ; null withdraws a pending migration
```

**DReps that are scripts.** A DRep whose credential is a script migrates in the same way: the old script approves the update certificate, and the new credential witnesses it as well. The ledger cannot tell whether a script checks Ed25519 signatures, so retiring Ed25519 does not make a script DRep inactive. Its operators are responsible for moving to a quantum-resistant script. A script that does not allow an update certificate cannot migrate, and its operators must register a new DRep. A script that allows anyone to submit an update certificate, such as one that always succeeds, would let anyone migrate it and take its delegations.

**Constitutional Committee hot credentials.** A member's existing cold credential may authorize a PQ hot credential using the existing committee hot-key authorization certificate, which names the hot credential by the identifier described below.

**Constitutional Committee cold credentials.** A member whose cold credential is a key hash is moved to a PQ credential by an Update Committee governance action, with the same term limit. A member whose cold credential is a script rotates the keys the script checks, through the script's own upgrade rules or a datum it reads, or is moved to a new script by an Update Committee action. A native script can name PQ key hashes directly (see Native scripts below). #1371 notes that most sitting members already use Plutus script credentials.

**Committee credential identifiers.** The ledger today lists committee credentials as hashes marked only as key or script. A hash does not show its algorithm, so voters cannot tell whether a nominee's key is quantum-resistant. From the PQ Readiness hard fork, an Update Committee action, a hot-key authorization certificate and the committee's entry in ledger state identify each credential by:

- whether it is a key or a script;
- its type, which is the algorithm identifier for a key, and native or the Plutus version for a script;
- its hash;
- an optional label, such as the member's name, which the ledger does not check.

```cddl
; Committee credential identifier, used for cold and hot credentials.
committee_credential = [0, alg_id, addr_keyhash, ? label]
                     / [1, script_type, script_hash, ? label]
script_type = uint              ; 0 = native, n = Plutus Vn
label       = text .size (0..64)
```

The ledger must reject an action or certificate that names a key whose stated algorithm is not active for the role. The stated type is a claim when it is submitted, and the ledger enforces it on use: a witness counts only if both its algorithm and its key hash match the identifier. A nominee who states the wrong algorithm therefore holds a seat they cannot use. The identifier does not show which algorithms a script checks, so a nominee with a script credential should publish the script for voters to review. At the hard fork, existing key-hash entries are recorded as Ed25519.

**SPO governance voting credentials.** SPO governance votes move from the pool's cold key to a hot credential. [CIP-0175][CIP-0175] defines the mechanism: a certificate signed by the pool's cold credential authorizes a hot credential for the pool in ledger state, and an SPO vote states whether it is cast under the cold credential or under that hot credential. This CIP depends on CIP-0175 and adds one requirement: a hot credential may be a key or script of any algorithm accepted for the pool hot role.

**SPO cold credentials.** The revision of CIP-0175 in [PR #1373][CIP-PR-1373] specifies the certificates by which a pool replaces its cold credential. Under this CIP the replacement is a credential migration: the pool ID changes to the hash of the new cold credential, and delegations follow it. Block production identifies a pool by the cold key in its operational certificate, so a pool that migrated to a quantum-resistant cold key before the consensus layer accepts one could not produce blocks. A pool should therefore migrate its cold credential only once the consensus-layer CIP allows it (#1371). Until then it can protect its votes with a hot credential, although its classical cold key can still authorize a different one.

**Calidus keys.** The Calidus key of [CIP-0151][CIP-0151] is an Ed25519 key registered in transaction metadata, which ledger rules do not read. It remains an off-chain identity for a pool, as CIP-0175 describes. Calidus keys should also be ensured as post-quantum, which requires a revision of CIP-0151 that lets a Calidus key be a PQ credential. A pool may use the same PQ key as its Calidus key and its hot credential.

**Native scripts and required signers.** A PQ key hash is a 28-byte key hash, so the existing native-script signature constructor and the existing required-signers field accept it. A requirement for the key hash `h` is met by a PQ witness whose PQ key hash is `h` and whose algorithm is accepted for the role the script or signer serves. No new native-script constructor and no new voter kinds are needed: a DRep or committee credential that is a PQ key hash uses the existing voter kinds. A script provides post-quantum protection only if every path through it requires PQ signatures (#1371).

### PQ payment and stake credentials

PQ payment and stake credentials become available at the PQ Readiness hard fork, at the same time as PQ governance credentials. Using them is optional. A holder migrates by spending legacy outputs to a tagged address, and by registering and delegating a PQ stake credential, which wallets should present as one action. There is no authorization that lets an existing payment or stake key hash be signed for by a PQ key, for the reasons given under [Why payment and stake keys need no authorization](#why-payment-and-stake-keys-need-no-authorization).

**Addresses.** The PQ Readiness hard fork adds tagged addresses, following CIP-0019. A tagged address has the same parts as the CIP-0019 address it extends, under a new header type, and each key-hash part is preceded by its two-byte algorithm identifier. Script-hash parts carry no tag. The header value and byte layout must be agreed with the CIP-0019 maintainers. This draft proposes a single new header type followed by a tagged encoding of each part, so that the number of header values does not grow with the number of credential combinations. The key hashes themselves are unchanged in size and form, so the credential a tagged address contains is the same credential used in certificates, native scripts and required signers.

The examples below show what each part of a tagged address contains. `0x0001` and `0x0002` stand for two quantum-resistant algorithms. The identifiers are placeholders, and the header and the encoding of each part are not shown because they are not yet agreed.

| Address | Payment part | Stake part |
|---|---|---|
| Payment and stake keys under the same algorithm | `0x0001`, 28-byte payment key hash | `0x0001`, 28-byte stake key hash |
| Payment and stake keys under different algorithms | `0x0001`, 28-byte payment key hash | `0x0002`, 28-byte stake key hash |
| Script payment part with a PQ stake key | 28-byte script hash, no tag | `0x0001`, 28-byte stake key hash |
| Payment key only, no stake part | `0x0001`, 28-byte payment key hash | None |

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

**Deposits.** This CIP does not raise any deposit. Stake and DRep deposits offset the ledger state that a registration occupies, and a PQ key hash occupies the same 28 bytes as a legacy one. A credential migration carries the deposit over, and adds one credential to ledger state only while it is pending. The larger keys and signatures are carried in transactions, where the size fee pays for them. The fee does not charge separately for the time taken to verify a signature, so benchmarks should confirm that the size limits also bound the verification work in a block.

### PQ Enabled

PQ Enabled is reached for a governance role when a parameter update sets the status of Ed25519, and of Ed448, to retired for that role. It is ratified like any other security-group parameter update. From the epoch in which it is enacted, the following rules apply to that role.

**Witnesses.** A witness under Ed25519 or Ed448 no longer satisfies a requirement for the role. A vote, certificate or proposal that needs such a witness is invalid. A retired key cannot authorize a credential migration either.

**Inactive registrations.** Every registration under a credential whose algorithm is retired for its role becomes inactive, unless a migration to an accepted credential was accepted before the retirement took effect. A migration still pending at that point takes effect on schedule. An inactive DRep or pool returns by registering again under an accepted credential, and its delegators must delegate to the new identifier. The retirement CIP adds a second route, in which an owner who holds the wallet seed proves it. If governance finds that a retirement was a mistake, it can set the status of the algorithm back to active or deprecated, and registrations under it work again.

**Pending governance actions.** When a retirement takes effect, the ledger removes every governance action that has not been enacted, together with the votes cast on it, and returns its deposit as if it had expired. Anyone who still wants the action must submit it again, and it is then decided only under accepted algorithms.

**DReps.** An inactive DRep is treated as inactive under the CIP-1694 rules. The stake delegated to it is left out of the DRep voting stake, which has the same effect as an abstention on every governance action.

**Pools.** If the pool hot role is retired for a pool's hot credential, or the pool has no hot credential and the pool cold role is retired for its cold credential, its stake is excluded from the SPO voting stake, both from the stake counted in favor and from the total. A pool whose cold credential is still accepted returns by authorizing a new hot credential. If the pool cold role is retired for its cold credential, the pool is also left out of every stake distribution built from a snapshot, including the leader schedule. Governance should therefore not retire Ed25519 for the pool cold role until the consensus layer accepts quantum-resistant cold keys and enough pools have migrated to keep the chain producing blocks.

**Constitutional Committee.** A member whose hot or cold credential is under an algorithm retired for that role has no vote that counts, as if it had no hot credential. A member whose cold credential is still accepted returns by authorizing a new hot credential. Otherwise the member must be seated again by an Update Committee action.

**Readiness before retirement.** A retirement that leaves the committee without a quorum, or most DRep stake inactive, would leave governance unable to act. On-chain evidence should therefore show, before a role is retired, that adoption of accepted credentials for that role meets or exceeds the threshold at which that role approves a hard fork. Under the mainnet parameters of epoch 674 (December 2026), that is 0.60 of the active DRep voting stake (`dvtHardForkInitiation`) and 0.51 of the SPO voting stake (`pvtHardForkInitiation`). Every sitting committee member should also hold accepted hot and cold credentials. This is guidance for governance and not a ledger rule. The Open Questions ask whether the level is right and whether it should become a constitutional guardrail.

**Status of other roles.** Ed25519 and Ed448 stay active for the payment and stake roles. Legacy outputs remain spendable, legacy reward accounts withdrawable, and legacy stake credentials delegate and earn rewards.

### Protocol parameters

| Parameter | Type | Initial value | Changeable by |
|---|---|---|---|
| `acceptedAlgorithms` | map | Ed25519 and Ed448 active for every role, plus the algorithms of the algorithm CIP, active for every role | Security-group parameter update (statuses, within the limits under Changing a status); hard fork (new algorithms) |

`maxTxSize`, `maxBlockBodySize` and `maxBlockHeaderSize` are existing parameters, to be revised from benchmarks. The block-production scheme parameter is specified by the consensus-layer CIP.

### Versioning

Changes to `acceptedAlgorithms` within its limits are made by CIP-1694 parameter-update actions and do not require a new CIP. Adding an algorithm requires a companion CIP and a hard fork but no change to this CIP. Any change to the stages, the credential migration rule, the rules under PQ Enabled or the roles whose Ed25519 or Ed448 status this CIP lets governance change requires a CIP that supersedes this one. The retirement CIP may change the Ed25519 and Ed448 status for the payment and stake roles without superseding this one.

## Rationale: How does this CIP achieve its goals?

### How this CIP addresses CPS-0027

CPS-0027 asks which post-quantum signature schemes Cardano should adopt and whether to adopt more than one. This CIP answers the second question and defers the first. It requires at least two active quantum-resistant algorithms from different hardness families, because a break in one family should not leave the chain without a target. It leaves the choice of algorithms to the algorithm CIP, because that choice needs cryptographic review that is different in kind from review of a ledger mechanism. #1371 compares the candidates.

The design envelope is set from the two standardized schemes CPS-0027 names, ML-DSA (FIPS 204) and SLH-DSA (FIPS 205). Falcon, if finalized as FIPS 206, and SQIsign, if standardized, both fit within it. The requirements a target must meet mirror the CPS-0027 criteria: published security review, a reference implementation suitable for `cardano-base`, key and signature size, and adoption elsewhere.

The PQ verification code that the ledger needs for witnesses is the same code CPS-0027 asks to expose as Plutus builtins. The two efforts should share one implementation and one identifier registry.

### Why the target algorithms are named elsewhere

The algorithm choice and the migration mechanism have different reviewers, different evidence, and different rates of change. Fixing a scheme here would tie a long-lived mechanism to a decision the community may need to revisit, and would repeat the scope problem that ended the earlier attempt in issue #413 and PR #441. The identifier interface keeps this CIP complete without that coupling: an implementor knows how a target is identified, hashed, verified, accepted and retired, and the design envelope bounds the sizes.

The separation has one limit. Governance can activate only algorithms whose verification code a hard fork has already added. The algorithms of the algorithm CIP must therefore be implemented before the PQ Readiness hard fork.

### Why enforcement is a parameter, not a hard fork

Nobody can say whether a key-recovery attack on Ed25519 will arrive next year or in ten years. Until it does, post-quantum signatures cost capacity and fees and protect nothing that is under attack, so there is no reason to force them early. When it does arrive, governance needs to act within weeks, not wait for a hard fork to be scheduled, built and deployed.

Hard forks are also sequential. Tying enforcement to a protocol-version bump would entangle it with every unrelated feature in the same release, and force a choice between delaying both or shipping both. A security-group parameter avoids that: the hard fork ships the code and the parameter turns it on, role by role, when the evidence calls for it. The same parameter later retires a classical or quantum-resistant algorithm that turns out to be weak, once a hard fork has added its replacement. #1371 proposes the same pattern for KES.

### Why governance credentials move first

Forging one holder's key yields that holder's funds. Forging enough Constitutional Committee, DRep and SPO keys yields control of ratification: the ability to pass a hard fork, block the response to a cryptographic break, or withdraw from the Treasury. The authorization channel must therefore be secured before anything it authorizes.

Governance credentials belong to a small, identifiable, and largely professional population that can be asked to rotate keys, and governance votes are infrequent, so witness size matters less than for payments (#1371). This makes the most conservative schemes, such as hash-based SLH-DSA, practical for them.

Deprecation lets governance stop the number of legacy credentials from growing before it retires the algorithm. It takes nothing away from a participant who has already registered, so it can be used early.

Unmigrated DReps are treated as inactive and unmigrated pools are left out of the tally, so that absent stake does not act as a vote against every later action. They cannot return with the retired key. Once an algorithm is retired the ledger has no reason to trust its signatures, and a rule that still accepted one for a last migration would let whoever forged the key first take the registration and its delegations.

Pending actions are removed for the same reason. Votes already cast on them were signed under an algorithm that governance has just found unfit for voting, and the stake behind those votes may change at the same moment. Submitting an action again costs its proposer time, and gives every action a vote in which all signatures are trusted.

The SPO voting credential follows the cold/hot split already used by the Constitutional Committee and uses the hot credential certificate of CIP-0175. This CIP does not define a pool certificate of its own, and it does not tie the vote to the Calidus key of CIP-0151. CIP-0175 already specifies the certificate as ledger state, with rules for overwriting and invalidating votes, and it explains why a key registered in metadata cannot authorize a ledger vote. It lets SPO votes be signed with quantum-resistant keys without waiting for consensus-layer work.

### Why existing identities move through existing certificates

A single PQ authorization certificate could attach a PQ key to any Ed25519 key hash. That would keep every identifier, but it would add an entry to ledger state for every key hash that used it, require a deposit, need a one-way rule and per-role deadlines to be safe, and make the first hard fork larger than it needs to be.

The identities that matter most for governance already have certificates that can carry a new key: the DRep update certificate, the committee hot-key certificate and Update Committee action, and the pool certificates of CIP-0175. Using them moves a DRep or pool and its delegations with no new certificate type. #1371 proposes binding certificates for this purpose; the existing certificates do the same job here.

### Why a migration changes the identifier

A DRep ID or pool ID is the hash of its credential. If the identifier stayed the same after the credential changed, it would remain the hash of a key that no longer signs anything. The ledger would have to keep a map from old identifiers to current credentials for as long as the chain runs, and the owner could no longer derive the identifier from the key they hold. With a new identifier, the map is needed only while a migration is pending, and every identifier again matches a key or script in use.

A new identifier also makes a change of control visible. If the identifier stayed the same, a pool or a DRep's voting power could pass to another party with nothing for delegators to see. With a new identifier, the change is public, delegators who do nothing are carried across, and those who object have at least one full epoch to delegate elsewhere.

The cost is that a DRep or pool has to publish its new identifier, and that explorers, wallets and voting records have to follow the change. The ledger also has to rewrite delegations at an epoch boundary. It already finds and clears every delegation to a retiring pool at that point, and a migration would redirect those delegations in the same way. Because each DRep or pool has at most one pending migration, a delegation is rewritten at most once in an epoch for each role. The ledger team needs to confirm the cost when many DReps or pools migrate at once (see Open Questions). [Dean (2026)][dean-rotation] makes the full case for this design.

A credential can be migrated again, which keeps the mechanism useful after the first move. The one limit is that a quantum-resistant or hybrid key cannot give way to a classical one, so a completed migration cannot be undone. A holder can choose a scheme for its cost and security, and move again if that scheme is later found to be weak, as long as they do so before it is retired.

### Why payment and stake keys need no authorization

A payment key controls only its owner's value, and a holder can protect it with an ordinary transaction to a tagged address. An authorization rule for every payment key hash would add ledger state for every key a wallet has ever used, for a protection the holder can get by moving.

The same reasoning applies to stake keys. The ledger moves delegations for DReps and pools because those delegations belong to other people, who would otherwise all have to act. DReps and pools are also few. A stake key carries only its owner's delegation, and there are far more of them. Its owner has to move funds to a PQ payment credential in any case, and the new address can carry a PQ stake credential in the same transaction. Deregistering the old stake credential returns its deposit.

The authors are still discussing this point (see Open Questions).

Leaving out such an authorization has a cost, which this CIP states plainly. Value cannot be protected in place: an exchange deposit address, a key hash written into a native script, a datum or a Plutus required-signer check, all keep depending on the Ed25519 key until their owners move to new credentials or new scripts. Holders and applications in that position need to migrate actively, and the retirement CIP must give them notice before Ed25519 is retired for payments.

### Why stake migration is left to the retirement CIP

Delegated stake is the source of power on Cardano, and an adversary who can forge stake keys can redirect it without stealing anything. A stake cutover, which removes legacy stake credentials from the stake distribution, closes that route. It needs a deadline, a notice period and a rule for what happens to stake that misses it, and it changes pool rankings and saturation at one boundary.

Those decisions belong with the other forced and permanent rules in the retirement CIP. This CIP makes PQ stake credentials available from the PQ Readiness hard fork, so holders and pools can move voluntarily, and gives the retirement CIP the per-role status it needs to enforce the move. The dependency also runs the other way: a forged payment key can move the funds and change their stake association whatever the stake credential is (#1371), so stake protection is only complete once payments are protected too.

### Why addresses carry the scheme

#1371 considers two formats. Putting an explicit scheme identifier in the address shows the scheme before authorization but changes the address format. Keeping the address unchanged and revealing the scheme only in the witness avoids that, but then the ledger cannot tell from an address which scheme protects it.

This CIP takes from both. The credential stays a 28-byte key hash, so nothing that handles credentials changes: certificates, native scripts, required signers, Plutus signatories and governance voters all accept PQ key hashes, including those of hybrids, as they are. The address carries the scheme as a tag, so later rules can act on existing value by scheme, readiness can be measured before value moves or an algorithm is retired, and rules such as stopping payments to legacy addresses can be enforced by the ledger. The ledger checks the tag against the witness at spend time, so a tag cannot misrepresent the scheme without locking its own output. The cost is a new address type, which ecosystem tooling must parse and support.

### Why hybrids are accepted

A hybrid credential is a valid migration target. It lets cautious holders and institutions move without relying on a single new algorithm, and it stays secure while either of its components is. Giving each hybrid its own identifier keeps the ledger rules uniform: a hybrid is accepted, deprecated or retired like any other algorithm, and its verification is a single function in the cryptographic library. A hybrid is retired only if its quantum-resistant component is broken. Hybrids cost two signatures in every witness, so holders who want smaller witnesses can move to a quantum-resistant algorithm alone.

### Why Ed448 is accepted

Ed448 gives holders and governance a stronger classical key than Ed25519, at about the 224-bit security level instead of 128, for a verification key of 57 bytes and a signature of 114 bytes ([RFC 8032][RFC-8032]). That is a margin against improved classical attacks at a small cost in size. It is not a defense against a quantum computer, and a new mathematical method that breaks Ed25519 could also reach Ed448. It is therefore retired together with Ed25519. #1371 also names Ed448 as a possible classical component of a hybrid.

The retirement CIP treats value and stake under Ed448 in the same way as value and stake under Ed25519. Without that, they would stay exposed to a quantum computer after Ed25519 is retired. The cost of choosing Ed448 is a second move: a holder has to move value again to a quantum-resistant key, and a DRep or pool changes its identifier each time.

### Why each step is triggered by governance

No step in this procedure occurs on a date written into this CIP. The PQ Readiness hard fork and each retirement are governance actions. If the threat develops faster, governance can act at once. If adoption lags, governance can wait. This CIP sets no minimum notice periods: they would only bind governance at the moment it most needs to move. Notice periods for rules that take something away from holders, such as deadlines, belong in the retirement CIP.

Two kinds of rule are kept apart here. When it is appropriate to retire an algorithm is a judgment for governance, and limits on that judgment belong in the Constitution and its guardrails, which should be amended to cover `acceptedAlgorithms`. What the ledger does once an algorithm is retired is a ledger rule, and belongs in this CIP and the retirement CIP.

### What this CIP does not fix

The ledger accepts a migration signed by the current credential of a DRep or pool. It cannot tell whether that signature was made by the owner or by someone who forged the key. An adversary who can forge a legacy key before Ed25519 is retired for the role can migrate the registration to a key of their own, as long as they do so before the owner's own migration takes effect. While the owner's migration is pending, the forger can also withdraw or replace it. Retirement closes this route, because a retired key can no longer authorize a migration.

For a governance credential the loss is wide: the adversary would hold that DRep's or pool's delegations under a new identifier. This CIP relies on the following, and none of them is a ledger rule that tells a rightful migration from a forged one:

- Governance participants are expected to move while Ed25519 is still believed secure, and readiness should be checked before any role is retired.
- Migrations are public and take effect at least one full epoch, about five days, after they are submitted. A DRep or pool operator who sees a migration they did not make can withdraw it, although a forger can submit it again, and can warn delegators, who can delegate elsewhere before it takes effect.
- The retirement CIP adds a recovery route for owners who hold the wallet seed (#1371).
- Checkpoints of chain history should anchor the migrations made while classical signatures were trusted, so that a later forged history cannot replace them (#1371).

Whether governance needs stricter protection than this is posed in the Open Questions.

### Alternatives considered

- **A PQ authorization certificate for every key hash.** Rejected in favor of existing certificates for governance identities and of moving value for payment and stake keys. The reasons are given under [Why existing identities move through existing certificates](#why-existing-identities-move-through-existing-certificates).
- **Enforcement by hard fork.** Rejected because hard forks are sequential and slow to schedule, and enforcement may be needed quickly or not at all.
- **A stake cutover and a receiving deadline in this CIP.** Moved to the retirement CIP, so that this CIP can ship first and the forced rules can be decided with their notice periods and recovery mechanism.
- **Scheme only in the witness**, as in #1371's second option. Rejected on its own because later rules could not tell from an address which scheme protects it.
- **A new credential constructor carrying the algorithm.** Rejected because every structure that holds a credential would change: certificates, native scripts, voters and the Plutus script context. The committee credential identifier is a narrow exception. It appears only in committee actions, certificates and state, and voters need it to see what they are voting for.
- **Keeping the identifier when the credential changes.** Not adopted in this draft, because the ledger would need a permanent map from identifiers to credentials. The reasons are given under [Why a migration changes the identifier](#why-a-migration-changes-the-identifier), and the choice is posed in the Open Questions.
- **Letting a retired key authorize one last migration.** Not adopted in this draft, because whoever forged the key first could take the registration. The choice is posed in the Open Questions.
- **A single, permanent migration.** Rejected because a quantum-resistant algorithm may itself have to be replaced. The rule adopted only prevents a return to a classical algorithm.
- **Script-based post-quantum wallets only**, as described in CPS-0027. Complementary but insufficient on its own, as it protects holders who act but does not cover pool votes, pool certificates or the credentials of holders who do not.

### Backward compatibility

PQ Readiness is additive. Existing credentials, addresses, witnesses, and certificates remain valid, and existing tooling continues to work for legacy credentials. Tagged addresses are a new address type that wallets, exchanges and explorers must learn to parse before their users can receive at them. A credential migration changes the identifier of a DRep or pool, so tools that store DRep IDs and pool IDs must follow the change. Registrations that name the old identifier, such as those under CIP-0088 and CIP-0151, must be made again. The ledger identifies committee credentials in a new form, which governance tools must learn to read. Deprecating Ed25519 for a governance role prevents new registrations under it and leaves existing credentials working. A retirement under PQ Enabled changes the meaning of governance witnesses for the role retired, which makes DReps, pools and committee members that have not moved inactive, and removes every pending governance action. No stage of this CIP prevents a legacy key from spending, withdrawing or delegating.

### Open Questions

The Specification states one choice on each point, so that reviewers have a complete design to assess. Some of those choices are not settled, and the authors are asking for views on them. The first group lists them with the main alternatives. The second group needs answers from the teams named before the Specification is final.

**Choices that may change**

1. **Identifier after a migration.** Should a DRep or pool receive a new identifier when its credential changes? This draft says yes, so that every identifier matches a credential in use and delegators can see the change ([Dean, 2026][dean-rotation]). The alternative keeps the original identifier and records the current credential in ledger state. Delegations and outside references would then stay as they are, at the cost of a permanent map and an identifier derived from a key that no longer signs. The open revision of CIP-0175 ([PR #1373][CIP-PR-1373]) takes that approach for pools, and the two CIPs need to agree.
2. **Effect of retirement on late participants.** Should a retired key be able to do anything at all? This draft says no: a DRep or pool that did not move in time is inactive, and must register again or recover by proof under the retirement CIP. The alternative pauses it and lets the retired key authorize one last move, perhaps until a deadline. That is easier on an owner who is late, and on everyone if an algorithm is retired by mistake, but it also lets a forger make that move.
3. **Pending actions and earlier votes.** What should happen to governance actions still open when an algorithm is retired? This draft removes them, and they must be submitted again. Two alternatives keep the actions open: votes cast under the retired algorithm stop counting and must be cast again, or all earlier votes keep counting. Removal is the simplest rule and leaves no vote in doubt, but it also discards actions that have nothing to do with the retirement.
4. **Inactive stake and thresholds.** How should inactive participants count toward thresholds, so that excluding their stake does not concentrate authority among those who moved (#1371)? This draft leaves their stake out.
5. **Readiness before retirement.** Which level of adoption should be shown before a role is retired? This draft uses the threshold at which the role approves a hard fork, which is 0.60 for DReps under the parameters of epoch 674. The alternative is the highest threshold that applies to the role, which is 0.75 for DReps. A higher level leaves fewer participants behind, and lets a smaller group delay a retirement. Should the Constitution's guardrails require the chosen level, or should it remain guidance?
6. **Returning to a classical key.** Should a DRep or pool be able to move from a quantum-resistant or hybrid key back to a classical one while the classical algorithm is still accepted? This draft does not allow it. The alternative leaves the choice to the holder and relies on retirement to end the use of classical keys, as the open revision of CIP-0175 does for pools. That would give a way back if a new algorithm proved weak before another was available.
7. **Deprecation.** Should deprecating an algorithm stop new governance use of it, as this draft proposes, or only signal that retirement is expected?
8. **Committee credential identifiers.** This draft has each committee credential state its type, and the ledger enforces the statement when the credential is used. Is that enough, or should a nominee prove the algorithm before being seated? The proof could be the verification key, included in the action, or a signature from each nominee on chain before ratification. Either gives voters more certainty, and makes an Update Committee action larger or slower. Is the optional label useful, given that the ledger does not check it?
9. **Stake keys.** Should a stake key be able to move to a new credential in place, as a DRep or pool can? This draft has the holder move funds to a new address and register a new stake credential, for the reasons given under [Why payment and stake keys need no authorization](#why-payment-and-stake-keys-need-no-authorization).
10. **Ed448.** Should Ed448 be retired together with Ed25519, as this draft proposes, or be able to outlast it? Outlasting it would help if an attack breaks Ed25519 but not Ed448, and would leave a key that is vulnerable to a quantum computer in use after a role has reached PQ Enabled.

**Questions for implementation**

11. **Details of credential migration.** The ledger team should confirm two points. Can delegations be redirected through the steps that pool retirement already uses, without delaying the epoch boundary when many DReps or pools migrate at once? And what does a Plutus V3 script see when an update certificate carries the new field, given that a script which approves a metadata change might approve a migration without knowing it?
12. **Stricter protection for governance.** A migration cannot tell a rightful owner from an adversary who has already forged the key (see What this CIP does not fix). This draft gives delegators at least one full epoch, about five days, to react. Candidates for more are a longer minimum notice, or a second factor that a forger cannot reproduce. Each makes migration slower or more demanding.
13. **CIP-0175 and pool identifiers.** The open revision of CIP-0175 ([PR #1373][CIP-PR-1373]) carries the pool hot credential, cold-credential rotation and a pool update certificate with optional fields. Its rotation keeps the pool ID and needs to be aligned with the rule in this CIP. The ledger team should confirm that it can ship in or before the PQ Readiness hard fork, how its rule that a cold vote overrides a hot vote applies after the pool roles are retired, and how pool votes are protected in the period before the consensus layer accepts quantum-resistant cold keys.
14. **Address encoding and domain tag.** The value of the domain-separation tag must be fixed with the ledger team. The header value and byte layout for tagged addresses need agreement with the CIP-0019 maintainers, and the Plutus script context needs a representation of the tag.
15. **Outputs locked by scripts.** A Plutus script cannot be classified by signature algorithm. Classical-signature checks inside Plutus scripts are not addressed by this CIP, and script authors must migrate their contracts using post-quantum Plutus builtins (#1371). Native minting policies under legacy keys need a separate mechanism if their policy IDs are to be kept (#1371).
16. **Interim governance protection.** Constitutional Committee and DRep credentials can already be Plutus script hashes, and hash-based signatures can be verified with Plutus's existing builtins within one transaction's budget (#1371; measurements posted to this CIP's discussion). Governance bodies could adopt such credentials before the PQ Readiness hard fork.

## Path to Active

### Acceptance Criteria

- [ ] The algorithm CIP, specifying at least two quantum-resistant algorithms from different hardness families, is merged with status Proposed.
- [ ] CIP-0175 allows a hot credential of any accepted algorithm and replacement of a pool's cold credential by migration to a new pool ID, and is implemented in or before the PQ Readiness hard fork.
- [ ] The PQ Readiness hard fork is ratified and enacted on mainnet.

This CIP will become Active when the PQ Readiness hard fork is enacted on mainnet. PQ Enabled is a governance decision under the parameter this CIP defines, and may never be needed. Wallet and exchange support for PQ credentials is not a precondition: the hard fork needs their support for the new era, and PQ features can follow it.

### Implementation Plan

This proposal requires one hard fork, the PQ Readiness hard fork, which carries every rule in this CIP. PQ Enabled is reached by parameter updates. CIP-0175 also needs a hard fork, which may be the PQ Readiness hard fork. Quantum-resistant block production is specified by the consensus-layer CIP, on its own schedule.

- [ ] Enlist core developers of the ledger for the ledger rules, certificates and parameter changes.
- [ ] Enlist each active node implementation team, so that algorithm identifiers and acceptance rules behave identically in every node.
- [ ] Coordinate with the authors of the companion CIP #1371 and the consensus and research teams working on quantum-resistant operational certificates, KES and VRF, so that the two efforts proceed in parallel and share one algorithm registry.
- [ ] Coordinate with the author of the companion CIP-0175 on hot credentials and migration of the cold credential, and with the authors of CIP-0151 on post-quantum Calidus keys.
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
- [RFC 8032: Edwards-Curve Digital Signature Algorithm (EdDSA)][RFC-8032]
- [NIST IR 8547: Transition to Post-Quantum Cryptography Standards][NIST-IR-8547]
- Office of the National Cyber Director, National Security Agency, and Cybersecurity and Infrastructure Security Agency. [Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities][us-joint-statement]. 2 December 2026.
- Cloudflare. [Cloudflare will be fully post-quantum in 2027][cloudflare-2027]. 3 December 2026.
- David, B., Gaži, P., Kiayias, A., and Russell, A. [Ouroboros Praos: An adaptively-secure, semi-synchronous proof-of-stake blockchain][praos]. EUROCRYPT 2018.
- Malkin, T., Micciancio, D., and Miner, S. Efficient Generic Forward-Secure Signatures with an Unbounded Number of Time Periods. EUROCRYPT 2002.
- Lopp, J., Papathanasiou, C., Smith, I., Ross, J., Vaile, S., and Dallaire-Demers, P.-L. [BIP-361: Post Quantum Migration and Legacy Signature Sunset][BIP-361]. Bitcoin Improvement Proposal, 2026.
- Hoskinson, C. [Midnight and Cardano's Response to the NSA Announcement][hoskinson-nsa]. YouTube livestream, 2 December 2026.
- Dean, A. [Pool and DRep Key Rotation Should Move the Identifier][dean-rotation]. 17 December 2026.
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. [Legacy Signature Retirement][CIP-PR-1347]. Draft CIP, 2026.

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
[CIP-PR-1347]: https://github.com/cardano-foundation/CIPs/pull/1347
[dean-rotation]: https://gist.github.com/Crypto2099/731795ee5ca05f5485a2e4aab7f49c6f
[CIP-PR-1373]: https://github.com/cardano-foundation/CIPs/pull/1373
[CIP-PR-1371]: https://github.com/cardano-foundation/CIPs/pull/1371
[issue-413]: https://github.com/cardano-foundation/CIPs/issues/413
[pr-441]: https://github.com/cardano-foundation/CIPs/pull/441
[FIPS-204]: https://csrc.nist.gov/pubs/fips/204/final
[FIPS-205]: https://csrc.nist.gov/pubs/fips/205/final
[RFC-8032]: https://www.rfc-editor.org/rfc/rfc8032
[NIST-IR-8547]: https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8547.ipd.pdf
[us-joint-statement]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/
[cloudflare-2027]: https://blog.cloudflare.com/project-quantum-leap/
[praos]: https://eprint.iacr.org/2017/573
[BIP-361]: https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki
