---
CIP: "?"
Title: Token Supply Declarations
Category: Tokens
Status: Proposed
Authors:
    - Dudi Edri <https://github.com/edridudi>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1372
Created: 2026-12-16
License: CC-BY-4.0
---

## Abstract

The ledger defines a native token's total supply as the quantity minted minus the quantity burned. Once a minting policy can no longer be satisfied (most commonly because its time lock has passed), that number is fixed forever, even when part of the supply is provably unspendable or held by the issuer and not in circulation. Today issuers report those amounts by hand to each explorer and data aggregator, and every consumer keeps its own list.

This CIP adds a **supply declaration** to the token policy registration of [CIP-88](https://cips.cardano.org/cip/CIP-88). Signed by the policy's own keys, it names the payment credentials whose holdings of the policy's tokens are not in circulation, and why. One class, *provably unspendable*, carries a proof that any consumer can check on its own. The other classes are issuer statements, authenticated by the policy keys. Consumers compute circulating supply from the chain at the moment they are asked: the declaration names credentials, never amounts.

## Motivation: Why is this CIP necessary?

### Supply that cannot shrink

A policy whose time lock has expired can never burn again. Tokens sent to an unspendable address leave circulation, but the ledger still counts them in total supply, and no standard tells a consumer which addresses are unspendable.
### Fragmented, manual reporting

Issuers submit burn and treasury addresses separately to each aggregator through web forms. The lists drift, are not verifiable, and are not visible on chain.
### No issuer-authenticated channel for supply

CIP-26 and CIP-88 carry name, ticker, decimals and links, but nothing about supply. Holders and dApps cannot tell which large holders the issuer controls.
### Verifiable claims

A holder should be able to verify a "we burned X" claim without trusting the issuer, and should be able to see which addresses the issuer says it controls.

## Specification

### Placement

A supply declaration is a CIP-specific entry in the CIP-88 Registration Payload Object:

- The registration's **Feature Set** (field `2`) MUST include this CIP's number (written `XXXX` below until one is assigned).
- The declaration is the value under key `XXXX` of the **CIP Details** object (field `6`).
- The registration's witnesses, nonce and validation method follow CIP-88 unchanged. Only witnesses that satisfy the signature requirements of the policy's native script count. Time-lock clauses of the policy are ignored for this purpose, as in CIP-88: they govern minting, not registrations.

### Structure (CDDL)

```cddl
supply_declaration = {
  0 : 1,                          ; version
  1 : [* declaration],            ; at most 64 entries
  ? 2 : [* tstr .size (0..64)],   ; optional statement or URL, split into 64-byte strings
}

declaration = {
  0 : class,
  1 : credential,
  ? 2 : [* tstr .size (0..64)],   ; human-readable label
  ? 3 : bytes,                    ; native script CBOR, REQUIRED when class = 0
  ? 4 : uint,                     ; unlock slot, REQUIRED when class = 3
}

credential = [0, bytes .size 28]  ; payment key hash
           / [1, bytes .size 28]  ; payment script hash

class = 0   ; provably unspendable (verifiable)
      / 1   ; issuer treasury
      / 2   ; ecosystem or community fund
      / 3   ; vesting or time-locked, unlocks at field 4
      / 4   ; held by a named partner for a stated program
      / 5   ; reserve backing another representation (bridge, wrapped)
```

### Semantics

#### Credential, not address

A declaration covers every UTxO whose payment credential matches, whatever its stake part. That covers base, enterprise and pointer addresses alike, and stops a holder escaping the declaration by changing stake key.
#### No amounts

A declaration never states a quantity. Consumers read balances from the chain when they compute supply, so a declaration never goes stale.
#### Supersession

Only the registration with the highest valid nonce applies (CIP-88). It replaces the whole list: an entry left out is withdrawn.
#### Class 0 is permanent

A class 0 entry that a consumer has verified SHOULD stay counted even if a later registration leaves it out, because nothing can leave an unspendable credential.

### Verifying class 0 (provably unspendable)

A consumer MUST accept a class 0 entry only when all of the following hold:

1. The credential is a script hash (`[1, h]`).
2. `h = blake2b_224(0x00 || script)`, where `script` is field `3`.
3. `script` is a native script that is unsatisfiable at the slot of the transaction carrying the registration, by these recursive rules:
   - `[5, s]` (`InvalidHereafter s`) is unsatisfiable when `s` is less than or equal to that slot;
   - `[2, []]` (`any` of no scripts) is unsatisfiable;
   - `[1, xs]` (`all`) is unsatisfiable when any member is;
   - `[2, xs]` (`any`) is unsatisfiable when every member is;
   - `[3, n, xs]` (`n of k`) is unsatisfiable when fewer than `n` members are not unsatisfiable;
   - every other script is treated as satisfiable.

Plutus scripts are out of scope for class 0 in this version: whether a Plutus script can ever succeed cannot be decided in general. Consumers MAY recognize individual reviewed always-fail Plutus scripts by their own policy. A class 0 entry that fails verification MUST be ignored, and SHOULD be shown as such.

### Classes 1 to 5 (issuer statements)

These are claims by the policy's key holders. Consumers MAY subtract them from circulating supply and SHOULD label them as declared by the issuer, not as verified. A class 3 entry whose unlock slot has passed SHOULD be counted as circulating.

### Computing supply

For an asset class `a` at slot `t`:

```
total(a)        = minted(a) − burned(a) − relinquished(a)
locked(a, t)    = Σ balance(a, c, t)   over verified class 0 credentials c
declared(a, t)  = Σ balance(a, c, t)   over class 1–5 credentials c (class 3 only before its unlock slot)
circulating(a, t) = total(a) − locked(a, t) − declared(a, t)
```

`relinquished(a)` is the quantity holders removed through a ledger mechanism that takes tokens out of the UTxO set without the minting policy, such as the relinquish field proposed in [PR #1374](https://github.com/cardano-foundation/CIPs/pull/1374). Until such a mechanism is in force, it is zero.

A consumer SHOULD show the parts separately ("total", "provably locked", "held by issuer as declared", "circulating"), so a reader can see what was verified and what was taken on the issuer's word. A declaration applies to every asset name under the policy unless the CIP-88 scope says otherwise.

### Example: GERO

GERO (`10a49b996e2402269af553a8a96fb8eb90d79e9eca79e2b4223057b64745524f`) has the policy native script below. Its hash checks against the policy ID, and its time lock passed at slot 50,991,358 (January 2022), so GERO can never burn again:

```
script: 82018282051a030a10fe8200581c38bff9a8c910b1b4fa9cfc8d498c32e78a924f23714d1fedc09c9ded
        = all [ before 50991358, sig 38bff9a8… ]
blake2b_224(0x00 || script) = 10a49b996e2402269af553a8a96fb8eb90d79e9eca79e2b4223057b6
```

The lock script `[5, 0]` (`before 0`, CBOR `820500`) hashes to `4ec50f2624ba62043bee44448bc9b388fa172e0b73ef94c3ab2f8094`. Its mainnet enterprise address is `addr1w98v2rexyjaxyppmaezyfz7fkwy059ewpde7l9xr4vhcp9qhtzss2`, which already holds unspendable tokens from other projects.

An illustrative registration with one entry of each kind of statement: a provably locked amount, a community fund and a partner program. The issuer credentials are placeholders, and the entries illustrate the format, not an announced plan:

```cbor
{
  867: {
    0: 1,
    1: {
      1: [0, h'10a49b996e2402269af553a8a96fb8eb90d79e9eca79e2b4223057b6',
             [h'82018282051a030a10fe8200581c38bff9a8c910b1b4fa9cfc8d498c32e78a924f23714d1fedc09c9ded']],
      2: [26, XXXX],
      3: [0],
      4: 205900000,
      6: {
        XXXX: {
          0: 1,
          1: [
            { 0: 0,
              1: [1, h'4ec50f2624ba62043bee44448bc9b388fa172e0b73ef94c3ab2f8094'],
              2: ["Example: tokens locked by the issuer"],
              3: h'820500' },
            { 0: 2,
              1: [0, h'<community fund payment key hash>'],
              2: ["Example: community rewards fund"] },
            { 0: 4,
              1: [0, h'<partner payment key hash>'],
              2: ["Example: rewards held by a partner"] }
          ],
          2: ["https://example.com/token-supply"]
        }
      }
    },
    2: [[h'<policy verification key>', h'<ed25519 signature over the payload>']]
  }
}
```

## Rationale: How does this CIP achieve its goals?

### Why build on CIP-88

CIP-88 already gives an on-chain, policy-key-authenticated registration that explorers parse. A supply declaration is one more CIP-specific detail, so no new metadata label or witness scheme is needed.
### Why credentials and not amounts

Amounts go stale with every transfer. The chain already knows the balances, so a declaration only needs to say where to look.
### Why a separate verifiable class

"We burned X" is the claim holders care about most and the easiest to fake. Requiring the script and defining unsatisfiability makes it checkable by anyone, without trusting the issuer or the policy keys.
### Why issuer classes at all

Aggregators already subtract treasury and team holdings on the issuer's word, by form. Putting those statements on chain, signed by the policy keys, makes them public and consistent across consumers. Labelling them as declared keeps them distinct from what was verified.
### Why native scripts only for class 0

Unsatisfiability of a native script can be decided with a few lines of code. For Plutus it cannot.
### Compromised policy keys

Someone holding the keys could declare false treasury entries and distort the reported circulating supply. They cannot fake a class 0 entry, and they could already rewrite the CIP-26 and CIP-88 name and logo today. Keeping the classes apart limits the damage to statements consumers already label as unverified.
### Policies with lost keys

Their issuers cannot register. Class 0 rules depend only on the script, so consumers MAY apply them to well-known unspendable credentials for any policy, declared or not.

### Related Work

[PR #1374](https://github.com/cardano-foundation/CIPs/pull/1374), "Native Asset Black Hole", proposes a ledger change that lets any holder remove native assets from the ledger without the minting policy, and defines total supply as minted minus burned minus relinquished. The two proposals complement each other:

- That CIP removes tokens; this CIP describes where tokens that remain sit and whether they circulate. The supply formula above already subtracts relinquished quantities, so a declaration stays correct if that field is adopted.
- That CIP needs a hard fork; this CIP needs no ledger change and works with the registrations CIP-88 already defines.
- Class 0 entries stay useful with relinquishing in place: they cover tokens already held at unspendable credentials, which nobody can spend in order to relinquish them, including everything sent to such credentials before the hard fork.
- Classes 1 to 5 describe tokens their holders intend to keep, which relinquishing does not address.

## Path to Active

### Acceptance Criteria

- [ ] Token issuers from at least two unrelated organisations publish supply declarations on mainnet, at least one of them using a class 0 entry.
- [ ] At least two consumers from unrelated organisations read declarations and show circulating supply as specified: at least one wallet and at least one explorer or data aggregator, of which at most one is maintained by the author's organisation.
- [ ] A reference verifier for class 0 rules is published with test vectors, including the GERO example, and at least one other implementation agrees with it on every vector.

### Implementation Plan

- [ ] Gero publishes a CIP-88 registration with a supply declaration for GERO.
- [ ] Gero Wallet shows total, locked, declared and circulating supply for tokens that publish a declaration.
- [ ] Seek cooperation from at least one wallet maintained by an unrelated organisation to read and show declarations, to confirm interest beyond Gero.
- [ ] Present the format to explorers and data aggregators that today collect burn and treasury addresses by hand, and invite them to read declarations.
- [ ] A reference verifier (TypeScript) with test vectors for the unsatisfiability rules.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
