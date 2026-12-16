---
CIP: "?"
Title: Unclaimed Property for Unrecovered Legacy Value
Category: Ledger
Status: Proposed
Authors:
    - Adam P. Rusch <adam.rusch@intersectmbo.org>
    - Ryan Wiley <rian222@gmail.com>
    - Samuel Leathers <sam@nixedge.com>
    - Adam Dean <adam@crypto2099.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1348
Created: 2026-12-06
License: CC-BY-4.0
---

## Abstract

The Legacy Signature Retirement CIP (the retirement CIP) leaves value that was never migrated in place, in a rekeyed state, where only an owner who proves knowledge of the wallet's seed phrase can move it. It sets no end to that state. Some of that value will never be recovered, and the ledger would carry it for good.

This CIP specifies Unclaimed Property, a rule that a future hard fork may adopt to end that state. During a period fixed in advance, storage rent reduces the remaining legacy value linearly, and owners can still recover what is left with a recovery proof. At the close of the period, what has not been recovered moves to the legacy escrow, which releases it to the reserves over five years. The period cannot begin sooner than five years after the migration window closes, and its start must be announced at least one year ahead, so that every owner has final notice.

This CIP does not activate the rule and does not authorize any hard fork. The authors regard it as later work: it cannot take effect sooner than five years after Rekeyed Recovery begins, and its transfer of native assets to the Treasury depends on a multi-asset treasury that does not yet exist (see Open Questions).

## Motivation: Why is this CIP necessary?

### The decision that is left open

The retirement CIP describes three things a ledger can do with coins whose owners did not move them before the old keys fail: lock them and leave a way back for the owner, leave them for whoever breaks the keys, or reclaim them for the community by rules set in advance. It takes the first and is written to prevent the second. This CIP specifies the third:

- **Reclaim the coins for the community, by rules set in advance.** After notice and a defined period, coins left behind return to the reserves, as unclaimed property passes into public custody in law.

Some value will never be recovered. Keys are lost, owners die without passing them on, and keys with no seed phrase have no proof. Under Rekeyed Recovery alone that value stays in the ledger for good, as state that every node carries and as supply that no one can use. The community may decide at some point that the ledger should no longer bear the cost of holding it. If it does, every owner of legacy value needs sufficient final notice before any of that value is reduced.

Defining the design now answers an objection to an open-ended lock, which is that a rule for ending it would otherwise be written later, under pressure, by whoever then holds the votes.

### Relationship to the retirement CIP

This CIP depends on the retirement CIP and changes nothing in it. The retirement CIP can be accepted, implemented and completed without this one. Its hard fork does not carry the rules in this document, and until a later hard fork adopts them they are not part of the ledger.

The retirement CIP commits that no rule which reduces or removes recoverable legacy value takes effect sooner than five years after its Rekeyed Recovery stage begins. The conditions in this CIP keep that commitment and add to it.

### Prior work

**Storage rent.** The concept and the term come from Ergo ([Chepurnoy, Kharin and Meshkov][ergo-fees]). The Rationale describes what this CIP takes from Ergo and where it differs.

**Unclaimed property law.** The name and the idea of a public custodian for dormant property come from unclaimed property law (see the Rationale).

## Specification

The key words "must", "must not", "should", and "may" in this document are to be interpreted as described in RFC 2119.

### Definitions

The terms legacy key-hash credential, legacy output, script-locked output, legacy reward balance, rekeyed state, recovery proof, legacy escrow and PQ address have the meanings given in the retirement CIP and in the Post-Quantum Credential Migration CIP (the credential CIP), on which the retirement CIP depends. `eR` is the retirement epoch, which is the first epoch of Rekeyed Recovery, and `escrowDurationEpochs` is its protocol parameter.

- **Unclaimed Property period.** The epochs in which storage rent accrues, from epoch `u` for `D` epochs.
- **Storage rent.** The part of a legacy balance that the ledger withholds when the balance is recovered during the period.

### Conditions on the hard fork

Under this CIP, storage rent reduces the value that remains in the rekeyed state, and what is not recovered returns to the reserves through the legacy escrow.

A hard fork that adopts this CIP sets the first epoch of the Unclaimed Property period, `u`, and its duration in epochs, `D`. It must meet all of the following:

- `u` is at least 365 epochs (about five years) after `eR`;
- `u` is at least 73 epochs (about one year) after the epoch in which the hard-fork initiation action is ratified;
- `D` is at least 73 epochs;
- `u` and `D` do not change once the period has begun, so that every recovery follows one published schedule.

These conditions are commitments of this CIP. The ledger cannot bind a future hard fork, so they hold for as long as the community honors them, and a CIP that supersedes this one could change them.

### Announcement and final notice

**Announcement.** The start of an Unclaimed Property period must be announced. The announcement is the ratification of the hard-fork initiation action that sets `u` and `D`. Ratification is a public event on chain, and from that epoch the schedule is fixed. An Unclaimed Property period must not begin without it.

**Final notice period.** The epochs between ratification and `u` are the final notice period, which the second condition above makes at least 73 epochs (about one year). During it no rent accrues, and an owner who recovers a legacy balance with a recovery proof receives it in full.

**Notice to owners.** The on-chain announcement does not reach an owner who is not watching the chain. Those who propose the hard fork should carry out a public notice campaign from ratification until the period closes. The campaign should tell every holder of legacy value the first epoch of the period, the rate of the rent, the epoch of the close and how to recover. Wallets and explorers should show the same information for any legacy address they display.

### Storage rent

The Unclaimed Property period consists of the epochs `e` with `u ≤ e < u + D`. For such an epoch let `k(e) = e − u`. Rent accrues linearly on every legacy output and every legacy reward balance. In epoch `e`, the rent on a balance of `v` lovelace is `floor(v × k(e) / D)`.

**Recovery during the period.** The rekeyed state continues, so a spend or withdrawal still requires a recovery proof. When a transaction in epoch `e` spends a legacy output that holds `v` lovelace, the output contributes `v` less the rent to the value the transaction consumes, and the rent moves to the legacy escrow. A withdrawal from a legacy reward account is treated in the same way. Native assets in the output are not subject to rent.

**No per-epoch accounting.** The ledger does no work on a rekeyed output until the output is spent or the period ends. No legacy output can be created once the retirement CIP's Retirement Countdown has begun, the value of a legacy output cannot change, and every output is charged from the same epoch at the same rate, so the rent is a function of the output's value and the epoch number.

**Who is not charged.** Rent applies only to legacy outputs and legacy reward balances. An output at a PQ address is not a legacy output, and this CIP does not apply to it.

### Close of the period

At the epoch boundary that begins epoch `u + D`:

- every remaining legacy output is removed from the UTxO set, its lovelace is moved to the legacy escrow, and its native assets are transferred to the Treasury;
- every remaining legacy reward balance is moved to the legacy escrow, and the reward accounts of legacy stake credentials are removed.

**Script-locked outputs.** Outputs whose payment credential is a script hash are not charged rent and are not removed in this draft (see Open Questions).

**Cost of the close.** The close visits every remaining legacy output once. Implementations may compute it incrementally during the final epoch of the period, as the ledger already does for the reward calculation, provided the result is identical to applying the rule at the boundary.

### Legacy escrow

The legacy escrow is the ledger pot that the retirement CIP defines. This CIP adds two inflows and resets its end epoch.

**Inflows.** The escrow receives the rent on each recovery during the period and all remaining legacy value at the close.

**Release.** When the Unclaimed Property period begins, the end epoch of the escrow, `eEnd`, is reset to `u + D + escrowDurationEpochs`. The release rule of the retirement CIP then applies unchanged: between inflows the installments are equal, each inflow is spread over the epochs that remain, and the escrow is empty after `eEnd`.

**Accounting identity.** Total lovelace is conserved. The sum of the UTxO set, reward balances, deposits, fees, the Treasury, the reserves and the legacy escrow is unchanged by any recovery during the period, by the close and by any release.

### Protocol parameters

This CIP adds no protocol parameters. The start and duration of an Unclaimed Property period are set by the hard fork that adopts it.

### Example (informative)

A future hard fork adopts this CIP with `D` set to 73 epochs. A legacy output holds 1,000 ada when the period begins. If the owner recovers it 20 epochs into the period, the rent is about 274 ada, which moves to the legacy escrow, and the owner receives about 726 ada, less fees, at a PQ address. If the owner never returns, the full 1,000 ada moves to the escrow when the period closes.

### Versioning

Any change to the rent rule, the conditions on the hard fork, the close of the period or the treatment of native assets requires a CIP that supersedes this one.

## Rationale: How does this CIP achieve its goals?

### Why a separate CIP and a future hard fork

This CIP does not decide that unrecovered value returns to the reserves. It specifies the mechanism, so that the decision can be taken later without a new design, and it sets conditions on the decision: the period cannot begin sooner than five years after the window closes, it needs a hard fork, it gives at least one further year of notice, and it runs for at least one year, during which owners can still recover what remains. Most value that has not moved after a migration window and five further years is unlikely ever to move.

A hard fork is required, and not a governance action built into the ledger now, for two reasons. The rent rules are then absent from the ledger until the community adopts them, so no rent rule hangs over holders in the meantime. And a hard fork needs the Constitutional Committee, DReps and SPOs to ratify it and node operators to upgrade, which is the widest consent the network can give.

The rule is specified apart from the retirement CIP because the two can be judged separately. A reader may accept the retirement and reject the rent, and the retirement does not wait on that argument.

### Why the period must be announced

The community may adopt this rule to relieve the ledger of the cost of holding unrecovered value, which every node otherwise carries for good. That is a benefit to the network and a loss to any owner who has not yet returned. An owner who has kept a seed phrase and done nothing for years has relied on the retirement CIP, which sets no end to recovery. Such an owner must be told that an end has been set, and given time to act on it. The announcement is therefore a condition of the period and not a courtesy: the schedule is fixed on chain at ratification, at least one year passes in which nothing is charged, and the rent then gives a further year or more in which part of the balance can still be recovered.

### Why storage rent

The concept and the term come from Ergo, whose protocol has included storage rent since its mainnet launched in 2019; the first charges became possible in July 2023, four years after launch. On Ergo, an output (a "box") that has not moved for about four years can be charged a fee proportional to its size in bytes by the miner who includes the charge in a block, and a box too small to pay the fee is collected in full. Ergo's designers introduced the mechanism so that long-term occupation of blockchain state pays for itself ([Chepurnoy, Kharin and Meshkov][ergo-fees]), and [Ergo's documentation][ergo-rent] also presents it as a way to keep coins circulating rather than lying idle. This CIP takes from Ergo the principle that holding value on chain carries a continuing cost the ledger may charge for, and adapts it in three ways. Rent applies only to value left under retired algorithms, and only if a future hard fork adopts this CIP, not to every idle output. It is proportional to value rather than size. And it is paid, through the legacy escrow, into the reserves rather than to block producers, so the value funds staking rewards for all participants.

Rent returns value gradually. An owner who comes back partway through the period recovers part of the balance, where a single cutoff date would return everything or nothing. It requires no judgment about which coins are lost and which are merely dormant, because one rule applies to all.

### Why linear rent, paid entirely to reserves

Linear rent removes the same amount from each balance in each epoch and reaches zero at the end of the period. Holders can read their remaining balance from a calendar. A geometric rule (a fixed fraction of the remaining balance each epoch) is slightly simpler to state but never reaches zero, which would leave a large balance to forfeit at once when the period closes.

All rent goes to the legacy escrow and then to the reserves. Returning a part of it to the originating legacy address would leave that part under the same retired key and would add a parameter for no benefit.

### Why rent is computed when an output is spent

Rent that accrues on each output every epoch, with running totals, is too complicated for the ledger to track. It would need a recorded starting value for every legacy output and an update at every epoch boundary.

The Unclaimed Property design avoids this. The set of legacy outputs is fixed from the start of the retirement CIP's Retirement Countdown, no legacy output can gain value afterwards, and every output is charged from the same epoch at the same rate. The rent on an output is therefore a function of its value and the epoch number, and the ledger computes it only when the output is spent. Computing a charge at the moment of use, from a recorded value and the time elapsed, is the method Ethereum's withdrawn storage rent proposal specified for accounts ([EIP-1682][EIP-1682]). The remaining cost is one pass over the legacy outputs that are left when the period closes.

The alternative is to sweep legacy outputs into reward accounts when the period begins. Charging rent in place avoids that sweep, and with it the transfer of control from payment key to stake key, the creation of reward accounts for unregistered stake keys, and the need for a separate rule for addresses that have no stake credential.

### Why the value passes through the escrow

Each epoch's staking rewards are drawn as a fixed fraction of the reserves. Adding a large amount to the reserves at one boundary would raise rewards abruptly and then let them decay. The escrow of the retirement CIP already releases value in installments over five years, and this CIP uses it for the same reason. Its end epoch is reset once, when the period begins, so the return to the reserves completes without any later decision.

### The term "unclaimed property"

The name is borrowed from unclaimed property law, under which dormant property is transferred to a public custodian from which the owner can claim it (for example, the Revised Uniform Unclaimed Property Act, Uniform Law Commission, 2016). The analogy is partial. Under this CIP the period is fixed, storage rent reduces the balance during it, and the remainder returns to the reserves.

### Alternatives considered

- **Storage rent from the end of the Retirement Countdown.** This would replace Rekeyed Recovery with a forced migration into reward accounts, one year of rent, and return to the reserves. Rent that begins so soon takes value from owners who have done nothing wrong, however long the notice. This CIP defers the rent by at least five years and leaves it to a hard fork.
- **Rent accrued on each legacy output every epoch.** As discussed above, rejected because of the state and accounting it requires of the ledger.
- **A single cutoff date.** Rejected because an owner who returns a day late loses everything, where rent returns part of the balance.
- **Leaving unrecovered value locked for good.** This is what happens if this CIP is never adopted. It is a valid outcome, and this CIP does not argue against it.

### Backward compatibility

Until a hard fork adopts it, this CIP changes nothing. If adopted, it reduces and then removes legacy value that has not been recovered. The schedule is announced on chain at least one year ahead, and no rent accrues during that final notice period. Outputs at PQ addresses are not affected.

### Open Questions

1. **Rent in the transaction balance.** Under this CIP a legacy output contributes less than its face value to the transaction that spends it. The ledger team should confirm that this change to the value-preservation rule is acceptable, and how it interacts with fees and minimum ada when the output also carries native assets.
2. **Cost of the close.** The close of an Unclaimed Property period visits every remaining legacy output. The ledger team should confirm whether it can be computed within one epoch or must be staged over several.
3. **Outputs locked by scripts.** This draft charges no rent on script-locked outputs and does not remove them at the close of an Unclaimed Property period. The retirement CIP does not treat script-locked outputs as legacy outputs, and neither does this CIP.
4. **Deposits held against legacy credentials.** Stake key, pool and DRep deposits held against legacy credentials need a rule for the close of an Unclaimed Property period.
5. **Native assets in the Treasury.** This draft transfers the native assets of unrecovered outputs to the Treasury. The retirement CIP burns the native assets of classes with no possible proof and asks whether they should go to the Treasury instead. The two CIPs should settle on one treatment and one mechanism.
6. **Native scripts whose time limit has passed.** An output locked by a native script that had to be spent before a slot now in the past can never be spent. It is a script-locked output, so this draft charges it no rent and does not remove it at the close, and the ledger cannot identify it, because an output records only the hash of the script. The question is whether a transaction that presents such a script, and so shows that it can no longer be satisfied, should be able to move the lovelace of its outputs to the legacy escrow. The amount is small. A scan by the authors of the 172,051 native scripts that had been revealed on chain at epoch 672 (6 December 2026), using the Koios API, found 16 such outputs holding about 84 ada in total. That figure is a lower bound, because a script that has never been revealed on chain cannot be examined.

## Path to Active

### Acceptance Criteria

- [ ] The retirement CIP is Active and Rekeyed Recovery has begun on mainnet.
- [ ] The ledger team confirms the change to the value-preservation rule and the cost of the close.
- [ ] A hard-fork initiation action that sets `u` and `D` within the conditions of this CIP is ratified and enacted on mainnet.

This CIP will become Active when the Unclaimed Property period begins.

### Implementation Plan

- [ ] Enlist core developers of the ledger for the rent rule, the close of the period and the escrow reset.
- [ ] Enlist each active node implementation team, so that the rent rule behaves identically in every node.
- [ ] Enlist wallet vendors, so that recovery software shows the rent and the remaining balance before the owner signs.
- [ ] Run the public notice campaign from the ratification of the hard fork until the period closes, as the Specification describes.

## References

- [CIP-0001: CIP Process][CIP-0001]
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. Legacy Signature Retirement (draft CIP).
- Rusch, A. P., Wiley, R., Leathers, S., and Dean, A. Post-Quantum Credential Migration (draft CIP).
- Lange, F. J., and Swende, M. H. [EIP-1682: Storage Rent][EIP-1682]. Ethereum Improvement Proposal, 2018 (withdrawn).
- Chepurnoy, A., Kharin, V., and Meshkov, D. [A Systematic Approach To Cryptocurrency Fees][ergo-fees]. Bitcoin Workshop, Financial Cryptography 2018. IACR ePrint 2018/078.
- [Ergo documentation: Demurrage (storage rent)][ergo-rent]
- Uniform Law Commission. Revised Uniform Unclaimed Property Act. 2016.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[CIP-0001]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0001
[ergo-fees]: https://eprint.iacr.org/2018/078
[EIP-1682]: https://eips.ethereum.org/EIPS/eip-1682
[ergo-rent]: https://docs.ergoplatform.com/mining/rent/
