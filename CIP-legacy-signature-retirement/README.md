---
CIP: "?"
Title: Legacy Signature Retirement
Category: Ledger
Status: Proposed
Authors:
    - Adam P. Rusch <adam.rusch@intersectmbo.org>
    - Ryan Wiley <rian222@gmail.com>
    - Samuel Leathers <sam@nixedge.com>
    - Adam Dean <adam@crypto2099.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1347
Solution To:
    - CPS-0027 | Approaches to post-quantum signatures: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0027
Created: 2026-12-06
License: CC-BY-4.0
---

## Abstract

The Post-Quantum Credential Migration CIP (the credential CIP) makes quantum-resistant credentials available to everyone at its PQ Readiness hard fork, and lets governance retire Ed25519 for governance roles by parameter update, which it calls PQ Enabled. It forces nothing on payment or stake credentials and takes nothing away from anyone. This CIP carries the rules that do: deadlines, forced migration of stake credentials, an end to payments into legacy addresses, the retirement of Ed25519 for payments and staking, and what happens to value that has not moved by then.

It adds security-relevant protocol parameters, each set by governance with a guaranteed minimum notice. `governanceRotationDeadline` closes the window in which a DRep, pool or committee member whose key was retired can still rotate under it. `stakeCutoverEpoch` removes stake under legacy stake credentials from the stake distribution. `retirementEpoch` starts a Retirement Countdown of at least one year, during which legacy addresses can no longer receive funds and at the end of which legacy keys are rekeyed. `emergencyRekey` imposes the rekeyed state within one to two epochs if the scheme is found to be compromised. In the rekeyed state, called Rekeyed Recovery, unmigrated value stays where it is and can be moved only by an owner who proves knowledge of the wallet's seed phrase with a quantum-resistant zero-knowledge proof.

This CIP does not choose the recovery proof system, does not set a date for any of its stages, and does not itself authorize any hard fork. The authors expect it to follow the credential CIP's PQ Readiness hard fork rather than ship with it, although it can ship in the same hard fork if it is ready.

## Motivation: Why is this CIP necessary?

### The decision Cardano has to make

Once the old keys can be broken, the value left behind them will be taken unless the ledger rules change first. Cardano needs to decide what happens to coins whose owners did not move them, and needs to do so before the old keys fail, while the community can still deliberate with keys it trusts. There are three broad options:

- **Set a deadline and lock what is left.** Coins that have not moved by the deadline can no longer be spent with the old keys. The lock can leave a way back for an owner who proves ownership by other means.
- **Leave the coins for anyone to take.** Whoever first breaks the keys takes the coins, and everyone already invested in the network pays through dilution. This is the default option if no decision is made.
- **Reclaim the coins for the community, by rules set in advance.** After notice and a defined period, coins left behind return to the reserves, as unclaimed property passes into public custody in law.

This CIP takes the first option and is written to prevent the second. It leaves the third to a separate proposal, Unclaimed Property, which only a later hard fork could adopt. The Rationale gives the reasons.

The same question arises, in smaller form, for delegated stake and for governance identities. An adversary who can forge stake keys can redirect delegation without taking a coin, and an adversary who can forge a late DRep's or pool's legacy key can take over its identity by rotating it first. The credential CIP accepts both risks so that it can ship first. This CIP closes them.

### Prior work

**BIP-361.** This proposal was inspired by [BIP-361][BIP-361], "Post Quantum Migration and Legacy Signature Sunset", by Jameson Lopp, Christian Papathanasiou, Ian Smith, Joe Ross, Steve Vaile and Pierre-Luc Dallaire-Demers. BIP-361 argues that a migration of this kind needs a pre-announced, protocol-enforced deadline in order to finish, and that the fate of coins whose owners never migrate is a policy choice a community has to make rather than avoid. Three elements of this CIP come from it:

