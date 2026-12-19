---
CIP: "?"
Title: Native Asset Black Hole
Category: Ledger
Status: Proposed
Authors:
    - Adam Dean <adam@crypto2099.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1374
    - Closed CPS (Properly burning NFTs / tokens): https://github.com/cardano-foundation/CIPs/pull/392
Created: 2026-12-16
License: CC-BY-4.0
---

## Abstract

Since the Mary Era, every native asset on Cardano has lived in a transaction
output that must also hold a minimum amount of ada (minUTxO). A holder can burn
an unwanted token only if its minting policy allows; otherwise the token keeps
ada locked in whatever output carries it. This CIP adds a transaction body field
through which a holder "relinquishes" native assets without any minting policy,
address, or issuer.

## Motivation: Why is this CIP necessary?

The ledger requires every transaction output to hold a minimum amount of ada
that grows with the size of the output. This minimum protects the UTxO set
from being filled with tokens at little or no cost.

However, the minimum leaves holders no way out of a token they no longer want.
Today a holder can:

* burn the token, but only through its minting policy, which may refuse: a
  time-locked native script refuses every mint and burn after its deadline, and
  a policy that requires the issuer's signature refuses the holder;
* send the token to another wallet, which moves the problem and the ada with it;
* move every unwanted token into one output, which frees the other outputs'
  minimum ada but still pays for every token entry and keeps the tokens in the
  UTxO set; or
* send the token to an output that nobody can spend, a "burn address", which
  keeps the token and its ada in the UTxO set forever. [PR #392] rejected a
  "zero address" in part because such addresses "can be used as a reference
  input which could cause unexpected issues for somebody who thinks a token was
  burned".

The closed problem statement in [PR #392] put it this way in 2022: "Neither of
those methods actually releases underlying 'locked' minUTxO ADA." A fix
"requires ledger changes first", and this CIP is that ledger change.

### Example 1: Unwanted Airdrops

Anyone can send tokens to any address, and the sender pays the minimum ada. The
recipient holds that ada but cannot spend it without carrying the token along or
passing it on. Scam tokens that imitate real projects or link to phishing sites
arrive this way.

### Example 2: Spent Utility Tokens

Event tickets, proof-of-attendance tokens, redeemed vouchers, and game items
often lose their purpose after a date. When their policy is a time-locked native
script, nobody can burn them after the deadline, not even the issuer.

### Example 3: Abandoned Projects

When a project shuts down, its tokens stay in holders' wallets, and the issuer
may have lost its policy keys. A holder can at best consolidate hundreds of
worthless tokens into one output and keep paying the minimum ada for every
entry.

### Example 4: The UTxO Set

Every token entry in an unspent output is state that every node keeps, whether
the token sits in a wallet or at a burn address. Relinquishing removes the
entry entirely from the UTxO set.

### Example 5: Tainted Dust

A thief can send small amounts of stolen funds, or tokens tied to a theft,
to many unrelated addresses. This "dusting" aims to taint those addresses
so that exchanges and screening services flag or freeze them. On Cardano the
dust arrives as a separate UTxO, which the holder can leave unspent, but it
stays at their address and a wallet may later spend it together with clean
funds.

With this CIP, the holder can spend that UTxO on its own, relinquish every
token it holds, and donate the remaining ada to the Treasury. The transaction
has no outputs, so the chain shows that the holder kept nothing from it. At
current protocol parameters the UTxO always carries enough ada to pay for its
own removal.

### The Scale of the Problem

A mainnet cardano-db-sync database at the end of epoch 673 (block 14333709,
2026-12-15 21:44:47 UTC) gives the following figures. "Method for the Mainnet
Figures" in the Appendices describes the method and its limits.

| Measure                                                                          | Value                                           |
|----------------------------------------------------------------------------------|-------------------------------------------------|
| Unspent outputs                                                                  | 10,748,337                                      |
| Unspent outputs carrying at least one native asset                               | 4,260,069 (39.6 percent)                        |
| ada held in those outputs                                                        | 2,127,373,905                                   |
| Outputs carrying native assets with 10 ada or less                               | 4,083,329 (95.8 percent), holding 8,073,294 ada |
| Median ada in an output carrying native assets                                   | 1.5                                             |
| Outputs carrying native assets at a key credential                               | 3,280,203                                       |
| Key-credential outputs holding 2 ada or less                                     | 2,319,128 (70.7 percent), holding 3,249,762 ada |
| Key-credential outputs holding no more than the estimated minimum                | 1,318,209 (40.2 percent)                        |
| Estimated minimum ada, summed over key-credential outputs carrying native assets | about 5.62 million ada                          |
| Distinct assets ever minted                                                      | 11,217,626                                      |
| Assets burned to a net quantity of 0 (zero)                                      | 850,431                                         |
| Distinct policy IDs                                                              | 233,951                                         |


## Specification

This CIP adds one optional field, the relinquish field, to the transaction body
and the sub-transaction body. It defines the encoding, the ledger and formal
specification rules, the Plutus script context, and what wallets, hardware
wallets, and indexers do with the field. Every change is written against the
Dijkstra era.

`Version: 1`

The key words **MUST**, **MUST NOT**, **REQUIRED**, **SHALL**, **SHALL NOT**,
**SHOULD**, **SHOULD NOT**, **RECOMMENDED**, **NOT RECOMMENDED**, **MAY**, and
**OPTIONAL** in this document are to be interpreted as described in BCP 14
([RFC 2119], [RFC 8174]) when, and only when, they appear in all capitals, as
shown here.

### Terminology

* **Relinquish**: to remove native assets from the ledger through the relinquish
  field. The ledger rules in this specification use no other name for the
  operation.
* **Burn**: a negative quantity in the `mint` field, approved by the minting
  policy of the token. This CIP does not change burning.
* **Black hole**: the name wallets give the feature in their user interface. It
  is not an address, a credential, or any other on-chain object.
* **Native asset** (or asset): a pair of a policy ID and an asset name. Its
  units are called tokens.
* **Body**: a top-level transaction body or a sub-transaction body, as defined
  by [CIP-118][CIP-0118].
* **Batch**: a top-level transaction together with its sub-transactions.
* **Euler language**: the Plutus ledger language introduced with the Euler era,
  referred to here as Plutus V5 ([PR #1061 review][PR 1061 Euler]).

> **Note:** This CIP hopes to be incorporated in the Euler era. If it is not,
> references to the Euler era or Plutus V5 should be assumed to reference the
> next hard fork and Plutus language iteration.

### Type of Change

The relinquish field changes the ledger rules, so it requires a hard fork
([CIP-84][CIP-0084]). It also changes the interface between the ledger and
Plutus scripts, a change that [CIP-35][CIP-0035] lists as "Changing the
interface between the ledger and the interpreter" and that requires a new Plutus
ledger language (LL).

### Transaction Body Field

| Key | Name                | Type            | Required | Notes                                                    |
|-----|---------------------|-----------------|----------|----------------------------------------------------------|
| 28  | Relinquished Assets | Multi-asset map | No       | Allowed in transaction bodies and sub-transaction bodies |

#### 28: Relinquished Assets

***Type: Multi-asset Map | Required: No***

The native assets that the body removes from the ledger, as a map from policy ID
to a map from asset name to a positive quantity.

The CDDL below adds the field to both body maps of the [Dijkstra CDDL] at
cardano-ledger commit `c632bd2`. Every other rule is unchanged from that file,
including `multiasset`, `positive_coin`, and `max_word64`.

```cddl
transaction_body =
  {   0  : set<transaction_input>
  ,   1  : [* transaction_output]
  ,   2  : coin                               ; fee
  , ? 3  : slot                               ; time to live
  , ? 4  : certificates
  , ? 5  : withdrawals
  , ? 7  : auxiliary_data_hash
  , ? 8  : slot                               ; validity interval start
  , ? 9  : mint
  , ? 11 : script_data_hash
  , ? 13 : nonempty_set<transaction_input>    ; collateral
  , ? 14 : guards                             ; guards (replaces required_signers)
  , ? 15 : network_id
  , ? 16 : transaction_output                 ; collateral return
  , ? 17 : coin                               ; total collateral
  , ? 18 : nonempty_set<transaction_input>    ; reference inputs
  , ? 19 : voting_procedures
  , ? 20 : proposal_procedures
  , ? 21 : coin                               ; current treasury value
  , ? 22 : positive_coin                      ; donation
  , ? 23 : sub_transactions                   ; sub-transactions (NEW)
  , ? 24 : required_top_level_guards          ; required top-level guards
  , ? 25 : direct_deposits                    ; direct deposits
  , ? 26 : account_balance_intervals          ; account balance intervals
  , ? 27 : starting_account_balance_intervals ; starting account balance intervals
  , ? 28 : relinquished_assets                ; relinquished assets (this CIP)
  }

sub_transaction_body =
  {   0  : set<transaction_input>
  ,   1  : [* transaction_output]
  , ? 3  : slot
  , ? 4  : certificates
  , ? 5  : withdrawals
  , ? 7  : auxiliary_data_hash
  , ? 8  : slot
  , ? 9  : mint
  , ? 11 : script_data_hash
  , ? 14 : guards
  , ? 15 : network_id
  , ? 18 : nonempty_set<transaction_input>
  , ? 19 : voting_procedures
  , ? 20 : proposal_procedures
  , ? 21 : coin
  , ? 22 : positive_coin
  , ? 24 : required_top_level_guards
  , ? 25 : direct_deposits
  , ? 26 : account_balance_intervals
  , ? 28 : relinquished_assets                ; relinquished assets (this CIP)
  }

relinquished_assets = multiasset<positive_coin>
```

Key `28` is a placeholder. It is the next key free in both maps currently,
and [PR #1344] also claims it (see Related Work). The ledger maintainers assign
the final key.

The following rules apply to the field:

* The map **MUST NOT** be empty and **MUST NOT** map a policy ID to an empty
  map. Decoders **MUST** reject either, as the Dijkstra decoder rejects an empty
  `mint` field ([Dijkstra mint decoder]).
* Every quantity **MUST** be a `positive_coin`, from 1 (one) to `max_word64`,
  the type that outputs use for native assets, so one entry can relinquish the
  whole content of any output. A body **MUST NOT** relinquish a zero or negative
  quantity, because a negative entry would create tokens without their policy.
* The map **MUST NOT** contain a duplicate policy ID, or a duplicate asset name
  under one policy ID, and decoders **MUST** reject a duplicate key.
* The field **MUST NOT** name ada; a multi-asset map has no entry for it.
* Decoders for eras before Euler reject the key as unknown, as the Dijkstra
  decoder does for every key it does not define ([Dijkstra unknown key]).

**Example:** relinquishing 1000000 (one million) $HOSKY.

```cbor
{
  28: {
    h'a0028f350aaabe0545fdcb56b039bfb08e4bb4d8c4d7c3c7d481c235': {
      h'484f534b59': 1000000
    }
  }
}
```

### Ledger Rules

#### Value Preservation

For each body `b`, let `relinquished(b)` be the value of its relinquish field,
or zero when the field is absent. A phase-2-valid batch **MUST** satisfy:

```text
consumed(batch) = produced(batch) + sum of relinquished(b) over every body b
```

`consumed(batch)` and `produced(batch)` are the Dijkstra values. Implementations
fold the relinquished term into the per-body produced value:
`localProducedValue` in cardano-ledger ([Dijkstra produced value]), and
`producedTx` in the formal specification (see Formal Specification Changes).

The relinquished value holds no ada, and no `mint` field of the batch can supply
the same policy (see Interaction With Mint), so relinquished tokens can only
come from spent inputs. Value preservation is batch-wide, as in Dijkstra
([CIP-118][CIP-0118], "Changes to Transaction Validity", item 7), so a body
**MAY** relinquish tokens from an input that another body of the batch spends.
The tokens leave the ledger because their inputs are removed and no output
receives them; the UTxO state update is unchanged.

#### No Script or Witness

The relinquish field **MUST NOT** add any script to the scripts that a
transaction needs. The ledger needs a minting policy for every policy ID in the
`mint` field ([Alonzo minting scripts needed]) and none for the relinquish
field; authority comes from spending the inputs. A script supplied only for a
relinquished policy ID is therefore extraneous, and the existing check rejects
it with `ExtraneousScriptWitnessesUTXOW` ([Babbage extraneous scripts], applied
batch-wide by [Dijkstra extraneous scripts]).

#### Interaction With Mint

A policy ID **MUST NOT** appear both in the relinquish field of any body of a
batch and in the `mint` field of any body of the same batch, whatever the sign
of the minted quantity. A batch **MAY** relinquish tokens of one policy while it
mints or burns tokens of other policies.

The rule is batch-wide because Dijkstra balances value across the whole batch:
without it, tokens minted in one body could pay for a relinquishment in another,
recording a mint and a relinquishment of tokens that never reached an output.
With it, a minting policy never runs with the minting purpose in a batch that
relinquishes its tokens. It works on policy IDs rather than assets so that
wallets and indexers check one condition per policy, and because the formal
specification's token algebra exposes `policies` but no set of assets
([Spec token algebra]).

#### Relinquish Bound

For every asset, its relinquished quantity summed over every body of a batch
**MUST NOT** exceed its quantity in the spending inputs of the batch. The
spending inputs are those of every body, taken as one set and resolved against
the UTxO at the start of the batch. The ledger **MUST** check the bound whatever
the validity tag of the batch. The bound guarantees only that a field never
names tokens or quantities absent from that UTxO (see Invalid Batches).

Dijkstra already requires every spending input of every body to be in the UTxO
at the start of the batch ([Dijkstra batch inputs], [Dijkstra all inputs];
[Spec SUBUTXO] and [Spec UTXO], premise (2)), so no body can spend an output
that another body of the batch creates, and no token can reach the bound by
chaining. Taking the inputs as one set counts each input once, whichever bodies
name it. That matters in a phase-2-invalid batch, in which the existing check
that bodies spend different inputs reads a UTxO that earlier bodies have not
updated ([Dijkstra sub-transaction inputs]; [Spec SUBUTXO] and [Spec UTXO],
premise (3)). For a phase-2-valid batch, whose bodies spend different inputs,
value preservation and Interaction With Mint already imply the bound.

#### Phase-2 Validity

The relinquish field **MUST** take effect only in a phase-2-valid batch. A
phase-2-invalid batch applies only its collateral, as in Dijkstra, and the
tokens it names stay where they are.

Dijkstra checks value preservation only for a phase-2-valid batch
([Dijkstra value check]; [Spec UTXO], item 7). The Relinquish Bound applies to
every batch, so the field of a phase-2-invalid batch names only tokens that its
spending inputs hold. Those inputs need not be ones the batch could spend, and
the field relinquishes nothing. Every consumer of the field **MUST** treat it as
void in a phase-2-invalid batch.

#### Sub-Transactions

A sub-transaction body **MAY** carry the field on the same terms as the
top-level body. The witnesses of a sub-transaction sign its own body, including
its relinquish field, and the witnesses of the top-level transaction sign the
top-level body, which contains every sub-transaction.

A sub-transaction that does not balance by itself already hands its surplus to
whoever completes the batch ([CIP-118][CIP-0118], "New functionality", item 2);
the field adds a destination for that surplus, but no new authority over it.

Because value preservation is batch-wide, a top-level body may relinquish the
surplus tokens of a sub-transaction, and a sub-transaction may relinquish tokens
that the top-level transaction spends.

#### Predicate Failures

| Failure                                              | Rule                          | Raised when                                                                                                                                                                                  |
|------------------------------------------------------|-------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `RelinquishedPolicyMinted` (new)                     | UTXO                          | A policy ID appears in a relinquish field and in a `mint` field of the same batch                                                                                                            |
| `RelinquishedExceedsSpentInputs` (new)               | UTXO                          | For some asset, the relinquished quantity summed over every body exceeds its quantity in the spending inputs of the batch, whatever the validity tag                                         |
| `ValueNotConservedUTxO` (existing)                   | UTXO                          | A phase-2-valid batch fails value preservation with the relinquished value included                                                                                                          |
| `RelinquishedAssetsNotSupported` (new context error) | UTXOS, inside `CollectErrors` | A Plutus V1 to V4 script would run in a body that carries the field; for a top-level Plutus V4 guard and a sub-transaction that carries the field, it arrives wrapped in `SubTxContextError` |

The new names are placeholders for the ledger maintainers. A context error
rejects the batch with `CollectErrors` before any script runs, whatever its
validity tag, and no collateral is collected ([Babbage collect errors],
[Babbage collect errors invalid]). `ValueNotConservedInLegacyMode`
([Dijkstra value check]) cannot arise from the field, because rule 1 of Older
Languages keeps it out of a legacy top-level body.

### Formal Specification Changes

The formal specification of Dijkstra in formal-ledger-specifications, at commit
`26ceaf0`, **MUST** be changed as follows to define the relinquish field for
Euler. All links point at that commit.

1. **Transaction body.** Add a field `txRelinquished : Value` to the `TxBody`
   record at both transaction levels ([Spec TxBody]). Add a record
   `HasRelinquishedValue` with the accessor `RelinquishedOf`, modeled on
   `HasMintedValue` ([Spec HasMintedValue]), with instances for `TxBody` and
   `Tx` like those of `MintedValueOf` ([Spec HasMintedValue instances]).
2. **Produced value.** Add the relinquished value to `producedTx`
   ([Spec producedTx]), as shown below. `produced`, `producedBatch`, and
   `producedLegacy` build on it, so both balance equations of the UTXO rule
   include it ([Spec consumed and produced]).
3. **No ada.** Add the premise `coin (RelinquishedOf txSub) ≡ 0` to the SUBUTXO
   rule, beside `coin (MintedValueOf txSub) ≡ 0` ([Spec SUBUTXO]). Add the
   premise `coin (RelinquishedOf txTop) ≡ 0` to the UTXO rule, beside
   `coin (MintedValueOf txTop) ≡ 0` ([Spec UTXO]).
4. **No overlap with mint.** Add a premise to the UTXO rule: for every pair of
   bodies `b` and `b'` drawn from the top-level transaction and the elements of
   `SubTransactionsOf txTop`,
   `policies (MintedValueOf b) ∩ policies (RelinquishedOf b') ≡ ∅`.
5. **Relinquish bound.** Add `allRelinquished : TopLevelTx → Value`, the sum of
   `RelinquishedOf` over the top-level transaction and its sub-transactions,
   modeled on `allMintedCoin` ([Spec allMintedCoin]). Add the premise
   `allRelinquished txTop ≤ᵗ balance (UTxOOf Γ ∣ allSpendInputs txTop)` to the
   UTXO rule, outside the premises guarded by `IsValidFlagOf txTop ≡ true`, so
   that it holds under `LEDGER-V` and `LEDGER-I` alike ([Spec LEDGER rules]). In
   that rule `UTxOOf Γ` is the UTxO at the start of the batch, `allSpendInputs`
   is the union of the spending inputs of every body ([Spec allSpendInputs]),
   and `≤ᵗ` is the order of the token algebra ([Spec token algebra]).
6. **Script context.** Add a field `txRelinquished : Value` to the `TxInfo`
   record ([Spec TxInfo]), set from `RelinquishedOf tx` in both cases of
   `txInfo` ([Spec txInfo]). A top-level guard then sees every sub-transaction's
   field through `txInfoSubTxs`, which `txInfoForPurpose` fills for the guarding
   purpose ([Spec txInfoForPurpose]).
7. **Languages.** Add a type `UsesEulerFeatures`, with one constructor for a
   non-empty relinquish field, defined over `Tx ℓ` so that it covers
   sub-transactions (`UsesV4Features` covers only `TopLevelTx`,
   [Spec UsesV4Features]). In `allowedLanguagesLegacy` and `allowedLanguages`
   ([Spec allowed languages]), admit Plutus V1 to V4 only when the body does not
   use Euler features, and admit the Euler language where Plutus V4 is admitted
   now. Premise (1) of SUBUTXOW, which admits only Plutus V4
   ([Spec SUBUTXOW languages]), **MUST** also admit the Euler language; its
   `allowedLanguages` premise then keeps Plutus V4 out of a sub-transaction that
   uses Euler features.
8. **Guards.** Add a premise to both `UTXOW-normal` ([Spec UTXOW-normal]) and
   `UTXOW-legacy` ([Spec UTXOW-legacy]), since legacy mode also admits Plutus
   V4: when any body of the batch uses Euler features, no element of
   `credsNeeded utxo₀ txTop` with the guarding purpose resolves to a Plutus V4
   script.
9. **State update.** None: SUBUTXO and UTXO already remove spent inputs and add
   `outs`, and relinquished tokens are in neither the outputs nor the fees.
10. **Preservation of value.** `LEDGER-pov` ([Spec LEDGER-pov]), which states
    that a transition keeps the total of ada unchanged, continues to hold: by
    item 3, the coin projection of `producedTx`, and so of `producedBatch` and
    `producedLegacy`, is unchanged. Whatever lemma or hypothesis states a
    batch's coin balance **MUST** gain relinquish facts beside the minted ones.
    At `26ceaf0` these are the parameters `noMintTx` and `noMintSubTx` and the
    hypothesis `UTXOW-batch-balance-coin` ([Spec noMint parameters],
    [Spec batch balance coin]), which the open pull request
    [formal-ledger-specifications #1189][FLS PR 1189] replaces with proved
    lemmas.
11. **Changed invariant.** The quantity of every asset in the UTxO set no longer
    equals its net minted quantity (its mints minus its burns), but that
    quantity minus the total relinquished. Any property, test, or tool that
    relies on the old equality **MUST** be restated.

The change to `producedTx` in item 2:

```agda
producedTx : Tx ℓ → Value
producedTx tx = balance (outs tx)
                + inject (DonationsOf tx)
                + inject (getCoin (DirectDepositsOf tx))
                + inject (govProposalsDeposits pp (ListOfGovProposalsOf tx))
                + RelinquishedOf tx
```

### Plutus Script Context

#### Euler Language

The Euler language's `TxInfo` and `TopTxInfoSimplified` **MUST** be the Plutus
V4 types ([V4 TxInfo], [V4 TopTxInfoSimplified]) with the additions below. The
Plutus V4 types are unchanged. In `TxInfo`, the new field follows `txInfoMint`:

```haskell
  , txInfoMint :: V3.MintValue
  , txInfoRelinquished :: V2.Value -- added by this CIP
  , txInfoTxCerts :: [TxCert]
```

* `txInfoRelinquished` **MUST** hold the relinquish field of the body that the
  script belongs to, and **MUST** be empty when that body has none. It
  **MUST NOT** contain an entry for Lovelace, and every quantity in it **MUST**
  be positive.
* `TopTxInfoSimplified` **MUST** gain `ttisRelinquished :: V2.Value`, the sum of
  the relinquish fields of every body in the batch, beside `ttisMints` and
  `ttisBurns`. Each `TxInfo` in `topTxInfoSubTransactions` ([V4 TopTxInfo])
  carries its own `txInfoRelinquished`.
* The Plutus maintainers **MAY** give the field a dedicated type, as Plutus V3
  did with `MintValue` ([V3 MintValue]), provided it carries the same content.

> **Note:** An Euler-language script that accounts for where value goes has to
> count `txInfoRelinquished` or `ttisRelinquished`. Logic ported from Plutus V4
> that sums only outputs and burns misses relinquished tokens, though it usually
> fails closed.

#### Older Languages

A script **MUST NOT** run with a context that omits a field that changes the
meaning of the body it validates, the principle behind Conway's
`TreasuryDonationFieldNotSupported` for Plutus V1 and V2
([Conway donation guard]) and Dijkstra's guard for Plutus V1 to V3
([Dijkstra V1 to V3 guard]). Four rules apply it to the relinquish field.

1. A body that carries the relinquish field **MUST NOT** need a Plutus V1, V2,
   V3, or V4 script, and **MAY** need native scripts. In cardano-ledger,
   building the context of such a script fails with a new context error
   ([Dijkstra context errors]), so the batch is rejected with `CollectErrors`
   before any script runs, and no collateral is collected.
2. When any body of a batch carries the field, the top-level transaction
   **MUST NOT** need a Plutus V4 script with the guarding purpose. Such a script
   receives a `TopTxInfo` ([V4 TopTxInfo], [V4 ScriptInfo]) built from a Plutus
   V4 `TxInfo` of every sub-transaction ([Dijkstra guarding context]), which has
   no place for the field. In cardano-ledger this follows from rule 1: building
   the Plutus V4 context of a sub-transaction that carries the field fails,
   wrapped in `SubTxContextError`. A sub-transaction that requires a Plutus V4
   top-level guard ([CIP-118][CIP-0118], "Required Top Level Guards") therefore
   cannot join a batch that relinquishes tokens.
3. Legacy mode balances as before. A top-level transaction that runs Plutus V1
   to V3 scripts still balances by itself ([Dijkstra legacy mode],
   [Dijkstra value check]), rule 1 keeps the field out of its body, and its
   sub-transactions **MAY** carry the field. Tokens held at a Plutus V1 to V3
   script therefore take two transactions to relinquish: one to move them out,
   one to relinquish them.
4. Outside rule 2, a Plutus V4 script in a body without the field **MAY** run in
   a batch whose other bodies carry it. It sees only its own body
   ([CIP-118][CIP-0118], "New functionality", item 6), and Dijkstra already lets
   a body leave value to other bodies, so it never learns where tokens missing
   from its outputs went.

### Wallet Requirements

#### Black Hole Interface

This CIP defines no black hole address, credential, Bech32 prefix, URI, or other
identifier.

* A wallet that supports this CIP **SHOULD** offer a dedicated "black hole"
  interface in which the user selects native assets to relinquish. It **MUST**
  build the field only from that selection, and **MUST NOT** offer relinquishing
  through a send form, an address field, or an identifier of any kind.
* Before signing, it **MUST** show every asset with its policy ID, asset name,
  and quantity, and **SHOULD** show its [CIP-14][CIP-0014] fingerprint and any
  known name or image. It **MUST NOT** identify an asset by display name alone,
  because a spam token can copy the name of a valuable one.
* It **MUST** state that the tokens will be destroyed permanently and that
  nobody, including the issuer, can restore them, **SHOULD** show the ada
  returned, and **MUST** require a confirmation separate from the one for
  ordinary sending.
* It **MAY** offer to select many assets at once, such as every asset the user
  has marked as spam, provided the confirmation lists each one. It **MUST NOT**
  preselect an asset the user has not marked; a third party's spam flag is not
  the user's choice.
* Coin selection **MUST NOT** add a relinquish field, or add an asset to one,
  that the user did not choose.
* It **SHOULD** warn when the selection includes a [CIP-68][CIP-0068] reference
  NFT (asset name label 100 in [CIP-67][CIP-0067]), because relinquishing it
  removes the metadata of every user token that refers to it.
* A wallet **SHOULD** offer to remove a single UTxO entirely: spend only that
  UTxO, relinquish every token it holds, and donate the remaining ada after the
  fee. This flow **MUST NOT** add any other input, so the UTxO is never spent
  together with the holder's other funds.

> **Note:** When a specific UTxO is removed entirely via relinquishing tokens
> and donating remaining ada, that ada ends up in the Treasury. This CIP does
> not constitute or suggest legal advice and the author has no knowledge of
> how regulators or screening services will treat the transaction. Do your own
> research and use at your own risk.

#### Signing Transactions Built by Others

A dApp can ask a wallet to sign a transaction that carries the field, for
example through `api.signTx` in [CIP-30][CIP-0030], which "must request the
user's consent in an informative way for each and every API call".

* A wallet **MUST** show the relinquish field of each body (the top-level body
  and each sub-transaction) on its own, apart from the outputs and burns, and
  **MUST NOT** sign a transaction that carries the field without showing it.
* It **MUST** apply the display rules of the Black Hole Interface to every
  relinquished asset, and **SHOULD** warn that a relinquish field in a dApp
  request is unusual.
* A signer that does not support the field **MUST** reject a transaction that
  carries it rather than ignore the field, as libraries and devices that reject
  unknown body keys already do.

#### Hardware Wallets

This CIP calls for an amendment to [CIP-21][CIP-0021] that permits the
relinquish field under the following rules.

* The field **MUST** be canonically sorted, as CIP-21 requires for `mint` and
  output values, and **MUST NOT** contain a duplicate policy ID or asset name.
* The number of policy IDs in the field, and of asset names under one policy ID,
  **MUST NOT** exceed 65535, as for `mint`.
* Every quantity **MUST** fit in `uint64`, the CIP-21 limit for unsigned
  integers.
* A transaction that carries a pool registration certificate **MUST NOT** carry
  the field, as CIP-21 already rules for `mint` and the donation.
* In every signing mode that allows the field, a device **MUST** display every
  relinquished asset of every body and **MUST NOT** hide the field. A device
  that cannot display the field **MUST** refuse to sign.

### Indexer and Supply Accounting

* Indexers **MUST** record a relinquishment only for a phase-2-valid batch (see
  Phase-2 Validity).
* Indexers **MUST** record each relinquishment as an event of its own, with the
  transaction, the body, the policy ID, the asset name, and the quantity, and
  **MUST NOT** record it as a negative mint.
* The total supply of an asset **MUST** be computed as minted, minus burned,
  minus relinquished. Indexers **SHOULD** expose the three totals separately.
* Holder balances and asset histories **MUST** treat relinquished tokens as
  tokens that left with a spent input.
* Explorers **MUST** show the relinquish field of a phase-2-invalid batch as not
  applied.

cardano-db-sync records each mint and burn as a row with a signed quantity
([db-sync ma_tx_mint]), and Koios ([Koios supply]) and Blockfrost
([Blockfrost supply]) sum those rows for an asset's supply. db-sync writes mint
rows only for valid transactions ([db-sync invalid branch],
[db-sync mint insert]) but writes every transaction's Treasury donation
([db-sync donation insert]). A record of relinquishments **MUST** follow the
mint pattern, not the donation pattern.

### Token Metadata

* [CIP-25][CIP-0025] takes metadata updates only from mint transactions with a
  positive amount, and "excludes burning transactions explicitly". Relinquishing
  touches no `mint` field, so it never updates or removes CIP-25 metadata, and
  indexers **MUST NOT** treat it as a metadata event.
* Under [CIP-68][CIP-0068], relinquishing a user token (label 222, 333, or 444)
  leaves its reference NFT (label 100) in place. A reference NFT can be
  relinquished only by spending its output, so one locked "at the address of an
  unspendable script", as CIP-68 allows, is beyond anyone's reach.

### Security Considerations

#### Permanent Loss and Lures

Relinquishing cannot be undone unless the token's policy lets the issuer mint it
again. A dApp can build a transaction that relinquishes a user's valuable tokens
and disguise it, which is why the display requirements apply to every
transaction that carries the field. A drainer gains more by asking for a
transfer to itself. Destruction can still serve an attacker, for example by
removing a vote or by making the attacker's own NFTs scarcer, but an unspendable
send serves those motives today.

#### Positive Quantities

Because the field needs no minting policy, an implementation that accepted a
zero or negative quantity would let a body create tokens.

#### Invalid Batches

A phase-2-invalid batch relinquishes nothing, but its field is on-chain. The
Relinquish Bound limits that field to tokens held by the spending inputs of its
batch, so no batch can name more of an asset than those outputs hold. It does
not show that the batch could have spent them: a batch that fails phase 2 may
name a script-locked output whose script would never approve the spend, and the
same output can appear in any number of such batches, each costing only its
collateral. Supply figures stay correct because indexers record relinquishments
from phase-2-valid batches only (see Indexer and Supply Accounting), the
treatment they already give the `mint` field of a transaction whose Plutus
minting policy fails in phase 2 ([db-sync invalid branch]).

#### Tokens Other Parties Depend On

Two effects of relinquishing reach beyond the holder: the token can no longer be
read as a reference input, and its total supply falls. They matter for tokens
whose existence a third party relies on:

* a governance token whose vote weight or quorum is measured against total
  supply;
* a credential, admin, or registry token held at a key address and read by a
  protocol as a reference input; and
* a bond or claim token that a counterparty reads to route a repayment.

A protocol **SHOULD NOT** require a token held by a counterparty to exist in
order to complete its own obligation, and a protocol that needs a token to stay
in existence **SHOULD** hold it at a script address. A Plutus V1 to V3 script
sees everything that happens to its tokens, because legacy mode and rule 1 of
Older Languages keep them in its own body's outputs. A Plutus V4 or
Euler-language script can require a token in its own body's outputs, but cannot
see a relinquishment in another body unless it is an Euler-language top-level
guard.

#### Layer-2 Protocols

Hydra heads apply the ledger rules to value locked on layer 1, and Hydra already
cannot fan out tokens minted on layer 2, because they never entered the head
output on layer 1 ([Hydra fanout]). Relinquishing on layer 2 is the mirror case:
the head output would hold tokens that the fanout no longer distributes, and a
fanout validated by a Plutus V1 to V4 head script cannot carry the field (rule 1
of Older Languages). A layer-2 protocol that applies the Euler ledger rules to
value locked on layer 1 **MUST** either reject the field on layer 2 or settle
relinquished tokens on layer 1 with an Euler-language script.

#### Bridges, Stablecoins, and Proof of Reserve

An issuer of a bridged asset or stablecoin that reconciles reserves against net
minted supply sees the supply fall when a holder relinquishes, and the reserves
behind those tokens can never be redeemed. Such issuers **SHOULD** count
relinquished quantities and decide how to treat the reserves left behind. A
relinquishment never appears in the `mint` field, so a tool that reads a
negative mint as an issuer-approved burn, for example to release collateral on
another chain, never mistakes a relinquishment for one.

#### Ledger Load

The field is bounded by the maximum transaction size, which covers the whole
batch ([CIP-118][CIP-0118], "Changes to Transaction Validity", item 8), and paid
for by the fee like any other byte. Checking it is linear in its size, as for
`mint`, and it shrinks the UTxO set by the entries it removes.

### Versioning

This specification is `Version: 1`. Any change to the field's encoding, its
ledger rules, or its script context is a breaking change that **MUST** be made
in a new version, one whole integer higher, or in a new CIP, and takes effect
only with a hard fork and, for the script context, a new Plutus ledger language.
Changes to the guidance for wallets, hardware wallets, and indexers that do not
change what the ledger accepts **MAY** be made within this version.

## Rationale: How does this CIP achieve its goals?

This CIP was born out of the problem statement in [PR #392], which Mateusz
Czeladka opened in December 2022 and which closed unmerged in October 2024. In
its discussion, Michael Peyton Jones proposed that holders be able to destroy
tokens without the minting policy: "We considered this right from the beginning
in Mary" ([PR #392][392 michaelpj]). Jared Corduan replied: "I've always been a
strong supporter of this idea" ([PR #392][392 jared]). This CIP keeps the idea,
destruction by the holder alone, but gives it a field of its own instead of the
`mint` field.

By putting the relinquish field in the transaction body, we make the holder's
intent explicit and signed, so wallets, hardware devices, and indexers see what
is destroyed without inferring it from a missing output or script. By requiring
no witness beyond those of the spent inputs, we keep authority where it already
is.

By counting the relinquished value on the produced side, we return the ada
through ordinary outputs, and the proof that ada is preserved needs only a
premise that the relinquished value holds none. The minimum ada of every
unsolicited airdrop becomes the recipient's to keep, which raises the cost of
spam.

By checking the Relinquish Bound whatever the validity tag, we limit the field
of every batch on-chain to tokens that its spending inputs held, even when the
batch fails phase 2 and relinquishes nothing.

By allowing the field in sub-transactions, we let a batch combine relinquishing
with other actions, including Plutus V1 to V3 scripts at the top level, the
arrangement [CIP-118][CIP-0118] describes for fields that older scripts cannot
see. By exposing the field only to the Euler language, we keep it out of every
context that cannot show it.

### What This CIP Changes

Today the quantity of every asset in the UTxO set equals its net minted
quantity. This CIP ends that equality: holders can lower an asset's supply
without its policy. Whoever can spend an output can already send its tokens to
an output that nobody can spend, and relinquishing adds only three things to
that: the ada comes back, the token can no longer be read as a reference input,
and total supply falls.

### Why Not a Burn Address

Michael Peyton Jones called an unspendable output "more-or-less equivalent to
burning tokens ... The only difference is they still show up in the UTXO set
(and eat the min-ada deposit!)" ([PR #392][392 michaelpj]). That difference is
the problem this CIP solves. The open proposal in [PR #1372] names a de facto
burn address, that of the native script `before 0`,
`addr1w98v2rexyjaxyppmaezyfz7fkwy059ewpde7l9xr4vhcp9qhtzss2`, which "already
holds unspendable tokens from other projects". This CIP cites such addresses
only as prior art and does not recommend them, before or after the Euler era,
because they lock the ada along with the tokens.

### Why Not a Permissionless Negative Mint

The design discussed in [PR #392] let any holder burn through the `mint` field
without running the policy. Kept away from Plutus V1 to V4 scripts like the
relinquish field, it would be as safe as this CIP, and its one real advantage is
that supply figures computed from mint events would need no change. This CIP
still chooses a separate field, for three reasons.

* **Explicit intent.** Under a permissionless negative mint, a transaction that
  burns tokens but omits the policy script would destroy them as the holder
  instead of failing. A builder's mistake would become an irreversible loss.
* **Needed scripts.** The ledger needs a minting policy for every policy ID in
  the `mint` field ([Alonzo minting scripts needed]) and rejects any supplied
  script it does not need ([Babbage extraneous scripts]). For some burns to skip
  their policy, the ledger would have to decide whether a policy is needed from
  whether its script was supplied, which it does not do today. A separate field
  leaves the `mint` field and its scripts exactly as they are.
* **Off-chain meaning.** Tools read a negative mint as a burn that the policy
  approved: cardano-db-sync records it as a negative mint row
  ([db-sync ma_tx_mint]), and Koios counts it in `burn_cnt` ([Koios supply]).
  Every tool that has not changed would misread a holder's destruction recorded
  there as the issuer's act. An indexer that ignores a new field overstates
  supply, as it does today for tokens at a burn address, but never reports an
  issuer action that did not happen.

### Why No Address or Identifier

A ledger-valid "black hole address", or a credential whose outputs the ledger
does not store, fails open: a wallet, exchange, or script that does not know it
builds a real output to it, the outcome this CIP exists to prevent. Such a
credential would also take ada along with the tokens and need a further rule for
it, where the relinquish field returns the ada through the transaction's own
outputs. A string that no Cardano parser accepts, such as a new Bech32 prefix or
a [CIP-13][CIP-0013] URI authority, would fail closed, but would give dApps,
websites, and QR codes a way to open a wallet's destroy screen, making the lure
the attack. A dedicated wallet interface needs no identifier: only the holder's
wallet builds the field.

### Why Not a Claim Check

In [PR #392][392 jared], Jared Corduan described a "claim check" idea that he
credited to redxaxder: exchange a token bundle for its hash, so the output needs
less ada while the tokens stay recoverable. Michael Peyton Jones extended it to
the value of any output ([PR #392][392 michaelpj variant]). A claim check keeps
tokens rather than destroying them, so it answers a different need and could
stand as a CIP of its own.

### Why No Issuer Opt-Out

Niels Mündler-Sasahara argued in [PR #392][392 nielstron] that "we should not
retrospectively change the guarantees made towards token creators". An issuer
already cannot stop a holder from making a token useless, so the guarantee this
CIP changes is narrow, the three effects in "What This CIP Changes", and an
issuer that needs a token to stay in existence can hold it at a script address
(see Tokens Other Parties Depend On). An opt-out would let any issuer keep
holders' ada locked beside tokens they no longer want.

### Why No Sweep

This CIP does not remove tokens already sent to burn addresses, at the Euler
hard fork or later. A sweep would have to decide which addresses count as burn
addresses and where their ada goes, and it would remove outputs without a
transaction that anyone signed. This CIP changes no existing output.

### Related Work

* [PR #1344], "UTxO Deposit versus UTxO Minimum ADA", proposes a solution to
  [CPS-37][CPS-0037] that holds the ada behind an output as a deposit, released
  when the output is spent, and uses body key 28 for its net deposit
  declaration. The relinquish field holds no ada, so it never enters that
  declaration, and an output whose tokens are relinquished is spent and releases
  its deposit like any other. Neither proposal depends on the other; they need
  different body keys, which the ledger maintainers assign.
* CPS-37 asks in its third Open Question whether an output that is no longer
  useful may "remain in the UTxO set indefinitely". This CIP gives holders a way
  to remove the tokens in such outputs, but does not answer the question for
  outputs in general.
* [PR #1372], "Token Supply Declarations", defines total supply as minted minus
  burned. Under this CIP, a declaration of that kind would also subtract
  relinquished quantities.
* [CIP-25][CIP-0025] already expects that "modern token policies or ledger rules
  should generally make burning of tokens permissionless", and restricts
  metadata updates to positive mints for that reason.
* Other chains treat destruction as an operation of its own. The Solana token
  program lets a token account's owner burn tokens without the mint authority,
  lowering the recorded supply ([Solana burn]), then close the emptied account
  to recover its rent deposit ([Solana close account]), the closest equivalent
  of Cardano's minimum ada. OpenZeppelin's ERC-20 destroys tokens through
  `_burn`, which lowers `totalSupply` ([OpenZeppelin burn]), and its `_transfer`
  rejects the zero address as a receiver ([OpenZeppelin transfer]).

### Backward Compatibility

The field exists only from the Euler era. Earlier eras reject the key, existing
outputs and scripts are unchanged, and no Plutus V1 to V4 script runs in a body
that carries the field. Wallets, hardware wallets, libraries, and indexers need
updates, which Path to Active lists.

## Path to Active

### Acceptance Criteria

This CIP should be considered for `Active` status once the Euler hard fork has
brought the field to mainnet and the wallets, hardware wallets, and indexers
that most users rely on support it.

* Hard Fork
    - [ ] The Euler hard fork is enacted on mainnet.
* Ledger and Formal Specification
    - [ ] cardano-ledger implements the field, the ledger rules, and the
          predicate failures in the Euler era.
    - [ ] formal-ledger-specifications includes the changes in Formal
          Specification Changes, with `LEDGER-pov` proved for Euler.
* Plutus ([CIP-35][CIP-0035])
    - [ ] The external implementations are available (none are required).
    - [ ] The `plutus` repository is updated with the specification of the
          proposal.
    - [ ] The `plutus` repository is updated with an implementation of the
          proposal.
* Node, API, and CLI
    - [ ] cardano-node, cardano-api, and cardano-cli build, sign, submit, and
          display transactions that carry the field.
* Hardware Wallets
    - [ ] [CIP-21][CIP-0021] is amended as described in Hardware Wallets.
    - [ ] Ledger Cardano app
    - [ ] Trezor firmware
    - [ ] Keystone
    - [ ] cardano-hw-interop-lib and cardano-hw-cli
* Software Wallets
    - [ ] Eternl
    - [ ] Lace
    - [ ] VESPR Wallet
    - [ ] Yoroi
    - [ ] Typhon
    - [ ] Begin Wallet
* Libraries
    - [ ] cardano-serialization-lib
    - [ ] cardano-multiplatform-lib
    - [ ] cardano-js-sdk
    - [ ] Mesh
    - [ ] Lucid Evolution
    - [ ] Pallas
    - [ ] Aiken, for the Euler-language script context
* Indexers and Explorers
    - [ ] cardano-db-sync
    - [ ] Ogmios
    - [ ] Blockfrost
    - [ ] Koios
    - [ ] Yaci Store
    - [ ] CardanoScan
    - [ ] Cexplorer
* Layer 2
    - [ ] Hydra rejects the field on layer 2 or settles it on layer 1, as
          Layer-2 Protocols requires.

### Implementation Plan

This CIP requires a hard fork. The ledger rules arrive with the Euler era
([CIP-84][CIP-0084]), and the script context with the Euler Plutus ledger
language, a release of type LL under [CIP-35][CIP-0035]. The author will seek
review from the Ledger reviewers named in CIP-84 and the Plutus reviewers named
in CIP-35, ask the ledger maintainers to assign the body key, and work with the
maintainers of the projects listed above on their implementations.

## Appendices

### Method for the Mainnet Figures

The figures in the Motivation come from a cardano-db-sync database for mainnet,
read at the last block of epoch 673, block 14333709, at 2026-12-15 21:44:47 UTC.

An output counts as unspent if a transaction at or before the snapshot created
it and no such transaction spent it, according to the `tx_in` table. Native
assets come from `ma_tx_out` joined to `multi_asset`, and an output is at a key
credential when `address_has_script` is false.

The minimum ada of each output is estimated as (160 + size) × 4310 Lovelace,
where 4310 is the `coinsPerUTxOByte` of epoch 673 and size models the output's
CBOR encoding: the map header, the address (its raw length derived from its
Bech32 or Base58 text), a datum hash where present, the ada amount, and each
policy ID, asset name, and quantity. The model omits inline datums and reference
scripts, which raise the true minimum, and the extra header byte of a map with
more than 23 entries, and it was not checked against actual CBOR, which the
database did not store. The likely error is a few bytes per output, about 1 to 3
percent of its minimum.

The counts of minted assets come from the query below, in which `128447048` is
this database's row identifier for the last transaction at or before the
snapshot. The net quantity of an asset is the sum of its mints and burns in
`ma_tx_mint`.

```sql
select count(*) as assets_minted_ever,
       count(*) filter (where net > 0) as assets_net_positive,
       count(*) filter (where net = 0) as assets_net_zero,
       count(*) filter (where net < 0) as assets_net_negative,
       (select count(distinct m.policy)
          from multi_asset m
         where m.id in (select ident from ma_tx_mint
                         where tx_id <= 128447048)) as policies
from (select ident, sum(quantity) net from ma_tx_mint
      where tx_id <= 128447048 group by ident) g;
```

## Acknowledgements

* Mateusz Czeladka, for the problem statement in [PR #392].
* Michael Peyton Jones and Jared Corduan, for the 2023 discussion of holder
  burns in that pull request.
* redxaxder, for the "claim check" idea.
* Niels Mündler-Sasahara, for the argument that guarantees made to token
  creators should not be changed retrospectively.
* This document was created with AI assistance using Claude Opus 5.5

## Copyright

This CIP is licensed under [CC-BY-4.0].

[CC-BY-4.0]: https://creativecommons.org/licenses/by/4.0/legalcode

[CIP-0013]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0013

[CIP-0014]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0014

[CIP-0021]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0021

[CIP-0025]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0025

[CIP-0030]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0030

[CIP-0035]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0035

[CIP-0067]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0067

[CIP-0068]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0068

[CIP-0084]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0084

[CIP-0118]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0118

[CPS-0037]: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0037

[RFC 2119]: https://www.rfc-editor.org/rfc/rfc2119

[RFC 8174]: https://www.rfc-editor.org/rfc/rfc8174

[PR #392]: https://github.com/cardano-foundation/CIPs/pull/392

[392 michaelpj]: https://github.com/cardano-foundation/CIPs/pull/392#issuecomment-1492256111

[392 jared]: https://github.com/cardano-foundation/CIPs/pull/392#issuecomment-1493014863

[392 michaelpj variant]: https://github.com/cardano-foundation/CIPs/pull/392#issuecomment-1497167641

[392 nielstron]: https://github.com/cardano-foundation/CIPs/pull/392#issuecomment-1462179046

[PR #1344]: https://github.com/cardano-foundation/CIPs/pull/1344

[PR #1372]: https://github.com/cardano-foundation/CIPs/pull/1372

[PR 1061 Euler]: https://github.com/cardano-foundation/CIPs/pull/1061#discussion_r2633409716

[FLS PR 1189]: https://github.com/IntersectMBO/formal-ledger-specifications/pull/1189

[Dijkstra CDDL]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/cddl/data/dijkstra.cddl#L121-L147

[Dijkstra mint decoder]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxBody.hs#L383-L389

[Dijkstra unknown key]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxBody.hs#L470

[Dijkstra produced value]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/UTxO.hs#L115-L155

[Dijkstra value check]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Utxo.hs#L386-L411

[Dijkstra batch inputs]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Utxo.hs#L369-L378

[Dijkstra all inputs]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxBody.hs#L1555-L1562

[Dijkstra sub-transaction inputs]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/SubUtxo.hs#L247-L265

[Dijkstra legacy mode]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra.hs#L212

[Dijkstra context errors]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxInfo.hs#L148-L166

[Dijkstra V1 to V3 guard]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxInfo.hs#L480-L513

[Dijkstra guarding context]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/TxInfo.hs#L815-L921

[Dijkstra extraneous scripts]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Utxow.hs#L289

[Babbage extraneous scripts]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/babbage/impl/src/Cardano/Ledger/Babbage/Rules/Utxow.hs#L206-L221

[Babbage collect errors]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/babbage/impl/src/Cardano/Ledger/Babbage/Rules/Utxos.hs#L139-L143

[Babbage collect errors invalid]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/babbage/impl/src/Cardano/Ledger/Babbage/Rules/Utxos.hs#L201-L206

[Alonzo minting scripts needed]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/alonzo/impl/src/Cardano/Ledger/Alonzo/UTxO.hs#L446-L454

[Conway donation guard]: https://github.com/IntersectMBO/cardano-ledger/blob/c632bd2ac481e2159f90957d4878e9cb74645e28/eras/conway/impl/src/Cardano/Ledger/Conway/TxInfo.hs#L376-L405

[Spec TxBody]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Transaction.lagda.md?plain=1#L266-L297

[Spec HasMintedValue]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Transaction.lagda.md?plain=1#L394-L396

[Spec HasMintedValue instances]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Transaction.lagda.md?plain=1#L536-L539

[Spec consumed and produced]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxo.lagda.md?plain=1#L338-L386

[Spec producedTx]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxo.lagda.md?plain=1#L362-L366

[Spec SUBUTXO]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxo.lagda.md?plain=1#L476-L499

[Spec UTXO]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxo.lagda.md?plain=1#L510-L579

[Spec TxInfo]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Script/ScriptPurpose.lagda.md?plain=1#L44-L65

[Spec txInfo]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Script/Validation.lagda.md?plain=1#L73-L106

[Spec txInfoForPurpose]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Script/Validation.lagda.md?plain=1#L109-L124

[Spec UsesV4Features]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxow.lagda.md?plain=1#L55-L71

[Spec allowed languages]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxow.lagda.md?plain=1#L126-L166

[Spec SUBUTXOW languages]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxow.lagda.md?plain=1#L363

[Spec UTXOW-normal]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxow.lagda.md?plain=1#L416-L507

[Spec UTXOW-legacy]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Utxow.lagda.md?plain=1#L510-L616

[Spec token algebra]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Conway/Specification/TokenAlgebra/Base.lagda.md?plain=1#L39-L64

[Spec allSpendInputs]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Transaction.lagda.md?plain=1#L635-L639

[Spec allMintedCoin]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Transaction.lagda.md?plain=1#L709-L715

[Spec LEDGER rules]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Ledger.lagda.md?plain=1#L346-L390

[Spec noMint parameters]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Ledger/Properties/PoV.lagda.md?plain=1#L189-L190

[Spec batch balance coin]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Ledger/Properties/PoV.lagda.md?plain=1#L301-L313

[Spec LEDGER-pov]: https://github.com/IntersectMBO/formal-ledger-specifications/blob/26ceaf01880dc6b15ffcd62cdc68a0ca9fdb84a1/src/Ledger/Dijkstra/Specification/Ledger/Properties/PoV.lagda.md?plain=1#L691-L693

[V4 TxInfo]: https://github.com/IntersectMBO/plutus/blob/3aa9fa516d6a741bd9cf4eb286120101e9780160/plutus-ledger-api/src/PlutusLedgerApi/V4/Contexts.hs#L351-L371

[V4 TopTxInfoSimplified]: https://github.com/IntersectMBO/plutus/blob/3aa9fa516d6a741bd9cf4eb286120101e9780160/plutus-ledger-api/src/PlutusLedgerApi/V4/Contexts.hs#L399-L449

[V4 TopTxInfo]: https://github.com/IntersectMBO/plutus/blob/3aa9fa516d6a741bd9cf4eb286120101e9780160/plutus-ledger-api/src/PlutusLedgerApi/V4/Contexts.hs#L451-L468

[V4 ScriptInfo]: https://github.com/IntersectMBO/plutus/blob/3aa9fa516d6a741bd9cf4eb286120101e9780160/plutus-ledger-api/src/PlutusLedgerApi/V4/Contexts.hs#L470-L492

[V3 MintValue]: https://github.com/IntersectMBO/plutus/blob/3aa9fa516d6a741bd9cf4eb286120101e9780160/plutus-ledger-api/src/PlutusLedgerApi/V3/MintValue.hs#L64

[db-sync ma_tx_mint]: https://github.com/IntersectMBO/cardano-db-sync/blob/c49b7268a2f33ed0eb2e3341ad8fa15005fddfad/doc/schema.md?plain=1#L537-L548

[db-sync donation insert]: https://github.com/IntersectMBO/cardano-db-sync/blob/c49b7268a2f33ed0eb2e3341ad8fa15005fddfad/cardano-db-sync/src/Cardano/DbSync/Era/Universal/Insert/Tx.hs#L131

[db-sync invalid branch]: https://github.com/IntersectMBO/cardano-db-sync/blob/c49b7268a2f33ed0eb2e3341ad8fa15005fddfad/cardano-db-sync/src/Cardano/DbSync/Era/Universal/Insert/Tx.hs#L144-L151

[db-sync mint insert]: https://github.com/IntersectMBO/cardano-db-sync/blob/c49b7268a2f33ed0eb2e3341ad8fa15005fddfad/cardano-db-sync/src/Cardano/DbSync/Era/Universal/Insert/Tx.hs#L188-L189

[Koios supply]: https://github.com/cardano-community/koios-artifacts/blob/7384dcb33a0d0ba3d62a29f009da8f561cb41e52/files/grest/rpc/00_cached_tables/asset_info_cache.sql#L78-L81

[Blockfrost supply]: https://github.com/blockfrost/blockfrost-backend-ryo/blob/97ed2674573e9bb2066b7eb64af915643b56af73/src/sql/assets/assets_asset.sql#L26

[Hydra fanout]: https://github.com/cardano-scaling/hydra/blob/631c6601525ff41c164081dc18e3a9b0139b3249/CHANGELOG.md?plain=1#L189-L196

[Solana burn]: https://github.com/solana-program/token/blob/a33cf713bb4372a7fdfd530deb43d72db6c5b939/program/src/processor.rs#L586-L668

[Solana close account]: https://github.com/solana-program/token/blob/a33cf713bb4372a7fdfd530deb43d72db6c5b939/program/src/processor.rs#L670-L709

[OpenZeppelin burn]: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/932fddf69a699a9a80fd2396fd1a2ab91cdda123/contracts/token/ERC20/ERC20.sol#L241-L246

[OpenZeppelin transfer]: https://github.com/OpenZeppelin/openzeppelin-contracts/blob/932fddf69a699a9a80fd2396fd1a2ab91cdda123/contracts/token/ERC20/ERC20.sol#L171-L178
