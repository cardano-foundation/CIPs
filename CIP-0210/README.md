---
CIP: 210
Title: DRep Groups
Category: Metadata
Status: Proposed
Authors:
    - Tommy Kammerer <31965230+katomm@users.noreply.github.com>
Implementors:
    - DRepTalk <https://dreptalk.com>
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1318
Created: 2026-11-09
License: CC-BY-4.0
---

## Abstract

DReps already organize themselves into councils, parties and working groups, yet there is no on-chain record of who belongs to which group. Affiliations live in the databases of individual websites, or in one-sided statements that the DReps concerned never signed.

This CIP defines an on-chain register of DRep groups in transaction metadata under label 8416. A group is created by one metadata event and controlled by a native script, so a group can be run by one or several admins from the start. Groups are open (any registered DRep joins) or permissioned (an admission policy approves requests). Every DRep joins with its own signature and can always leave without anyone's consent. Every key a group lists as an admin has signed for its role, and can resign from it at any time.

There are no tokens, no deposits and no Plutus scripts. The ledger only checks signatures and fees, and indexers apply the rules in this document. Any two indexers that follow it compute the same groups and memberships from the chain alone. A group's profile is a CIP-100 document referenced by hash.

The protocol records affiliation only. A group holds no voting power, casts no votes on chain and never changes a delegation. Many groups will agree to vote together, as a party or council would. That agreement is social, and each member still casts its own vote with its own DRep credentials.

## Motivation: Why is this CIP necessary?

Since the Conway era, DReps form groups: councils that publish joint rationales, parties with a shared platform, regional or professional collectives. Delegators want to know these affiliations when they choose a DRep, and analysts need them to understand how voting power is organized (see [CPS-0033](../CPS-0033/README.md)).

Today there is no standard for this:

- [CIP-0119](../CIP-0119/README.md) describes individual DReps and leaves teams out of scope. It has no affiliation field.
- Websites keep membership lists in their own databases. Another tool cannot verify them and gets a different list from each source.
- Statements posted from a single platform wallet show that the platform recorded an admission. They do not show that the DRep agreed, and the DRep cannot withdraw them.

A shared register needs three properties that none of these offer:

1. **Mutual consent.** A DRep is shown as a member of a group only when it signed its own join action and, in a permissioned group, only when the group's admission policy also approved it. A group is shown with an admin only when that admin signed.
2. **Exit at any time.** A DRep can leave with its own signature at any time, whatever the group's policies are and even when the group has lost its keys. An admin can resign from the group's policies the same way.
3. **Verifiable from the chain.** Membership can be determined from transaction history alone. No third-party website, database or cache decides a verdict, so every tool should show the same state.

Stakeholders are DReps who want to make an affiliation public, delegators who want to see it, governance tools and explorers that display DReps, and researchers who study the concentration of voting power.

## Specification

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, RECOMMENDED and MAY are to be interpreted as described in RFC 2119.

### Terms

- **Group**: created by one `create` event, identified by its `group_id`.
- **Control policy**: native script that MAY change the group's policies and profile, or dissolve the group.
- **Admission policy**: native script whose approval a permissioned group needs for every member, and that MAY remove members. Required for permissioned groups, absent for open groups.
- **Membership instance**: created by one `join` event, identified by its `join_id`. It moves through the states defined under [Derived state](#derived-state) and never reopens once closed.
- **Event ref**: `[tx_hash, event_index]`, the hash of a transaction and the zero-based position of an event in that transaction's event list. `group_id` and `join_id` are event refs. A transaction cannot contain its own hash, because the body commits to the metadata hash. An event therefore refers to an earlier event of the same transaction with the local form `[event_index]`, for example a `join` at index 1 that references the `create` at index 0 as `[0]`. Indexers expand a local ref to `[own tx_hash, event_index]`, so identities always have the full form. A local ref to the same or a later index is invalid.

### Metadata envelope

Events are carried under transaction metadata label **8416**. A transaction carries at most one label 8416 payload. If its metadata map holds label 8416 more than once, indexers ignore all of them.

The CDDL below is the format that tools MUST produce. The [decoding layers](#decoding-layers) that follow it say exactly what an indexer does with any bytes. A payload that breaks the grammar anywhere is ignored as a whole. Indexers still accept every encoding that CBOR allows for the same data, definite or indefinite length and integer keys of any encoding length, and they skip unknown keys of the payload map, so a later version can add keys.

```cddl
payload = {
  0 : 1,                    ; version
  1 : [1*64 event],         ; processed in order, at most 64 events
  ? 2 : [1*8 script_bytes]  ; native scripts, at most 8
}
script_bytes = [+ bytes .size (1..64)]  ; one CBOR-encoded native script, chunked
hash28 = bytes .size 28
hash32 = bytes .size 32
txtChunk = text .size (1..64)
tx_hash = hash32
event_ref = [tx_hash, event_index: uint] / [event_index: uint]  ; second form: same transaction
credential = [0, hash28] / [1, hash28]  ; key hash or script hash, as in the ledger
anchor = [url: [+ txtChunk], data_hash: hash32]

event =
    [0, 0, control: hash28, ? profile: anchor]           ; create, open group
  / [0, 1, control: hash28, admission: hash28, ? profile: anchor] ; create, permissioned group
  / [1, group: event_ref, seq: uint, changes: update_map]  ; update
  / [2, group: event_ref, seq: uint]                       ; dissolve
  / [3, group: event_ref, member: credential]              ; join
  / [4, join: event_ref]                                   ; approve
  / [5, join: event_ref]                                   ; leave
  / [6, join: event_ref]                                   ; remove
  / [7, group: event_ref, key: hash28]                     ; resign

update_map = {
  ? 0 : hash28,   ; new control policy
  ? 1 : hash28,   ; new admission policy (permissioned groups only)
  ? 2 : anchor    ; new profile
}

; Conway ledger native script, as used for policies and script DReps,
; copied from the Conway ledger CDDL
native_script =
    [0, hash28]                       ; sig
  / [1, [* native_script]]            ; all
  / [2, [* native_script]]            ; any
  / [3, n: int64, [* native_script]]  ; n_of_k
  / [4, slot: uint64]                 ; after (invalid_before)
  / [5, slot: uint64]                 ; before (invalid_hereafter)
```

- `mode` is 0 for an open group and 1 for a permissioned group. Mode 1 needs a `hash28` admission policy at index 3. Mode 0 has no admission field, so the profile of an open group follows the control policy at index 3. The mode is fixed at `create` and cannot change.
- An `update` with an empty `update_map` is valid. It only increments `seq`, which makes pending control transactions stale on purpose (see [Processing rules](#processing-rules)).
- The anchor URL is split into text chunks of 1 to 64 bytes, as transaction metadata requires, and has at most 128 bytes after joining, the limit of a ledger anchor URL. Indexers decode each chunk as UTF-8 and concatenate the results unchanged, without removing a byte order mark or normalizing the text. Tools MUST NOT fetch a URL that is not a valid [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986) URI and treat its profile as one that cannot be fetched. The check is not part of decoding, so it never makes an event invalid.
- A script entry is split into byte string chunks of at most 64 bytes. Indexers concatenate the chunks in order, then parse and hash the result.

#### Decoding layers

Two indexers MUST reach the same verdict on any bytes, so decoding is defined in three layers. A shape error in any layer ignores the whole payload, including its scripts, so an indexer can stop at the first error.

General rules for all layers: arrays and maps MAY be definite or indefinite length. Byte and text strings at interpreted positions MUST be definite-length, and text MUST be valid UTF-8. Two map keys are equal when both are unsigned integers with the same value, whatever their encoding length, and any other two keys are equal when their encoded bytes are equal. The payload as a whole MUST be well-formed CBOR that uses all bytes of the label 8416 value. Indexers decode the raw CBOR bytes of that value. A JSON view of the metadata, such as the one db-sync stores next to the raw bytes, MUST NOT be used, since it turns byte strings into text and loses the difference between the two.

1. **Payload.** The label 8416 value is decoded from its own bytes. It MUST be a map without duplicate keys, with key 0 equal to 1 and key 1 an array of 1 to 64 entries. Otherwise the whole payload is ignored, including its scripts, and this includes a payload without key 0. A payload with another version is ignored by indexers of this version. Unknown keys of the payload map MUST be ignored, and their values are skipped without being inspected, however deeply they nest. Transaction metadata cannot carry CBOR tags or floats, so they need no rule.
2. **Script list.** If key 2 is present, it MUST be a non-empty array of at most 8 entries. An entry MUST be a non-empty array of definite-length byte strings of 1 to 64 bytes each, its concatenated bytes MUST parse as a native script, and that script MUST have at most 64 nodes and a nesting depth of at most 8. Otherwise the whole payload is ignored. Every `sig`, `all`, `any`, `n_of_k`, `after` and `before` counts as a node, and the outermost script has depth 1.
3. **Event.** Each entry of key 1 MUST be an array that starts with a known uint tag and matches that tag's shape exactly: arity, types, byte lengths, and the pairing of mode and admission in `create`. An `update_map` with an unknown or duplicate key does not match, since a change of authority must not be half understood. An anchor URL over 128 bytes does not match. A value of another CBOR major type than the grammar names, such as a number given as text, does not match. Otherwise the whole payload is ignored.

**Native script parsing** follows the `native_script` rule above, which is copied from the [Conway ledger CDDL](https://github.com/IntersectMBO/cardano-ledger/blob/master/eras/conway/impl/cddl/data/conway.cddl). If the two ever differ, the ledger's rule applies, and this CIP only adds the node and depth limits. Parsing uses exact CBOR major types: tags and integers are CBOR integers, a key hash is a definite-length byte string of 28 bytes, arrays MAY be definite or indefinite, `n_of_k` takes an int64 threshold, time lock slots are uint64, and the script MUST use all bytes of its entry. The complexity limit of layer 2 applies to scripts published in key 2 only. A script DRep's own script comes from its registration and follows the ledger's rules. These rules match a strict decoder of the Conway ledger CDDL, so a tool can decode with such a decoder and then check the node and depth limit for scripts from key 2.

#### Scripts

Whether a script is known MUST follow from the chain alone, otherwise two indexers with different caches disagree. A script hash is **resolved at a chain position** when bytes with `blake2b-224(0x00 || bytes)` equal to the hash were published on chain at or before that position in one of these places:

- key 2 of any label 8416 payload in a valid transaction, including the payload that uses it,
- for a member credential `[1, s]` only: the witness set of a `reg_drep` transaction of that credential, or a reference script on an output that such a transaction spends or uses as a reference input, taken from chain history even if that output was spent later. A reference script is stored as CBOR tag 24 around a byte string whose content is the CBOR of `[language, script]`. Only the output that the input or reference input points to counts, by transaction hash and output index. Indexers unwrap the tag, and only language 0 (native script) resolves: its inner script bytes are hashed exactly like a script from a witness set. A Plutus reference script resolves nothing.

External stores and caches MAY speed up lookups but MUST NOT decide a verdict. An event whose authorization needs a script that is not resolved at its position is invalid, and learning the bytes later does not make it valid. Tools MUST put a policy script into key 2 the first time its hash appears in a group's events.

### Authorization

Only transactions that passed phase 2 validation are considered, in eras with an `is_valid` flag those with `is_valid = true`. A transaction that failed phase 2 validation contributes no events.

The **signer set** of a transaction is the union of the key hashes in `required_signers` (body field 14) and the key hashes of all vkey witnesses in the witness set. The ledger verifies every vkey witness against the body hash, whatever role the key plays in the transaction. Listing a key in `required_signers` additionally makes the ledger demand its witness.

**Native script evaluation** uses the signer set and the transaction's validity interval (`invalid_before`, `invalid_hereafter`):

- `sig h`: `h` is in the signer set.
- `all [s...]`: every child is satisfied (true when empty).
- `any [s...]`: at least one child is satisfied (false when empty).
- `n_of_k n [s...]`: at least `n` children are satisfied (false when `n` exceeds the number of children).
- `after s`: `invalid_before` is set and `invalid_before >= s`.
- `before s`: `invalid_hereafter` is set and `invalid_hereafter <= s`.

The ledger does not evaluate these scripts for a transaction that only carries metadata, so indexers apply these rules themselves.

**Explicit signature**: a key hash is in `required_signers`. A key that gives consent MUST be listed there. A vkey witness alone does not count as consent: a key that also controls funds witnesses every transaction that spends them, including one built by someone else that adds a label 8416 payload. Listing the key puts the request into the body, where wallets that implement CIP-0095 or show required signers present it to the user. It cannot ensure that a wallet shows the payload itself.

**Member authorization** for credential `[0, h]`: `h` signed explicitly. For credential `[1, s]`: the native script `s` is resolved at the event's position and satisfied by the signer set. Plutus script credentials are not supported in this version, and events that need their authorization are invalid.

**Listed keys** of a policy are all key hashes that occur in a `sig` anywhere in its script tree.

**Policy authorization** (control and admission): the policy script is resolved at the event's position and satisfied by the signer set, where the `sig` of a key that resigned from this role (see [Processing rules](#processing-rules)) is false. A policy itself does not need `required_signers`: any vkey witness counts toward its threshold. Explicit signatures are needed only for consent to a role, for a key-based member and for `resign`.

**Signature-free policies.** A script is **satisfiable without a signature** when it is satisfied with every `sig` false and every `after` and `before` true, evaluated with `n_of_k n` true when at least `n` children are, so any `n` of 0 or below counts as true. Examples are `n_of_k 0`, a negative `n`, `all []`, `any [after 0]` and any script made only of time locks. A `create` or `update` that names such a policy is invalid. The check overestimates on purpose: it treats each time lock as satisfiable on its own, so a script that only conflicting time locks could satisfy is rejected too.

A signed transaction cannot be replayed once included, because its inputs are spent. A signed transaction that was never submitted stays usable until one of its inputs is spent or its validity interval ends. Tools that collect signatures SHOULD set a short validity interval and SHOULD let the initiator make an abandoned transaction unusable by spending one of its inputs.

### Processing rules

The **chain order** is block height, then the position of the transaction in its block, then, inside a transaction, first its certificates in certificate order and then its label 8416 events in event order.

Two kinds of input are processed in this one order:

- **Ledger inputs**: every DRep registration (`reg_drep`) and retirement (`unreg_drep`) certificate of a credential that a `join` event references.
- **Events**: label 8416 events as decoded above.

An event is valid only against the state produced by everything earlier in chain order. Invalid events change nothing.

| Event | Valid when | Effect |
|---|---|---|
| create | shape valid, every referenced policy resolved and not satisfiable without a signature, control policy satisfied, every listed key signed explicitly | new group, `seq = 0`, active |
| update | group active, `seq` equals the group's current `seq`, current control policy satisfied, new policies resolved and not satisfiable without a signature, no admission change on an open group, every key new to its role signed explicitly | applies the changes, `seq + 1` |
| dissolve | group active, `seq` matches, current control policy satisfied | group dissolved for good, every pending or active instance closes with reason `dissolved` |
| join | group active, member authorized, credential registered as a DRep (a `reg_drep` without a later `unreg_drep`), no pending or active instance of this credential in this group | open group: instance `active`, permissioned group: `pending` |
| approve | instance `pending`, group active, current admission policy satisfied | `active` |
| leave | instance `pending` or `active`, member authorized | closed with reason `left` |
| remove | permissioned group, instance `pending` or `active`, current admission policy satisfied | closed with reason `rejected` when `pending`, `removed` when `active` |
| resign | group active, at least one role whose current policy lists `key` and where `key` has not resigned, `key` signed explicitly | `key` resigned from every role whose current policy lists it, `seq + 1` |

| Ledger input | Effect |
|---|---|
| `reg_drep` | the credential counts as registered from this point |
| `unreg_drep` | every pending or active instance of the credential closes with reason `retired`, a later registration reopens nothing |

DRep inactivity, the expiry after `drep_activity` epochs without a vote, is ledger state without a certificate. It neither prevents a join nor closes an instance.

Further rules:

- **Consent of listed keys.** Consent is given per role and always by explicit signature. A `create` MUST satisfy the control policy it names, and every key listed in its control and admission policies MUST sign explicitly. An `update` is always authorized by the current control policy, whatever it changes. If it sets a new control policy, every key of the new control policy that the current control policy does not list MUST also sign explicitly. If it sets a new admission policy, every key of the new admission policy that the current admission policy does not list MUST sign explicitly. A key that agreed to the admission role therefore signs again before it gains control. A key that resigned from a role counts as not listed in that role. Removing a key needs no consent from that key.
- **Resignation** follows the rules under [Resignation and frozen groups](#resignation-and-frozen-groups).
- `dissolve` does not change `seq`. A dissolved group is terminal, so its `seq` is never checked again.
- `leave` needs nothing from the group. It stays valid after the group loses its keys, after any policy change, and while the instance is pending. Only dissolution or retirement can close the instance first.
- `seq` makes control transactions stale once any other control event of the group is included. Admission events carry no `seq`, so concurrent approval batches do not conflict. Their staleness is bounded by the validity interval of the transaction.
- A closed membership instance stays closed. Rejoining creates a new `join_id`, and in a permissioned group it needs a new approval.
- A join signed while the DRep was registered, held back while it retired and registered again, and included after the new registration is valid. The key holder consented, and the registration check uses the state at inclusion.
- A transaction MAY carry several events, for example one admission round that approves many requests. Events are applied one after another in event order, each against the state left by the events before it, and an event that is invalid against the state does not invalidate the others. If one applicant leaves before a batch of approvals is included, the other approvals still apply. A shape error is different: it ignores the whole payload (see [Decoding layers](#decoding-layers)). So `[resign, dissolve]` by the only control key leaves a frozen group, while `[dissolve, resign]` dissolves it and the `resign` is invalid.
- Open groups have no `remove`, and the mode cannot change. A group that wants to exclude members has to be permissioned from its `create`.
- A DRep MAY be a member of any number of groups.

An example of consent across updates, for a group whose control policy starts as 2 of 3 over the keys A, B and C, and whose admission policy is 1 of 2 over A and B:

| Event | Who signs |
|---|---|
| C resigns | C |
| `update` sets control to 2 of 3 over A, B and D | A and B for the current control policy, where C no longer counts, and D, which is new in control |
| `update` sets control to 2 of 3 over A, B and C | two of A, B and D for the current control policy, and C, since a resigned key counts as not listed. D is dropped and does not sign |
| `update` sets admission to 1 of 2 over A and E | two of A, B and C for the current control policy, and E, which is new in admission. A is already listed in admission |

#### Resignation and frozen groups

`resign` needs only the explicit signature of the key, like `leave`, and checks no `seq`, so no pending transaction can make it stale. A key resigns from a role once, until an `update` that it signs lists it in that role again.

Resignation is recorded per role: the key resigns from control if the current control policy lists it, and from admission if the current admission policy lists it. From then on its `sig` is false whenever that role's policy is evaluated, and tools show it as resigned from that role. The key stays inside the script bytes until that role's policy is replaced.

`resign` increments `seq`, so a control transaction signed before the resignation, including one that would list the key again, becomes stale. A later `update` that sets a new policy for a role and lists the key in it needs the key's explicit signature, which ends the resignation for that role only.

A resignation can leave a policy that no remaining key can satisfy. A group whose control policy can no longer be satisfied is **frozen**: nobody can change or dissolve it, and the resigned key cannot revive it, since its signature no longer counts. Members can still leave, and joins and admissions follow their own rows of the table above. For example, with a 2 of 3 control policy, one resignation leaves two keys that still meet the threshold. A second resignation freezes the group.

A frozen policy and a signature-free policy fail in opposite directions. A signature-free policy lets anyone change or dissolve the group, so `create` and `update` reject it. A frozen policy lets nobody change the group. This CIP allows it, so that no admin is kept in a role against its will.

Resigning does not let an admin block its own replacement. If the remaining keys meet the threshold, they sign the replacement again with the new `seq`. If they do not, the replacement needed the admin's signature anyway.

### Derived state

Instance states are `pending`, `active` and `closed`.

```mermaid
stateDiagram-v2
    [*] --> active: join (open group)
    [*] --> pending: join (permissioned group)
    pending --> active: approve
    pending --> closed: leave, remove (rejected), retirement, dissolve
    active --> closed: leave, remove, retirement, dissolve
    closed --> [*]
```

A closed membership instance has one close reason: `left`, `removed`, `rejected`, `retired` or `dissolved`. A `remove` closes a pending instance with `rejected` and an active one with `removed`. A `leave` closes a pending or active instance with `left`, so a DRep can withdraw a request before it is decided. An `unreg_drep` closes it with `retired` (see the ledger inputs above).

A DRep is a **member** of a group when it has an `active` instance and the group is not dissolved. A frozen group is not dissolved, so its members stay members until they leave or retire.

Indexers SHOULD expose per instance: `join_id`, credential, state, close reason, and the chain positions of the join, the approval and the close. Open groups have no `approve` event, so their instances have no approval position.

Indexers SHOULD also expose per group the chain positions of its last profile change and its last policy change. The profile changes with the `create` and with every valid `update` that carries key 2. A policy changes with the `create`, with every valid `update` that carries key 0 or 1, and with every valid `resign`. Tools compare these positions with the join position of an instance.

The register shows only the affiliations that DReps declared. Tools MUST NOT present the absence of a membership as evidence that DReps are independent of each other. A label such as "independent" for a DRep without a membership is such a presentation.

**Rollbacks.** An indexer MUST undo every event and ledger input of rolled back blocks and recompute the state from the remaining inputs. Waiting for a confirmation depth before showing a state as final is RECOMMENDED (10 blocks), and it does not replace this rule.

### Group identifier

The display form of a `group_id` is the bech32 encoding, with human-readable prefix `drep_group`, of the 33 bytes `tx_hash || uint8(event_index)`, as in the CIP-0129 governance action id. A payload carries at most 64 events, so the index fits one byte. Example: `drep_group1x9q04su93gdqvuklks4802dhf82j7j08nsh7qsnr0ve0xmg8qk9sqpwk7pe` is the group created by event 0 of preprod transaction `3140fac3858a1a0672dfb42a77a9b749d52f49e79c2fe042637b32f36d07058b`.

### Group profile

The `profile` anchor points to a [CIP-0100](../CIP-0100/README.md) document with `@context`, `hashAlgorithm` and `body`. The anchor hash is blake2b-256 over the raw document bytes, as in CIP-0100. The `body` has these fields:

| Field | Type | |
|---|---|---|
| `name` | string | required, display only, not unique |
| `description` | string | optional |
| `website` | URL | optional, see [Website proof](#website-proof) |
| `image` | URL | optional |
| `charter` | URL | optional, the group's rules |
| `paymentAddresses` | list of `{ address, purpose?, paymentScript? }` | optional |

The CIP-0100 schema lists `authors` as required. A group profile MAY leave `authors` out, as CIP-0119 DRep metadata does. If it is present, tools MAY verify its witnesses and show them as additional provenance. They never decide which profile is the group's. The profile's authority comes from the control policy that signed the `create` or `update` that anchors it, not from witnesses inside the document. The JSON-LD context is [`cip-0210.jsonld`](./cip-0210.jsonld).

A document that cannot be fetched or does not match its hash MUST be marked as such, and its fields MUST NOT be shown as the group's profile. Explorers SHOULD show that a profile was registered but could not be verified.

**Payment addresses.** A listed address is authenticated by the group's control policy, since only that policy can set the profile. Tools MUST accept only bech32 Shelley payment addresses: base addresses (types 0 to 3, 57 bytes) and enterprise addresses (types 6 and 7, 29 bytes), with prefix `addr` and network id 1 on mainnet, and prefix `addr_test` and network id 0 on preprod and preview, which share these values. Tools MUST reject pointer addresses (types 4 and 5), reward addresses, Byron addresses and addresses of another network. `purpose` is free text of at most 64 characters, such as `donations` or `operations`. `paymentScript` is the hex hash of the native script behind the address's payment credential, compared case-insensitively. The name refers to the address only and has no relation to the Cardano treasury. When it is given and resolved, and the address's payment credential is a script credential equal to that hash, tools SHOULD show the address as script-controlled together with the script in readable form ("3 of 5: Alice, Bob, ..."). This proves who can spend from the address. It does not prove that these keys belong to the group's admins, so tools mark which of its keys are also admins and show the others as listed only. Tools that set a `paymentScript` SHOULD put its bytes into key 2 of the same payload. Otherwise tools show the address as declared. A declared address keeps its own spending rules: changing the group's policies or dissolving the group moves no funds. An enterprise address has no stake part, so tools show no vote delegation for it.

#### Website proof

Names confer nothing. Tools MUST show the `group_id` next to the name wherever two groups could be confused.

A group MAY prove a website whose URL uses the `https` scheme. The proof is the JSON file at `<origin>/.well-known/cardano-drep-groups.json`, where `<origin>` is the origin of the profile's `website` in the sense of RFC 6454 (scheme, host and port, without path or query), for example `https://example.org/.well-known/cardano-drep-groups.json`. Its content is an object `{ "<network>": ["<group_id>", ...] }` with the network names `mainnet`, `preprod` and `preview` and group ids in the bech32 form. Other members of the object are ignored. Example:

```json
{
  "preprod": ["drep_group1flr79cw0kdq0unq2h9znx8qqqq77ufdzhtn0s4x3ajppxnheqamsqcf6dd5"]
}
```
 A proof holds when the response status is 200 and the array of the tool's network contains the `group_id` exactly. Redirects are not followed. Tools MAY show such a group as "website verified" and SHOULD check again at least daily.

### Presentation guidance

This section is not normative, except for the rule on donation targets at its end. It addresses the concentration concern of CPS-0033.

- Show the individual votes and rationales of members first, group pages second.
- Label aggregates as "voting power of affiliated DReps", never as the voting power of the group.
- Distinguish open groups (self-declared affiliation) from permissioned ones (confirmed by the group).
- Show the control and admission policies with their thresholds, and the membership history.
- Show the `join_id` with each membership, so that the approvals, leaves and removals that reference it can be checked by hand.
- Show an admin key as the DRep whose key credential has the same hash, when there is one, and otherwise as the key hash. Show resigned admin keys as resigned.
- Membership changes never change delegations.
- Tools that build admissions should offer to update the control policy to the current member set, since an unchanged policy leaves control with the founders. This works up to 63 keys, the most a flat policy can list within the node limit. A larger group can let its members elect a smaller council and use that council as its policy.
- Show when the profile or a policy last changed, since a captured control policy could change any of them.
- On each membership, show whether the profile or a policy changed after the member joined. Highlight a changed payment address on its own, since funds follow it.
- Show where the stake of a group's payment address delegates its votes, especially when that is a member.
- A group's payment address does not change the disclosure duty of Article II, Section 4.3 of the Constitution in force at the time of writing. A member DRep that receives funds through a group for its work as a DRep discloses them like any other compensation, and tools can say so next to a payment address.
- Lists of groups may hide groups below a minimum number of active members or a minimum voting power of their active members. Above that floor, the default order should not rank groups by voting power, so the list does not steer delegators toward the largest groups. A random order or the founding date are alternatives. A group and a profile cost only a transaction fee, and a single DRep can join any number of its own groups. Distinct members and member voting power are the signals that are expensive to fake. A list can count each DRep toward one group only, for example its oldest active membership, so listed groups never outnumber distinct member DReps. Membership itself stays non-exclusive.
- Payment addresses of groups without a verified website and without members besides the founders SHOULD NOT be promoted as donation targets.

### Indexer limits

Anyone can post label 8416 for the price of a transaction fee. The limits of 64 events, 8 scripts, 64 script nodes and a nesting depth of 8 bound the work per transaction. A payload that is ignored as a whole changes no state and needs no storage beyond a marker, and a `join` only warrants a registration lookup for a credential that ever was a DRep.

- **64 events.** An `approve` takes about 40 bytes, so without a limit a 16 KB transaction could carry several hundred events, each needing a state lookup and a verdict. Founding with a few founders takes under 10 events, and a batch approval of 50 requests still fits. The limit also keeps the event index in one byte for the group id.
- **8 scripts.** Control, admission, a payment script and member scripts of one transaction fit with room left.
- **Nesting depth of 8.** A 16 KB transaction can nest a script several thousand levels deep. A recursive decoder with a default stack would fail where another indexer succeeds, and the two would reach different verdicts.
- **64 nodes.** Real admin policies such as 3 of 5 with a time lock use fewer than 20 nodes, and a policy stays readable for the people asked to sign it. A flat policy lists at most 63 keys.

These limits apply to scripts published in key 2 only. A script DRep's own script follows the ledger's rules.

The transaction size limits policies as well, since every key new to a role signs explicitly. Measured on a local devnet: a `create` with shared 2/3 control and admission policies of 63 keys takes 10.7 KB of the 16 KB limit, two disjoint policies of 40 keys each take 13.5 KB, and two of 50 keys each no longer fit at 16.8 KB. An `update` signed by 42 of 63 keys takes 5.8 KB. A policy can also grow over several updates, where only the new keys sign.

### Versioning

The payload carries a version in key 0. This document defines version 1. A change to the event grammar or to the processing rules MUST define a new version. Indexers of version 1 MUST ignore payloads of any other version. A later version MUST keep processing version 1 payloads by the rules of this document, so groups created under version 1 stay valid, and it defines how its own events interact with them. A later version is defined by its own CIP, which names the version number it uses. Profile fields MAY be added without a new version, since tools ignore fields they do not know.

### Test vectors

[`test-vectors.json`](./test-vectors.json) holds named cases. Each case lists transactions in chain order and the expected state: per group its mode, `seq`, policies, resigned keys per role, profile anchor (URL and hash) and whether it is dissolved, per instance its group, credential, state and close reason, and the valid or invalid verdict of every event. The cases include the decoding limits at and above their bounds, signature-free policies, consent per role, resignation and its event orders, and reference scripts. The reason texts in the vectors are informative only.

## Rationale: How does this CIP achieve its goals?

### Transaction metadata, no tokens or contracts

A group is a list of affiliations with clear authorization rules. Metadata events carry it for the price of a fee, without deposits, and every rule can be checked from the transaction itself.

Other designs were considered:

- **Tokens held by members.** A DRep credential has no address. A token sent to a wallet, or to the payment address a DRep declares in its CIP-0119 document, stays with whoever controls that address. The group cannot take it back when a member leaves or is removed, and the holder can pass it on.
- **A field in the DRep's CIP-0119 document.** It covers the DRep's side, but the group's side has no place there: who the admins are, who approved or removed a member, and when. The register would live half in documents and half on chain. A document URL can disappear, and the anchors of old certificates then point to content nobody can read, so a past membership cannot be checked later. Indexers that fetch at different times or through different gateways can also disagree on the current state, and every change is a DRep update certificate. The field stays useful for discovery, and a DRep can list its groups there in addition.
- **Plutus state.** It is only needed when contracts must consume membership, which no use case requires today. A later treasury protocol can bind to a `group_id` with its own state.

### Own label

Why this CIP uses its own label instead of label 1694: label 1694 is registered for CIP-0100 governance metadata, which are JSON-LD documents. This payload is compact CBOR with its own processing rules, so it takes label 8416, as CIP-0179 surveys took label 17 for the same reason.

### Native scripts and the consent rule

Control is a native script from the first version. A single admin is a 1 of 1 policy that costs a few bytes, and supporting both a plain key and a script would add a second authorization path to every rule. Control and admission are separate policies with their own thresholds, so a group can hand admissions to a wider circle than control over the group itself. A satisfied threshold alone does not show that the other listed keys agreed: a policy like `any [attacker, alice]` would let anyone present a real person as admin. The consent rule makes every listed key sign explicitly when it takes a role, so a group can only show admins who agreed. Admins and members give consent the same way, through `required_signers`, and an admin can withdraw it with `resign` as a member can with `leave`. Day to day admin actions still need only a satisfied policy. A policy that needs no signature would let anyone change or dissolve the group, so indexers reject it instead of leaving the check to tools.

### Exit without permission

`leave` needs only the member's signature and is valid in every group state. A group can lose its keys or change its policies, and a member can still end its affiliation. Removal by the group exists only in permissioned groups, where the group also decides who joins. An open group records self-declared affiliation. Letting it switch to permissioned later would make those declarations look confirmed by the group, so the mode is fixed at `create`.

### Verdicts from the chain alone

Scripts count only when their bytes were published on chain at or before the event that uses them. A cache could otherwise make one indexer accept an event that another rejects. The signer set includes all vkey witnesses, since the ledger verifies them all, while every key that gives consent, as a member, as a newly listed admin or as a resigning admin, must also appear in `required_signers`, so wallets that implement [CIP-0095](../CIP-0095/README.md) show the DRep key to the user before signing. The three decoding layers and the fixed failure effect of each make two independent decoders agree on malformed bytes.

### Staleness

`seq` turns concurrent control changes into a race with one winner, so a group cannot apply two conflicting policy changes that were signed against the same state. A control event carries the `seq` it was signed against, which must equal the group's current `seq`, and the event raises it by one. Two such transactions in one block are ordered by their position, the first applies and the second is stale. An included transaction cannot be replayed, since its inputs are spent. Admission events carry no `seq`, so several approval batches can be collected at the same time.

### Group identifier

The identifier follows the pattern of the CIP-0129 governance action id, a transaction hash followed by an index, with its own prefix. The prefix `drep_group` names what the groups are made of, in the CIP-0005 style of `addr_test` and `cc_hot`, and is registered in CIP-0005 with this CIP. A plain `group` would claim a generic word for one kind of group and leave other kinds, such as groups of stake pools, without an obvious name. The index is one byte as in CIP-0129, since one payload carries at most 64 events.

### Label and use before this CIP

Label 8416 is registered in [CIP-0010](../CIP-0010/README.md) through a separate pull request ([#1317](https://github.com/cardano-foundation/CIPs/pull/1317)), so the label stays reserved while this CIP is in review. It was unused on mainnet, preprod and preview before the reference implementation started. It carries transactions of the reference implementation in the version 1 format, on preprod since November 2026 and on mainnet from the publication of this CIP. Review tightened the version 1 rules before any wider use: explicit signatures for admin consent, consent per role, the rejection of signature-free policies and the `resign` event. Every event published under label 8416 before this change already meets the tightened rules, checked on 2026-11-10 against all label 8416 transactions on mainnet (1 create, 1 join, 1 approve) and preprod (5 create, 3 update, 15 join, 11 approve, 2 leave, 4 dissolve), so no existing group or membership changes its state. Later, review made any shape error ignore the whole payload, limited the anchor URL to 128 bytes and added the close reason `rejected`. None of this changed a published group or membership, checked on 2026-12-08 against all label 8416 transactions on mainnet and preprod. Review also removed the empty array that an open `create` carried in the admission position. One open group on preprod was created with it. Its `create` and its joins are invalid under this text, and the group was founded again in the current form. The display form of group ids changed during review twice, from `group` with a two byte index to `drep_group` with a two byte index and then to `drep_group` with a one byte index. The on-chain refs are unchanged, but every published bech32 id changed, so website proofs must list the new form. Tools MAY accept the earlier forms as input and translate them to the current one. Later versions keep processing version 1 payloads, as [Versioning](#versioning) requires.

### Backward compatibility

This CIP adds a new label and changes nothing in existing standards. Group profiles are CIP-0100 documents and follow the CIP-0119 precedent for `authors`. Profiles published by the reference implementation before this CIP embed their JSON-LD context inline with the namespace of the reference library. Tools read profile fields by their names in `body`, so these profiles and those with the namespace of this CIP are read the same way. The payment script field was renamed from `treasuryScript` to `paymentScript` in review. No anchored profile had set payment addresses at that point, so no published profile uses the old name.

### Open questions

- Groups of stake pools. Pool operators would join with their cold keys, which are usually kept offline, membership would follow pool registration instead of DRep registration, and weight would come from stake instead of DRep voting power. Such groups would need their own consent and lifecycle rules, so they are left to a separate CIP with its own prefix such as `pool_group`.
- Plutus script DReps as members, which would need an authorization path beyond `required_signers` and native scripts.

## Path to Active

### Acceptance Criteria

- [ ] A second indexer, written independently of the reference library by people unaffiliated with the author, DRepTalk or the author's employer, reaches the same groups, instances and verdicts on the test vectors.
- [ ] At least one tool by such an unaffiliated team builds and submits group transactions on mainnet, and shows the signer the group and the member that each event touches before signing.
- [ ] At least one tool by such an unaffiliated team displays groups and memberships following this specification on mainnet.

### Implementation Plan

- [x] Reference library 0.5.0 with the rules of the 2026-11-10 review: resignation per role, explicit consent, signature-free policies, one byte ids, test vectors for these cases.
- [x] Reference library: [drep-groups](https://github.com/katomm/cardano-drep-groups) (TypeScript, Apache-2.0, on npm) with the codec, the processing rules, the test vectors and a conformance suite. It is kept separate from DRepTalk on purpose, as a package without ties to any one product, so other governance tools such as wallets, explorers and governance portals can read and build groups by the same rules.
- [x] Reference implementation: DRepTalk creates and manages groups, collects the signatures of several admins and lists groups. End to end tests on preprod cover founding alone and together, joining, admission with a policy update, leaving and dissolving.
- [x] DRepTalk live on preprod, where all groups are listed at [preprod.dreptalk.com/groups](https://preprod.dreptalk.com/groups/). The mainnet page points to preprod while this CIP is in review. An example group with a full profile, a charter and four members is [Commons Council](https://preprod.dreptalk.com/groups/drep_group1flr79cw0kdq0unq2h9znx8qqqq77ufdzhtn0s4x3ajppxnheqamsqcf6dd5/).

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