- the order of the restrictions, in which vulnerable addresses first stop receiving funds and only later lose anything else (the rule that begins with the Retirement Countdown corresponds to BIP-361's Phase A);
- the deadline, after which a legacy signature alone no longer spends (the end of the Retirement Countdown corresponds to the start of BIP-361's Phase B);
- the rescue protocol, under which the authentic owner can still recover after the deadline by proving knowledge that a quantum attacker lacks, such as the seed from which a hierarchical wallet derives its keys (Rekeyed Recovery in this CIP).

This CIP adapts that design to fit Cardano's ledger and CIP-1694 governance. No deadline is a date fixed in advance. Governance sets each one, with a guaranteed minimum of notice.

**Technical foundations.** [#1371][CIP-PR-1371], a companion CIP underneath the credential CIP, sets out the technical foundations of the wider migration. Its section 2.4 describes the transition steps for payment and stake credentials that this CIP carries out, its section 2.7 the recovery of unmigrated credentials by a zero-knowledge proof of seed knowledge, and its section 2.8 checkpoints of chain history.

**Recovery by proof of seed.** Vitalik Buterin proposed the same recovery mechanism for Ethereum in 2024, as an emergency hard fork with a STARK proof of seed knowledge ([Buterin, 2024][buterin-quantum]). The Rationale describes it. The [ZKPoSP research][zkposp] and the related [CIP-0197 draft][cip197-draft] develop the approach for hierarchical deterministic wallets.

**Existing implementation.** A zero-knowledge proof of seed knowledge has already been built for Cardano. Charles Hoskinson's [proof-zk-recovery][proof-zk-recovery] proves that a key credential derives from a wallet's master key and verifies the proof in a Plutus V3 contract. It was written to return funds to their owners after a wallet provider leaked signing keys. The [proof-tool][proof-tool] of Anastasia Labs builds on that work with a complete recovery application. Philip DiSarro of Anastasia Labs has proposed the same use that this CIP makes of such a proof: a fork converts addresses that did not migrate into addresses that require a recovery proof to move funds ([DiSarro, 2026][disarro-recovery]). Both implementations use Groth16 proofs over the BLS12-381 curve, which is not a quantum-resistant proof system. They show that the statement can be proved and verified on chain, and the recovery-proof CIP has to carry it to a proof system that meets the requirements of this CIP (see Rekeying and recovery proofs).

**Community discussion.** On 2 December 2026 Charles Hoskinson presented his thinking on cryptographic agility for Cardano in a public livestream ([Hoskinson, 2026][hoskinson-nsa]). A way to retire algorithms was among the priorities he proposed, and the presentation favored voluntary migration. Under this CIP and the credential CIP together, the migration of payment and stake keys stays voluntary until governance decides that the scheme has to be retired.

### Relationship to the credential CIP

This CIP depends on the credential CIP and changes nothing in it. The credential CIP defines PQ credentials, tagged addresses, authorized keys for DReps, committee members and pools, and the accepted-algorithm set with a status for each role. It lets governance retire Ed25519 for governance roles, and it lets a DRep, pool or committee member whose key was retired still rotate under it, so that a late participant is paused rather than removed. It can be accepted, implemented and completed without this CIP.

This CIP supplies what the credential CIP deliberately leaves out:

- a deadline after which a retired governance key can no longer rotate, so that a forger cannot take over a late participant's identity indefinitely;
- the stake cutover, which removes stake under legacy stake credentials from the stake distribution;
- a rule that stops legacy addresses from receiving funds;
- the retirement of Ed25519 for the payment and stake roles, which the credential CIP reserves to this CIP;
- the condition under which value left under a legacy key can still be moved afterwards.

The credential CIP's tagged addresses are what make these rules possible: an address shows the algorithm of each key-hash part, so the ledger can tell legacy value from value already protected, without waiting for it to be spent.

Until the rules of this CIP are in the ledger, governance has no parameter with which to stop spends or delegation under legacy keys. If Ed25519 were broken in that interval, governance would be protected by the credential CIP, and value and delegation under legacy keys would not be, and the response would need a hard fork.

### Relationship to CPS-0027

[CPS-0027][CPS-0027] describes itself as one part of a larger effort to make Cardano ready for post-quantum security. The credential CIP addresses the ledger side of making post-quantum signatures available. This CIP addresses what follows: retiring the scheme they replace. The verifier for a recovery proof may share primitives with the Plutus builtins that CPS-0027 calls for (see Open Questions).

### Timing

The credential CIP sets out the public reference points for timing: [NIST IR 8547][NIST-IR-8547], which proposes disallowing quantum-vulnerable signature algorithms for United States federal systems after 2035, the joint statement of the Office of the National Cyber Director, the National Security Agency and the Cybersecurity and Infrastructure Security Agency of December 2026 ([joint statement][us-joint-statement]), and Cloudflare's decision one day later to bring its own post-quantum target forward to 2027 ([Cloudflare][cloudflare-2027]). The joint statement does not identify the cryptography affected, and this CIP does not assume that it includes Ed25519.

The relevant event is any method of recovering a private key from a public key, whether it is run on quantum hardware or comes from new classical mathematics. Its date cannot be bounded with confidence. This CIP therefore gives governance instruments and no dates: deadlines with guaranteed notice for the case in which the risk grows gradually, and an emergency switch for the case in which it arrives at once. They have to be in the ledger before they are needed, because a rule written during a break would be written under keys that can no longer be trusted to hold value.

### Stakeholders

- **Ada holders**, who need advance notice, a clear rule for what happens if they do not move, and a way back if they miss the deadline.
- **Constitutional Committee members, DReps and SPOs**, who decide when each deadline is set and whether an emergency exists, and whose own identities are subject to the rotation deadline.
- **Delegators and staking services**, whose stake stops counting at the stake cutover unless it is under a PQ stake credential.
- **Wallet, exchange and custody providers**, who carry most of the migration work for end users and who will build the recovery software.
- **Cryptographers and ledger, consensus and node implementors**, who must build the recovery proof system and implement identical acceptance rules.
- **dApp developers**, whose contracts may rely on signatures under legacy keys.

## Specification

The key words "must", "must not", "should", and "may" in this document are to be interpreted as described in RFC 2119. CDDL fragments extend the Dijkstra-era ledger CDDL as extended by the credential CIP, and have new indices that must be confirmed with the ledger team before implementation.

### Definitions

The terms algorithm identifier, role, accepted-algorithm set, PQ key hash, PQ credential, PQ witness, authorized key, legacy key, tagged address, PQ Readiness and PQ Enabled have the meanings given in the credential CIP. This CIP adds the following.

- **Legacy key-hash credential.** A key-hash credential whose algorithm is Ed25519.
- **Legacy address.** An address that contains a legacy key-hash credential in either position: an untagged CIP-0019 address with a key-hash part, a tagged address whose key-hash part is tagged Ed25519, or a bootstrap (Byron) address.
- **PQ address.** An address none of whose key-hash parts is a legacy key-hash credential and at least one of whose parts is a PQ credential.
- **Legacy output.** An unspent transaction output whose payment credential is a legacy key-hash credential. Every output at a bootstrap address is a legacy output.
- **Script-locked output.** An output whose payment credential is a script hash. It is not a legacy output, whatever the script checks, because the ledger cannot tell from a script hash which signatures the script requires.
- **Legacy stake credential.** A registered stake credential that is a legacy key-hash credential. The ledger records the algorithm of each key-hash stake credential from the witness of its registration; a stake credential registered before the PQ Readiness hard fork is a legacy stake credential.
- **Legacy reward account.** The reward account of a legacy stake credential. Its balance is a legacy reward balance.
- **Late governance identity.** A DRep, Constitutional Committee member or pool whose current signing credential is under an algorithm the credential CIP has retired for its role.
- **Governance PQ Enabled.** The state in which Ed25519 is retired, under the credential CIP, for every governance role: DRep, Constitutional Committee cold, Constitutional Committee hot, pool cold and pool hot.
- **Recovery-proof CIP.** A companion CIP on which this one depends. It specifies each recovery proof system and the derivation schemes it supports.
- **Retirement hard fork.** The hard fork that adds the rules of this CIP to the ledger.
- **Retirement epoch.** The value of the protocol parameter `retirementEpoch`, written `eR`. It is the first epoch of Rekeyed Recovery.
- **Retirement Countdown.** The epochs between the enactment of an action that sets `retirementEpoch` and that epoch.
- **Recovery secret.** A secret from which a legacy key is derived through at least one hardened derivation step, such as the root key of a wallet or the entropy behind its seed phrase. The recovery-proof CIP fixes the recovery secret for each derivation scheme. Where this CIP speaks of the seed or the seed phrase, it means the recovery secret.
- **Recovery proof.** A quantum-resistant zero-knowledge proof that the prover knows the recovery secret from which a legacy key was derived (see Rekeying and recovery proofs).
- **Rekeyed state.** The state in which a legacy key signature is no longer sufficient and a recovery proof is required in its place.
- **Legacy escrow.** A ledger pot, controlled by no key, that receives value that cannot be recovered and releases it to the reserves on a fixed schedule.

### Stages

| Stage | Begins when | Ledger behavior | Ends when |
|---|---|---|---|
| Governance rotation deadline | `governanceRotationDeadline`, set at least `governanceRotationNoticeEpochs` ahead. | A late governance identity can no longer rotate under its retired key. It can rotate only with a recovery proof. | Indefinite. |
| Stake Cutover | `stakeCutoverEpoch`, set at least `stakeCutoverNoticeEpochs` ahead. | Legacy stake credentials are outside the stake distribution, cannot delegate, and earn no rewards. Legacy reward accounts can still be withdrawn from. | Indefinite. |
| Retirement Countdown | A parameter update that sets `retirementEpoch`, at least `retirementMinEpochs` ahead, is enacted. | Legacy addresses can no longer receive funds. Legacy outputs remain spendable and legacy reward accounts withdrawable under legacy keys. Owners have the countdown in which to migrate. | `retirementEpoch`, unless governance moves or cancels it first. |
| Rekeyed Recovery | `retirementEpoch`. | Ed25519 is retired for the payment and stake roles. Legacy value stays in place in the rekeyed state. It can be moved only with a recovery proof. | Indefinite. This CIP sets no end to it. |
| Emergency Rekey (contingent) | A parameter update sets `emergencyRekey` to true. | Legacy credentials are in the rekeyed state: a recovery proof is required in place of a legacy signature. Legacy addresses can no longer receive funds. The countdown, if one is running, is unchanged. | A later parameter update sets it to false, or Rekeyed Recovery continues the state. |

**Retirement hard fork.** The rules of this CIP are added by one hard fork. It may be the PQ Readiness hard fork of the credential CIP or a later one. It adds the rotation deadline, the stake cutover, the rule against new legacy outputs, the rekey rule, the recovery proof witness, recovery of governance identities by proof, the legacy escrow, and the protocol parameters below. Until one of the parameters is set, the hard fork changes nothing for any holder.

**Triggers.** Each parameter is set by a parameter-update governance action. Rekeyed Recovery follows the Retirement Countdown without a further action. None is a hard fork, and this CIP adds no new type of governance action. The stages are independent: governance may set them in any order, or not at all, except as stated below.

**Who decides.** Every parameter of this CIP that starts a stage is a security-relevant parameter in the sense of CIP-1694, so a change to it requires the approval of SPOs as well as the Constitutional Committee and DReps. A parameter update that changes one is invalid before Governance PQ Enabled, so that only votes under accepted algorithms count toward it.

**Without any parameter.** Legacy outputs remain spendable, legacy stake credentials delegate and earn rewards, and late governance identities can rotate, unless the Constitutional Committee, DReps and SPOs set one of the parameters and its epoch arrives. None of this may ever occur. No other event, including evidence of a cryptographic break, changes what a legacy key can do.

### Governance rotation deadline

The credential CIP lets a late governance identity rotate under its retired key to a key of an accepted algorithm, so that a DRep, pool or committee member who moved late is paused rather than removed. It also means that anyone who can forge that key can rotate it first and take over the identity. This deadline closes that window.

`governanceRotationDeadline` is a protocol parameter that is initially unset. A parameter update may set it to an epoch at least `governanceRotationNoticeEpochs` (18 epochs, about three months) after the epoch in which the action is ratified, and may move it later or unset it until it is reached, under the same notice. Once it is reached it cannot be changed.

From `governanceRotationDeadline`:

- a credential under an algorithm retired for its role can no longer authorize a rotation, and a late governance identity can rotate only with a recovery proof for the legacy key hash it was registered with (see Recovery of governance identities);
- a late DRep that does not do so stays inactive. Its operator can register a new DRep under a PQ credential, and its delegators must delegate to the new DRep. Its deposit is returned when it retires;
- a late pool keeps producing blocks only as far as the consensus-layer rules allow, and has no governance vote. It can regain one by recovery proof, or its operator can register a new pool and ask delegators to move.

Committee members are replaced by Update Committee actions as before.

### Stake Cutover

`stakeCutoverEpoch` is a protocol parameter that is initially unset. A parameter update may set it to an epoch at least `stakeCutoverNoticeEpochs` (36 epochs, about six months) after the epoch in which the action that sets it is ratified. A further parameter update may change it under the same conditions until that epoch is reached, and not afterwards.

From `stakeCutoverEpoch`, the following rules apply.

**Stake distribution.** Legacy stake credentials are left out of every stake snapshot taken from `stakeCutoverEpoch`. Stake under a legacy stake credential then adds nothing to the pool it was delegated to, in leader election or in SPO voting stake, and nothing to the voting weight of the DRep it was delegated to. The test is the stake credential, not the payment credential of the output that holds the stake.

**Delegation.** A certificate that delegates a legacy stake credential to a stake pool or to a DRep is invalid. Delegations that legacy stake credentials made earlier have no effect.

**Rewards.** A legacy stake credential earns no rewards on any snapshot taken from `stakeCutoverEpoch`. Rewards earned on earlier snapshots are paid as usual.

**Reward accounts stay open.** A legacy reward account is not locked. Its balance can be withdrawn under the legacy key at full value, to an address that is not a legacy address. The legacy stake credential can be deregistered and its deposit returned. The CIP-1694 rule that a reward account must be delegated to a DRep before it can be withdrawn from does not apply to a legacy reward account from `stakeCutoverEpoch`, because such an account can no longer delegate.

**Restoring stake rights.** An owner regains stake rights by moving the value. The owner spends the outputs to an address whose stake credential is a PQ credential, withdraws the legacy reward balance to that address, and registers and delegates the PQ stake credential. Wallets should present this as one action. A legacy stake credential cannot regain stake rights in place.

**Stake pools.** From `stakeCutoverEpoch`, a pool registration or update certificate must not name a legacy reward account or an owner that is a legacy stake credential. Rewards due to a pool whose registered reward account is a legacy reward account are not paid and stay in the reserves. Stake under an owner that is a legacy stake credential does not count toward the pool's pledge, so a pool that no longer meets its pledge earns no rewards, as under the existing rule. Operators should move the reward account and owner keys of their pools to PQ credentials before the stake cutover.

**What does not change.** Legacy outputs remain spendable under legacy keys at full value until the rekeyed state. A stake credential that is a script hash is not a legacy stake credential and is not affected. Enterprise addresses and bootstrap addresses carry no stake rights and are not affected.

**Example (informative).** A base address with a legacy payment key and a legacy stake key holds 10,000 ada, delegated to a pool, when the stake cutover takes effect. The 10,000 ada stops counting toward the pool and the owner's DRep, and it stops earning rewards. Nothing else changes: the owner can spend the 10,000 ada and withdraw the rewards already earned. A year later the owner restores the wallet in software that supports PQ credentials, sends the 10,000 ada and the reward balance to a PQ address, and delegates from the new stake credential. Rewards resume under the usual snapshot schedule.

### Retirement Countdown

`retirementEpoch` is a protocol parameter that is initially unset. While it is unset, Ed25519 is not scheduled for retirement for the payment and stake roles.

**Setting the epoch.** A parameter update may set `retirementEpoch` to an epoch that is at least `retirementMinEpochs` (73 epochs, about one year) after the epoch in which the action is ratified. Governance sets it when it judges Ed25519 too risky to keep, whether or not a break has been demonstrated.

**Changing the epoch.** Until `retirementEpoch` is reached, a further parameter update may:

- move it to a later epoch;
- unset it, which cancels the countdown;
- move it to an earlier epoch, but only one that is still at least `retirementMinEpochs` after the epoch in which that update is ratified.

No holder therefore ever has less than `retirementMinEpochs` of notice of a scheduled retirement. Once `retirementEpoch` is reached it cannot be changed.

**During the countdown.** Nothing changes in what a legacy key can spend. The countdown is the period in which owners finish migrating, by spending legacy outputs and withdrawing legacy reward balances to PQ addresses. Wallets should show the retirement epoch to every user who holds value under a legacy key.

**A faster response.** If Ed25519 is found to be compromised and the countdown is too slow, the Emergency Rekey applies. It is a separate parameter and a separate decision.

### No new legacy outputs

From the epoch in which an action that sets `retirementEpoch` is enacted, and while `emergencyRekey` is true, the following rules apply. If the countdown is cancelled and `emergencyRekey` is false, they lapse.

**No new legacy outputs.** A transaction must not create an output (including a collateral return output) to a legacy address. If a transaction spends legacy outputs, it must send every output (including change) to an address that is not a legacy address.

**No new legacy accounts.** A transaction must not register a legacy stake credential, and a Treasury withdrawal must not name a legacy reward account.

**No new legacy governance credentials.** A transaction must not register a DRep under a legacy key-hash credential, and an Update Committee action must not name a legacy key-hash credential as a member's cold credential.

Tagged addresses make these rules exact: the ledger can tell from an address alone whether it is a legacy address. The rule fixes the set of legacy outputs, which can only shrink from that point, and makes every spend from a legacy output a migration.

### Rekeying and recovery proofs

Rekeying replaces the condition under which legacy value can be moved. In the rekeyed state a signature under a legacy key is no longer sufficient, because the capability the procedure guards against is the ability to forge that signature. The owner must instead prove knowledge of the seed from which the key was derived. A wallet seed sits behind hash functions that a quantum computer is not expected to invert, so an adversary who recovers a signing key from a verification key still cannot produce the proof (#1371, section 2.7).

**Recovery proof.** A recovery proof for a legacy key hash `h` in a transaction is a zero-knowledge proof, under a proof system marked active in `recoveryProofSystems`, that the prover knows a recovery secret `s` and a derivation path such that a supported derivation scheme applied to `s` yields a verification key whose Blake2b-224 hash is `h`. For a bootstrap (Byron) address, `h` is the address root, and the statement is that the derived key, with the attributes of the address, yields that root. The proof must be bound to the hash of the transaction body, so that it cannot be copied into another transaction. It reveals neither `s` nor the verification key.

**Requirements for a proof system.** The recovery-proof CIP must specify each proof system and its verifier. Governance should mark a proof system active only if its soundness rests on assumptions believed to be quantum-resistant, such as the security of hash functions; if the secret it proves lies above the hardened derivation boundary of the wallet, so that it cannot be computed from any verification key or any child signing key; and if verification fits within transaction and block limits. Adding a proof system the ledger does not yet implement requires a hard fork.

**Supported derivation schemes.** This procedure preserves an owner's ability to recover wherever a recovery proof can exist. The recovery-proof CIP must cover wallets that follow CIP-1852 with the master key generation methods of CIP-0003, including wallets that add a passphrase to the seed phrase. It should cover Byron-era derivation schemes, multi-signature wallets under CIP-1854, and any other scheme in which a key is derived from a seed through hash functions.

**Rekeyed state.** While legacy credentials are in the rekeyed state:

- any requirement for a witness under a legacy key whose hash `h` is a legacy key-hash credential is met only by a recovery proof for `h`, and a signature under the legacy key is not sufficient. This applies to spends, withdrawals, certificates, the required signers of a transaction, and key-hash conditions in native scripts;
- a native script is otherwise evaluated as before, so a script that mixes legacy and PQ key conditions needs a recovery proof for each legacy key hash it relies on;
- recovered value must be sent to an address that is not a legacy address.

Outputs are not rewritten when the rekeyed state begins. Rekeying is a change to the validation rule, so it needs no pass over the UTxO set.

**Entering the rekeyed state.** Legacy credentials enter the rekeyed state at `retirementEpoch`, or earlier if an Emergency Rekey is enacted.

**Hardware wallets and seed entry.** A hardware wallet keeps its seed inside the device and cannot produce a recovery proof. Its owner can avoid needing one by moving the value to PQ credentials, signed with the device as usual, before the rekeyed state begins. An owner who has not done so has to enter the seed phrase into recovery software. This CIP accepts that outcome as the lesser of two harms, the alternative being the complete loss of the value. Recovery software should use the seed once, offline where possible, and should send the recovered value to a PQ credential derived from a new seed.

**Keys with no seed phrase.** A key that was generated directly, and not derived from a seed, has no secret above the key itself, so no recovery proof can exist for it. The ledger cannot tell from a key hash how the key was made. Owners of such keys, including keys generated by command-line tools and by custody systems, need to migrate before the rekeyed state begins, under their legacy keys. Where the ledger can identify a class of legacy output for which no recovery proof can exist, that class moves to the legacy escrow at `retirementEpoch` (see Rekeyed Recovery).

```cddl
; Recovery proof witness (index to be confirmed with the ledger team)
recovery_witness = [proof_system : uint, scheme : uint, target : hash28, proof : bytes]
                 ; target: the key hash, or the address root of a bootstrap address

transaction_witness_set = {
    ; ... entries 0-9 as in the credential CIP ...
    ? 10 : nonempty_set<recovery_witness>
}
```

### Recovery of governance identities

A DRep, Constitutional Committee member with a key-hash credential, or pool keeps the identifier it registered with when it rotates under the credential CIP. That identifier is the hash of a legacy key for every identity registered before the PQ Readiness hard fork. This CIP lets a recovery proof for that legacy key hash authorize a rotation of the identity to an authorized key of an accepted algorithm, together with a witness under the new key.

**At any time.** A rotation by recovery proof is valid at any time, before or after `governanceRotationDeadline`, and whether or not the identity already has an authorized key. Knowledge of the seed is the root of ownership of every key derived from it, so it takes precedence over an authorized key. An owner who finds a rotation they did not make, or who has lost their authorized key, recovers control in this way. It is the way back for a DRep or pool that missed the rotation deadline, and it is the remedy for a rotation that was made with a forged key.

**Pools.** For a pool, the legacy key hash is the Pool ID. A rotation by recovery proof sets the pool's cold credential under CIP-0175.

**Stake credentials.** The credential CIP has no authorized key for stake credentials, so a legacy stake credential regains stake rights only by moving the value, which in the rekeyed state needs a recovery proof for the payment key.

### Rekeyed Recovery

From `eR` the ledger leaves unmigrated value where it is and changes only the condition for moving it. There is no forced migration, legacy value is not reduced, and this CIP sets no end to the state.

**Scheduled rekey.** At the epoch boundary that begins `eR`, legacy credentials enter the rekeyed state for an indefinite period, and Ed25519 is marked retired for the payment and stake roles in `acceptedAlgorithms`. Setting `emergencyRekey` to false does not clear a scheduled rekey.

**Value stays in place.** Legacy outputs, with their native assets, datums and reference scripts, and legacy reward balances remain in the ledger at full value. An owner can move them with a recovery proof for as long as Rekeyed Recovery continues.

**A bounded set.** No transaction can create a legacy output once the Retirement Countdown has begun, so the set of legacy outputs can only shrink. Script-locked outputs are not part of that set.

**Stake distribution.** If the stake cutover has not taken effect by `eR`, its rules apply from `eR`.

**Classes with no possible proof.** At the same boundary, legacy outputs in a class that the recovery-proof CIP lists as having no supported derivation scheme follow the escrow path: their lovelace is moved to the legacy escrow and their native assets are burned, which removes them from the ledger permanently. A class is listed only if the ledger can identify it from the output and no recovery proof can exist for it. Value that is recoverable in principle is never listed.

**What stays locked.** Value whose owner does not return remains locked for as long as Rekeyed Recovery continues. An output under a key with no seed phrase, at an address the ledger cannot distinguish from any other, remains locked with no means of recovery if its owner did not migrate before the rekeyed state began.

**Future governance.** This CIP sets no end to Rekeyed Recovery but does not declare it permanent. The ledger carries rekeyed outputs for as long as they remain, though the community may decide at some later point that the ledger should no longer bear that burden. This CIP carries no rule for that decision. A separate proposal, Unclaimed Property, sets out one design. Any such rule needs a CIP of its own and a hard fork. This CIP commits that no rule which reduces or removes recoverable legacy value takes effect sooner than 365 epochs (about five years) after `eR`. The ledger cannot bind a future hard fork, so the commitment holds for as long as the community honors it.

**Example (informative).** A base address holds one legacy output of 1,000 ada at `eR`. The output is unchanged. Three years later the owner restores the wallet from its seed phrase in recovery software, which builds a transaction that spends the output with a recovery proof and sends 1,000 ada, less fees, to a PQ address.

### Legacy escrow

The legacy escrow is a new ledger pot that is alongside the reserves, the Treasury and the deposit pot. It has no key associated with it, so there is no signature algorithm that protects or endangers it, and this CIP defines no governance action that would withdraw from it.

**Inflows.** At `eR`, the escrow receives the lovelace of classes with no possible proof. These outputs are unrecoverable: no owner can ever produce a proof for them. Only their lovelace moves to the escrow. Their native assets are burned and are permanently removed from the ledger.

**Release.** The escrow has an end epoch `eEnd`. It is set to `eR + escrowDurationEpochs` at `eR`. At the boundary that begins each epoch `e` from `eR + 1` to `eEnd`, the ledger moves `floor(E / (eEnd − e + 1))` lovelace from the escrow to the reserves, where `E` is the escrow balance at that boundary. That is one installment for each epoch of `escrowDurationEpochs`. The installments are equal up to rounding, and the escrow is empty after `eEnd`.

**Accounting identity.** Total lovelace is conserved. The sum of the UTxO set, reward balances, deposits, fees, the Treasury, the reserves and the legacy escrow is unchanged by the scheduled rekey, by any recovery and by any release.

### Emergency Rekey

This CIP adds a boolean protocol parameter, `emergencyRekey`, which is initially false. While it is true, legacy credentials are in the rekeyed state and the rules under No new legacy outputs apply.

**A parameter, not a hard fork.** The rule ships in the retirement hard fork. Switching it on or off is an ordinary parameter-update governance action and needs no node upgrade.

**Independent of the countdown.** `emergencyRekey` can be set whether or not `retirementEpoch` is set, and it does not change `retirementEpoch`. If a countdown is running, the scheduled rekey continues the state at `eR`.

**Timing.** A governance action that meets its voting thresholds is ratified at one epoch boundary and enacted at the next. An Emergency Rekey can therefore be ratified and take effect within one to two epochs of its submission, which is about five to ten days.

**No active proof system.** If no recovery proof system is active when the rekeyed state begins, whether by an Emergency Rekey or at `eR`, the rekeyed state has the effect of a freeze until one is activated.

**Limits.** The Emergency Rekey protects value on the ledger. It does not protect block production, which is governed by the consensus-layer CIP and the block-production parameter it defines (#1371, sections 2.1 to 2.3). It is also unavailable before Governance PQ Enabled, because until then it could be forged or blocked with the capability it exists to stop.

### Protocol parameters

| Parameter | Type | Initial value | Changeable by |
|---|---|---|---|
| `recoveryProofSystems` | map | The proof systems and derivation schemes of the recovery-proof CIP | Parameter update (status); hard fork (new proof systems) |
| `governanceRotationDeadline` | epoch | unset | Parameter update (security-relevant), only after Governance PQ Enabled, at least `governanceRotationNoticeEpochs` ahead |
| `stakeCutoverEpoch` | epoch | unset | Parameter update (security-relevant), only after Governance PQ Enabled, at least `stakeCutoverNoticeEpochs` ahead |
| `retirementEpoch` | epoch | unset | Parameter update (security-relevant), only after Governance PQ Enabled, at least `retirementMinEpochs` ahead |
| `emergencyRekey` | boolean | false | Parameter update (security-relevant), only after Governance PQ Enabled |
| `escrowDurationEpochs` | epochs | 365 | Parameter update, except while the escrow holds a balance |
| `governanceRotationNoticeEpochs` | epochs | 18 | Superseding CIP only |
| `stakeCutoverNoticeEpochs` | epochs | 36 | Superseding CIP only |
| `retirementMinEpochs` | epochs | 73 | Superseding CIP only |

The three minimums are listed for completeness. They are constants of this CIP, not ledger parameters.

### Versioning

Changes to the parameters above within their limits are made by CIP-1694 parameter-update actions and do not require a new CIP. Adding a recovery proof system requires a companion CIP and a hard fork but no change to this CIP. Retiring any future algorithm for the payment and stake roles reuses the Retirement Countdown and the rekeyed state as written, applied to credentials under that algorithm; tagged addresses let the ledger find them. Any change to the rotation deadline, the stake cutover, the rule against new legacy outputs, the rekey rule, the escrow release rule, the minimum notice periods, or the treatment of native assets requires a CIP that supersedes this one.

## Rationale: How does this CIP achieve its goals?

### Why this is a separate CIP

The credential CIP makes quantum-resistant credentials available and lets governance require them for its own roles, and it takes nothing from any holder. This CIP restricts spending, staking and payments into old addresses, and it depends on a recovery proof system that does not yet exist in quantum-resistant form. Keeping the two apart lets the first ship while this one is reviewed and its cryptography is built. A reader may accept the credential migration and reject the rekey, and the migration does not wait on that argument.

The cost is the interval described in the Motivation, in which governance could not stop spends or delegation under legacy keys without a hard fork. This CIP is written so that the interval can be closed: its rules sit behind parameters that default to off, so they can ship in the earliest hard fork that is ready for them and stay unused until governance needs them.

### Why each deadline is decided by governance and not by a date

Nobody can say when Ed25519 will fail. A date written into this CIP would be either too early, in which case owners are forced to move for a threat that has not arrived, or too late, in which case it offers no protection. A parameter lets the decision follow the evidence.

It also keeps the migration of payment and stake keys voluntary for as long as that is safe. Voluntary migration avoids any appearance of confiscation, and holders should be able to move at their own pace while the old keys still hold. What a voluntary migration cannot do is finish. Moving costs a fee and some effort, the benefit is protection against a threat with no date, and a credential type that nobody is required to use protects the holders who were going to be careful anyway. When governance judges that the risk has become too great, there has to be a way to close the question.

The decision belongs to all three governance bodies. Making each parameter security-relevant means the Constitutional Committee, DReps and SPOs must all agree, and restricting it to after Governance PQ Enabled means the vote is cast under keys that cannot be forged.

### Why late governance identities have a deadline

The credential CIP lets a DRep, pool or committee member whose key has been retired still rotate under it, so that one who moved late resumes where it left off and its delegators keep their delegation. That is the right default while keys are believed secure. It also means that an adversary who can forge the legacy key can rotate the identity first and inherit its identifier, voting record and delegations.

The rotation deadline ends that. After it, a legacy key is no longer trusted to name the key that will vote in its place, and the only way back is a recovery proof, which a forger cannot produce. The notice is shorter than for stake or payments because the population is small, identifiable and active in governance: a DRep that neither votes nor updates its registration for `dRepActivity` epochs is already treated as inactive.

### Why stake credentials have a deadline

Delegated stake is the source of power on Cardano. A pool's share of block production follows the stake delegated to it, an SPO's vote weighs what its pool holds, and a DRep's vote weighs what is delegated to the DRep. All of that delegation is set by stake keys, and most stake keys are already exposed on chain, because every delegation and every withdrawal publishes the key.

An adversary who can forge stake keys does not need to steal anything. Redelegating other people's stake to pools and DReps the adversary controls would move block production and voting weight while every coin stayed where it was. Securing the credentials that cast votes is not enough if the weight behind those votes can still be redirected with forged keys. The stake cutover closes that route: after it, only stake under PQ credentials counts.

The deadline costs the owner of a legacy stake key the rewards from the cutover onwards, and nothing else. The balance of the reward account and the value at the address are untouched. That is a strong reason to migrate and a small penalty for being late, since the owner can return at any time by moving the value.

### Why a late stake credential must move its funds

A legacy stake credential cannot regain stake rights in place. If a legacy key could name a PQ key for its stake credential after the deadline, whoever can forge the legacy key could do the same and then delegate the stake. A legacy key is not secure enough to decide where stake goes, and that includes deciding which PQ key speaks for it.

Moving the value to an address with a PQ stake credential has no such weakness. The stake then sits under a credential that was quantum-resistant from the start. An adversary who can forge the owner's payment key could move the value too, but that is theft of the value, which the rekeyed state addresses (#1371, section 2.4, notes the same dependency).

### Why legacy addresses stop receiving with the countdown

If legacy addresses can still receive funds, the legacy set does not shrink. Wallets and exchanges keep paying to old addresses, and each payment creates another output to migrate. Blocking new legacy outputs makes every spend a migration: the change has to go to an address that is not a legacy address, so an active wallet moves through ordinary use. Nothing is taken from anyone by this rule, since every legacy output stays spendable until the rekeyed state.

The rule begins with the Retirement Countdown because that is the point at which governance has declared Ed25519 too risky to keep for payments. It would be inconsistent to keep creating new value under a scheme the ledger has scheduled for retirement. It applies under an Emergency Rekey for the same reason. The rule depends on the credential CIP's tagged addresses: without them, the ledger could not tell from an address whether it is protected.

### Why the countdown is at least one year

BIP-361 states the point directly: a deadline turns quantum security into a private incentive to upgrade. A deadline is fair only if owners can meet it. One year gives wallets, exchanges and custodians time to move their users, and it gives a holder who checks a wallet a few times a year a real chance of seeing the notice. The floor is a constant of this CIP, so every holder knows the least notice a scheduled retirement can carry, whatever governance later decides.

The floor does not leave the network exposed if there is less than a year. That case is what the Emergency Rekey is for.

### Why there are separate parameters

The deadlines and the emergency are different decisions made on different evidence and affecting different people. The rotation deadline concerns a few hundred governance participants; the stake cutover concerns every delegator; the Retirement Countdown concerns every holder. Setting `retirementEpoch` is a judgment that the risk is rising: it gives notice, it can be postponed or cancelled, and once the epoch arrives it cannot be undone. Setting `emergencyRekey` is a finding that keys are being broken or are about to be: it takes effect in days, with no notice, and it can be switched off again if the finding was wrong. One parameter could not serve all of these without giving up either the guaranteed notice or the fast response.

### Why Rekeyed Recovery is the default

Of the three options set out in the Motivation, this CIP takes the first as its default: a deadline, and a lock that leaves the owner a way back. It does so because nothing is taken. The ledger changes the lock, and the owner keeps the only thing that opens it. Seen from the owner's side, the rekey adds one step to spending from a vulnerable address, a zero-knowledge proof, and removes nothing else. The alternative is to return unmigrated value to the reserves once the countdown ends. That takes value from owners who have done nothing wrong, however long the notice, and a rule which runs from the end of the countdown hangs over every holder from the day it is specified.

The mechanism is in line with emerging industry consensus such as the rescue protocol of BIP-361, which restricts legacy spends after its deadline to owners who can prove knowledge that a quantum attacker lacks. Vitalik Buterin proposed this same mechanism for Ethereum in 2024: in a quantum emergency, a hard fork disables signatures under the broken scheme and lets owners move funds with a STARK proof that they know the seed from which their key was derived ([Buterin, 2024][buterin-quantum]). The proof works because hierarchical wallets derive keys from the seed through hash functions, which a quantum computer is not expected to invert. This CIP applies the idea as a scheduled rule from `retirementEpoch` and as the Emergency Rekey before it. A proof of this kind has been built and verified on Cardano through the work of Hoskinson and DiSarro (see Prior work), though not yet under a quantum-resistant proof system.

Rekeyed Recovery has costs:

- Value whose owner does not return stays locked for as long as Rekeyed Recovery continues.
- It puts new cryptography on chain. A quantum-resistant proof system needs a verifier in the ledger, proofs that fit within transaction limits, and provers for every supported derivation scheme.
- Recovery requires the owner to enter a seed phrase into software, which introduces a phishing target.
- It only covers keys derived from a seed. Keys generated directly cannot be recovered, and the ledger alone cannot tell which those are.

### Where the proof system requirements come from

The Specification sets three requirements for a recovery proof system. The first two follow [BIP-361][BIP-361], whose rescue protocol is to be quantum-safe and has the owner prove knowledge of a parent key above a hardened derivation step, which a quantum attacker would be very unlikely to know. Buterin's proposal uses a STARK for the same purpose ([Buterin, 2024][buterin-quantum]). Hoskinson's [proof-zk-recovery][proof-zk-recovery] meets the second requirement for a different reason: signing keys had leaked, so its proof rests on the master key above them. The [proof-tool][proof-tool] of Anastasia Labs binds each proof to the address that receives the recovered funds, and its contract recomputes that binding from the transaction. The rule that a recovery proof is bound to the transaction body extends that design. Both implementations verify their proofs on chain in a Plutus V3 contract, which is evidence that the third requirement can be met for this statement, although a quantum-resistant proof is expected to be much larger. #1371 (section 2.7) notes that performance constraints can be looser for an occasional recovery than for routine transactions.

The implementations described under Prior work prove the recovery statement for CIP-1852 payment and stake keys with a Groth16 proof over BLS12-381. The soundness of Groth16 rests on the hardness of discrete logarithms in elliptic-curve groups, so an adversary with a quantum computer could forge such a proof without knowing any seed. Those implementations do not meet the first requirement. The recovery-proof CIP can reuse their statement and circuit design under a proof system that does.

### Why this CIP sets no end to Rekeyed Recovery

Some value will never be recovered. Keys are lost, owners die without passing them on, and keys with no seed phrase have no proof. Under Rekeyed Recovery that value stays in the ledger, as state that every node carries and as supply that no one can use. The community may decide at some point that the ledger should no longer bear that burden.

This CIP does not make that decision and carries no rule for it. A rule that reduces unrecovered value would hang over every holder from the day it entered the ledger. It is also a separate question from how the scheme is retired, and reviewers can accept one answer without the other. The Unclaimed Property proposal sets out one design. This CIP keeps only the floor of five years for Rekeyed Recovery to run before any such rule can take effect, but it may run longer.

### Why a rekey and not a freeze

The simplest emergency measure is a freeze that rejects every spend from a legacy output while it is in force. A freeze stops theft and stops owners at the same moment, and it leaves governance to decide later how frozen value is released. The rekey stops the same theft, because a forged signature no longer moves anything, and it leaves a way through for an owner who still holds the seed. If no proof system is ready, the rekey has the effect of a freeze until one is.

### Why the Emergency Rekey is a protocol parameter

A protocol-level trigger would need an on-chain detector for a cryptographic break, and no such detector exists. The only available detector is human judgment, so the rekey is switched on by a governance vote.

It is a parameter and not a hard fork because of speed. A hard fork needs a new node release and time for stake pool operators and exchanges to upgrade, which takes weeks. The Emergency Rekey exists for a scenario in which keys are already being broken. With the rule shipped in advance, a parameter update that meets the voting thresholds is ratified and enacted within one to two epochs, which switches the rekey on in five to ten days, and it can be switched off again in the same way. A hard fork remains available to governance for any response this CIP did not foresee.

It is a parameter and not a new type of governance action because of cost. A new action type needs its own ratification rules, changes to the transaction format in every node implementation, and support in every wallet, explorer and governance tool. A parameter update uses machinery that already exists. Making the parameter security-relevant means the Constitutional Committee, DReps and SPOs must all agree, so no single party can impose it. Restricting it to after Governance PQ Enabled, when only votes under accepted algorithms count, prevents the rekey from being forged or blocked with the capability it exists to stop.

### Why seed phrases are entered into software

A recovery proof needs the seed as an input, and a hardware wallet does not release its seed. No design in which the device stays the only holder of the seed can produce the proof with current devices. The alternatives are to leave hardware-wallet owners with no recovery at all, or to accept recovery in software. This CIP accepts recovery in software. The risk is limited by two facts: the owner has the whole of PQ Readiness and the Retirement Countdown in which to migrate with the device in the ordinary way, and a seed used for recovery is abandoned afterwards, because the recovered value goes to a credential under a new seed.

### Why coverage is as wide as a proof allows

The procedure preserves recovery wherever a proof can exist. A derivation scheme is supported whenever a key is derived from a seed through hash functions, whatever wallet produced it. Only where no proof can exist, and the ledger can identify the outputs, does the value go to the escrow at `retirementEpoch`, because value that no one can ever move is better returned to the reserves than left locked. Only the lovelace is moved to the escrow, because the escrow releases to the reserves and the reserves have no use for native assets. The native assets of those outputs are burned. Keys with no seed phrase at ordinary addresses fall outside that rule, since the ledger cannot identify them. Their owners are protected by the Retirement Countdown and by the public campaign, not by the recovery mechanism.

### Why unrecoverable value returns to the reserves through an escrow

The legacy escrow receives one thing under this CIP: the lovelace of outputs in classes for which no recovery proof can ever exist. No owner can rekey or claim those outputs, so their value would otherwise stay locked for good. Value that an owner could still recover never enters the escrow.

Each epoch's staking rewards are drawn as a fixed fraction of the reserves. Adding a large amount to the reserves at one boundary would raise rewards abruptly and then let them decay. Releasing the value in installments over five years spreads that effect. The escrow is a ledger pot, not an address. No key controls it, so it is not a target for forgery, and its end epoch is fixed at `retirementEpoch`, so the return to the reserves completes without any later decision.

### History preservation

The rekeyed state does not alter the historical record. Complementary to this CIP is separate work to anchor the chain's history, including the rotations of governance identities made while classical signatures were trusted, under checkpoints that remain verifiable after classical signatures become forgeable (#1371, section 2.8). This CIP takes no dependency on any particular design.

### Alternatives considered

- **Deadlines fixed in this CIP.** Rejected for the reasons given above. Nobody can forecast the date, and parameters let each decision follow the evidence.
- **No scheduled retirement, only the emergency switch.** Rejected because an emergency measure gives no notice. If the risk can be seen coming, owners should have a year to act on it.
- **No rotation deadline for governance identities.** Rejected because a forger of a late participant's legacy key could take over its identity at any time.
- **Stopping rewards but leaving legacy stake in the stake distribution.** Rejected because the stake would still count toward pools and DReps, which is the risk the stake cutover exists to remove.
- **Locking legacy reward accounts at the stake cutover.** Rejected because it takes from the owner more than the risk requires. The risk is in delegation, not in withdrawal.
- **Permanent freeze of unmigrated outputs.** Rejected because it removes owner recourse. Rekeyed Recovery differs in that the owner keeps a means of recovery.
- **Allowing recovery by whoever breaks a key.** Rejected because it rewards the attack by essentially allowing the attacker to steal the value, which overturns the existing understanding of legitimate ownership.
- **Returning unmigrated value to the reserves when the countdown ends.** Rejected as a default because it takes value from owners who have done nothing wrong. The Unclaimed Property proposal sets out a later and slower version of it as a separate decision.

### Backward compatibility

The retirement hard fork changes nothing until a parameter is set. After the rotation deadline, late governance identities can return only by recovery proof. The stake cutover removes legacy stake credentials from the stake distribution, which affects every delegator, pool operator and staking service that has not moved. From the start of a Retirement Countdown, legacy addresses can no longer receive funds, which affects every wallet, exchange and dApp that still pays to them. From `retirementEpoch` a recovery proof is required to move legacy value, and an Emergency Rekey imposes that requirement earlier. Each scheduled stage is announced with at least its minimum notice, with the epoch visible in ledger state. The Emergency Rekey takes effect when it is enacted.

### Open Questions

The design decisions in this CIP are made in the Specification. The questions below are about implementation and parameters, and they need answers from the teams named before the Specification is final.

1. **Recovery proof system.** The rekeyed state depends on a quantum-resistant zero-knowledge proof of seed knowledge. Cryptographers need to settle which proof system to use, how large its proofs are, what verification costs, whether the verifier belongs in the ledger rules or in Plutus builtins shared with CPS-0027, and whether proofs for many keys can be batched in one transaction. The Groth16 implementations described under Prior work have a 336-byte proof. They are a starting point for the statement to be proved, not for the proof system, and a quantum-resistant proof is expected to be much larger.
2. **Readiness before the countdown.** This draft lets governance set `retirementEpoch` when no recovery proof system is active, in which case the rekeyed state has the effect of a freeze until one is. The question is whether the ledger should refuse to set `retirementEpoch` until a proof system is active, leaving the Emergency Rekey as the only route to a freeze.
3. **Coverage of derivation schemes.** The aim is to preserve recovery wherever a proof can exist. The recovery-proof CIP needs a complete list of the derivation schemes in use on Cardano, including Byron-era schemes, hardware-wallet master key generation and passphrase wallets, and a decision for each on whether a proof is feasible.
4. **Keys with no seed phrase.** No recovery proof can exist for a key that was generated directly, and the ledger cannot identify such keys from a key hash. They stay locked in the rekeyed state unless their owners migrate first. The recovery-proof CIP needs to say which classes of output, if any, the ledger can identify as having no possible proof and so move to the escrow.
5. **Outputs locked by scripts and minting policies.** In the rekeyed state a key-hash condition in a native script is met by a recovery proof for that key hash. A Plutus script cannot be classified by signature algorithm, and a script that verifies an Ed25519 signature itself is not reached by the rekey. Script authors must migrate such contracts using post-quantum Plutus builtins. Native minting policies under legacy keys can mint and burn only with recovery proofs once rekeyed, and keeping a policy ID while moving it to PQ keys needs a mechanism of its own (#1371, section 2.6.1).
6. **Native assets in the Treasury.** This draft burns the native assets of classes with no possible proof, which removes them from the ledger permanently. The question is whether they should be transferred to the Treasury instead. The Treasury holds only lovelace today, and this CIP would have to specify how the Treasury holds and releases them. A candidate problem statement on a multi-asset treasury, numbered CPS-0023 in its pull request ([PR #1103][cps-0023-pr]) and not yet merged, covers that gap, and [CIP-0159][CIP-0159] describes some of the groundwork. If the assets go to the Treasury, this CIP should adopt whatever mechanism that work produces and should not define a second one. A further alternative is to return the assets to their minting policies where a policy permits. Burning raises a question of its own: the ledger would remove tokens without running their minting policies, and the ledger team should confirm that this is acceptable.
7. **Deposits held against legacy credentials.** Stake key, pool and DRep deposits held against legacy credentials need a rule for the rekeyed state.
8. **The parameters.** This draft makes every stage parameter security-relevant, so that the Constitutional Committee, DReps and SPOs must all agree to change them. The ledger team should confirm the group and its thresholds, that a parameter can be made unchangeable until Governance PQ Enabled, and that the limits on changing each epoch parameter can be enforced in the ratification rules.
9. **Order of the stages.** The stages are independent in this draft. In the interval before the stake cutover, votes are cast under accepted algorithms but the stake that weighs them can still be redelegated with legacy stake keys. The question is whether `retirementEpoch` should wait for the stake cutover, and whether the rotation deadline should come first. The Emergency Rekey should not wait, because it has to be available as early as possible.
10. **Algorithm of registered stake credentials.** This draft has the ledger record the algorithm of each key-hash stake credential from the witness of its registration. The ledger team should confirm that every registration is witnessed, and how stake credentials registered without a witness under earlier eras are treated.

## Path to Active

### Acceptance Criteria

- [ ] The credential CIP is merged with status Proposed, and its PQ Readiness hard fork is enacted on mainnet.
- [ ] The recovery-proof CIP, specifying a quantum-resistant recovery proof system, its verifier and the supported derivation schemes, is merged with status Proposed.
- [ ] The retirement hard fork is ratified and enacted on mainnet.
- [ ] At least one recovery proof system is active in `recoveryProofSystems` on mainnet.
- [ ] At least three widely used wallets offer recovery software that produces a recovery proof.

This CIP will become Active when the criteria above are met. Setting any of its stage parameters is a later decision of governance and is not a condition of this CIP becoming Active.

### Implementation Plan

This proposal requires one hard fork, which may be the PQ Readiness hard fork of the credential CIP or a later one. The rules activate afterwards from protocol parameters.

- [ ] Enlist core developers of the ledger for the rotation deadline, the stake cutover, the rule against new legacy outputs, the rekey rule, the recovery witness, the escrow and the parameter changes.
- [ ] Enlist each active node implementation team, so that these rules and recovery proof verification behave identically in every node.
- [ ] Enlist cryptographers, the authors of #1371 and the authors of the existing proof-of-seed implementations, for the recovery proof system, its on-chain verifier, and provers for each supported derivation scheme.
- [ ] Coordinate with the authors of CPS-0027 and of any Plutus builtin CIP on primitives the recovery verifier can share.
- [ ] Enlist wallet vendors for recovery software, for combined payment and stake migration, and for showing each deadline to users.
- [ ] Prepare a public notice campaign to run for the whole of each notice period with wallet vendors, exchanges, Intersect and community groups. It must tell every DRep, pool operator and committee member to rotate before the rotation deadline; every delegator that stake under a legacy stake key stops counting at the stake cutover and how to move it; and every holder to spend legacy outputs and withdraw legacy reward balances to a PQ address before the retirement epoch.

## References

- [CIP-0001: CIP Process][CIP-0001]
- [CPS-0027: Approaches to post-quantum signatures][CPS-0027]
- [CIP-0003: Wallet Key Generation][CIP-0003]
- [CIP-1852: HD Wallets for Cardano][CIP-1852]
- [CIP-1854: Multi-signatures HD Wallets][CIP-1854]
- [CIP-1694: A First Step Towards On-Chain Decentralized Governance][CIP-1694]
- [CIP-0159: Account Address Enhancement][CIP-0159]
- [PR #1103: CPS-0023? | Cardano Multi Asset Treasury (CMAT)][cps-0023-pr] (candidate CPS, open)
- Kaidalov, D., Liu, J., Diaz Vico, J., Badertscher, C., and Toledo, R. [Post-quantum migration: technical foundations and transition mechanisms][CIP-PR-1371]. Draft CIP, 2026.
- [ZKPoSP: zero-knowledge proof of seed possession][zkposp], and the related [CIP-0197 draft][cip197-draft].
- [NIST IR 8547: Transition to Post-Quantum Cryptography Standards][NIST-IR-8547]
- Office of the National Cyber Director, National Security Agency, and Cybersecurity and Infrastructure Security Agency. [Joint Statement on Recent Advances in Cryptographic and Cybersecurity Capabilities][us-joint-statement]. 2 December 2026.
- Cloudflare. [Cloudflare will be fully post-quantum in 2027][cloudflare-2027]. 3 December 2026.
- Lopp, J., Papathanasiou, C., Smith, I., Ross, J., Vaile, S., and Dallaire-Demers, P.-L. [BIP-361: Post Quantum Migration and Legacy Signature Sunset][BIP-361]. Bitcoin Improvement Proposal, 2026.
- Buterin, V. [How to hard-fork to save most users' funds in a quantum emergency][buterin-quantum]. Ethereum Research, 9 March 2024.
- Hoskinson, C. [Midnight and Cardano's Response to the NSA Announcement][hoskinson-nsa]. YouTube livestream, 2 December 2026.
- Hoskinson, C. [proof-zk-recovery: zero-knowledge wallet recovery on Cardano][proof-zk-recovery]. GitHub repository, 2026.
- Anastasia Labs. [proof-tool][proof-tool]. GitHub repository, 2026.
- DiSarro, P. [Post on recovery proofs for addresses that do not migrate][disarro-recovery]. X, 6 December 2026.
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. Post-Quantum Credential Migration (draft CIP).
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. Unclaimed Property for Unrecovered Legacy Value (draft CIP).

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[CIP-0001]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0001
[CPS-0027]: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0027
[CIP-0003]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0003
[CIP-1854]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-1854
[hoskinson-nsa]: https://www.youtube.com/watch?v=qXiUB42jSjY
[buterin-quantum]: https://ethresear.ch/t/how-to-hard-fork-to-save-most-users-funds-in-a-quantum-emergency/18901
[CIP-1852]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-1852
[CIP-1694]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-1694
[CIP-0159]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0159
[CIP-PR-1371]: https://github.com/cardano-foundation/CIPs/pull/1371
[zkposp]: https://eprint.iacr.org/2026/1508
[cip197-draft]: https://github.com/cardano-foundation/CIPs/pull/1242
[proof-zk-recovery]: https://github.com/CharlesHoskinson/proof-zk-recovery
[proof-tool]: https://github.com/Anastasia-Labs/proof-tool
[disarro-recovery]: https://x.com/phil_uplc/status/2129369775281209651
[cps-0023-pr]: https://github.com/cardano-foundation/CIPs/pull/1103
[NIST-IR-8547]: https://nvlpubs.nist.gov/nistpubs/ir/2024/NIST.IR.8547.ipd.pdf
[us-joint-statement]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662453/joint-statement-from-oncd-nsa-and-cisa-on-recent-advances-in-cryptographic-and/
[cloudflare-2027]: https://blog.cloudflare.com/project-quantum-leap/
[BIP-361]: https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki
