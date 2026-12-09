---
CIP: 214
Title: Typed Structured Data Hashing and Signing
Category: Wallets
Status: Proposed
Authors:
    - Adam Valach <avalach84@gmail.com>
    - Midgard Labs <info@midgardlabs.io>
Implementors: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1343
Created: 2026-11-30
License: CC-BY-4.0
---

## Abstract

Cardano's message-signing standard ([CIP-8]) and its wallet binding ([CIP-30] `signData`) sign opaque byte strings. A user asked to sign such a payload sees a hex blob, or at best free-form text. The payload has no enforced structure, no type information, and no binding to the application, network or protocol instance that asked for it. This is the "blind signing" problem that [EIP-712] solved for Ethereum.

This CIP defines how to hash and sign typed, structured data on Cardano. It specifies:

1. a type system for structured messages, including Cardano-specific types such as addresses, script hashes and UTxO references;
2. a deterministic encoding and hashing scheme built on Plutus Data serialisation and Blake2b-256, so that every hash can be recomputed inside a Plutus validator with the `serialiseData` and `blake2b_256` builtins;
3. a domain separator adapted to Cardano's networks (mainnet, preprod, preview and any other network are told apart by network id and network magic), script-hash-based authorisation and eUTxO model, together with how signed messages are carried and checked in UTxO transactions;
4. a single signature scheme: a plain Ed25519 signature over a fixed-length, domain-tagged message, verifiable both off-chain and on-chain with `verifyEd25519Signature`;
5. a JSON representation of typed data and a [CIP-30] extension, `signTypedData`, through which dApps request signatures and wallets display what is being signed.

## Motivation: Why is this CIP necessary?

Signed off-chain messages are a basic building block for decentralised applications: governance and DAO voting, delegated or batched actions, login and ownership proofs, and Layer-2 protocols that collect user authorisations off-chain and settle them on-chain.

On Cardano today the only standard tools for this are:

- **[CIP-8] (Message Signing)**: a COSE-based envelope for signing a single byte string. It standardises the cryptographic envelope but says nothing about what the payload means.
- **[CIP-30] `signData`**: the wallet method that asks a user to sign a CIP-8 payload with the key behind a given address.

Neither provides:

- **Structure and types.** The payload is a byte string. A wallet cannot reliably decode it into named fields, so it shows raw bytes or a free-form string. A user cannot tell a transfer authorisation from a vote or a login challenge.
- **Domain separation.** Two unrelated applications can ask for signatures over byte-identical payloads that mean different things to each of them. A signature produced for one application, network or protocol instance can be replayed against another. [CIP-8] mentions the risk but leaves the solution to each application.
- **A shared, safe hashing convention.** Each application invents its own serialisation. This invites the classic failures of ad hoc cryptographic encodings: ambiguous (non-injective) encodings and type confusion.
- **A clear path to on-chain verification.** A [CIP-8] signature covers a COSE structure whose header contains CBOR text strings, which Plutus Data cannot represent. A validator can only check one by splicing raw bytes together, so each protocol that needs it builds its own fragile verifier.

The results are phishing through deceptive signing prompts, users authorising actions they did not intend, and signatures that cannot safely be reused or verified across dApps, wallets and validators. [EIP-712] solved the same problem on Ethereum and is now ubiquitous there. This CIP brings the same guarantees to Cardano using Cardano's own primitives (Ed25519, Blake2b, Plutus Data and the eUTxO model) instead of copying EVM conventions.

## Specification

The key words "MUST", "MUST NOT", "REQUIRED", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY" and "OPTIONAL" are to be interpreted as described in [RFC 2119].

### Conventions

- `blake2b_256(x)` and `blake2b_224(x)` are the 32-byte and 28-byte Blake2b digests ([RFC 7693]) of the byte string `x`. They are available on-chain as the Plutus builtins `blake2b_256` and `blake2b_224`.
- `serialiseData(d)` is the CBOR serialisation of the Plutus Data value `d`, exactly as produced by the Plutus builtin of the same name. Its rules are restated in [Plutus Data serialisation](#plutus-data-serialisation).
- `‖` is byte-string concatenation. `utf8(s)` is the UTF-8 encoding of the text `s`, with no Unicode normalisation.
- Plutus Data values are written `I n` (integer), `B b` (byte string), `List [d₁, …, dₙ]` and `Constr 0 [d₁, …, dₙ]`.

In outline, a signature is produced as follows:

```
typeHash(T)      = blake2b_256( utf8( encodeType(T) ) )
hashStruct(s)    = blake2b_256( typeHash(typeOf(s)) ‖ serialiseData( List [enc(v₁), …, enc(vₙ)] ) )
domainSeparator  = hashStruct(domain)
signableMessage  = MAGIC ‖ domainSeparator ‖ hashStruct(message)      -- exactly 81 bytes
signature        = Ed25519.sign(signingKey, signableMessage)
```

### Type system

#### Struct types

A **struct type** has a name and an ordered list of one or more **members**. Each member has a name and a type expression.

- Struct names and member names MUST match the identifier grammar `[A-Za-z_][A-Za-z0-9_]*`.
- Member names MUST be unique within a struct.
- A struct name MUST NOT be an atomic type token (see [Core atomic types](#core-atomic-types) and [Cardano semantic types](#cardano-semantic-types)) and MUST NOT match `bytes[0-9]+`.
- The name `CardanoDomain` is reserved for the domain struct (see [Domain separator](#domain-separator)). No other struct may reference it as a member type.

A **type expression** is an atomic type token or a struct name, followed by zero or more array suffixes:

```
type      = base *( "[" [ length ] "]" )
base      = atomic-token / struct-name
length    = %x31-39 *DIGIT                ; a positive decimal integer, no leading zeros
```

`T[]` is an array of any length and `T[n]` is an array of exactly `n` elements. Suffixes nest from left to right: `uint[][3]` is an array of 3 elements, each of which is a `uint[]`. Type expressions contain no whitespace.

Struct types MAY be recursive (a struct may contain arrays of itself, directly or indirectly). Values are always finite trees. A struct type whose members include a non-array reference back to itself has no finite values.

#### Typed data

A **typed message** is an instance of a struct type, the **primary type**, together with the definitions of every struct type it uses. The set of signable typed messages is the set of all instances of all struct types definable under the rules of [Type system](#type-system).

#### Core atomic types

| Token | Meaning | Value range | [`enc`](#enc) |
|---|---|---|---|
| `bool` | boolean | `true` / `false` | `I 1` / `I 0` |
| `int` | integer (Plutus `Integer`) | any integer | `I n` |
| `uint` | non-negative integer | `n ≥ 0` | `I n` |
| `bytes` | byte string | any length | `B b` |
| `bytes1` … `bytes64` | fixed-length byte string | exactly N bytes | `B b` |
| `string` | Unicode text | any length | `B utf8(s)` |

#### Cardano semantic types

These tokens refine the core types with Cardano-specific meaning. Each encodes exactly like its underlying type. A conforming wallet SHOULD validate and display them according to their meaning (see [Display](#display)). They make signing prompts meaningful and let validators reason about fields.

| Token | Meaning | Underlying type / value | `enc` |
|---|---|---|---|
| `address` | Cardano address | the raw address bytes as defined by [CIP-19] (header byte included, no CBOR wrapper) | `B b` |
| `pubkeyhash` | payment or stake key hash | `bytes28` (Blake2b-224 of an Ed25519 public key) | `B b` |
| `scripthash` | script hash | `bytes28` | `B b` |
| `policyid` | minting policy id | `bytes28` | `B b` |
| `assetname` | asset name | `bytes` of length 0 to 32 | `B b` |
| `txid` | transaction id | `bytes32` | `B b` |
| `utxoref` | reference to a transaction output | a transaction id and an output index | `Constr 0 [B txid, I index]` |
| `lovelace` | quantity of lovelace | `uint` | `I n` |
| `posixtime` | POSIX time in milliseconds | `int` | `I n` |
| `slot` | absolute slot number | `uint` | `I n` |

The `utxoref` encoding is the Plutus V3 `TxOutRef` representation, so a validator can compare it directly with an output reference taken from its script context.

Implementations MUST reject a type expression whose base is neither an atomic token listed above nor a struct defined in the typed data. Future versions of this standard MAY add atomic types (see [Versioning](#versioning)).

### `encodeType` and `typeHash`

A single struct type `T` with members `(t₁ n₁), …, (tₖ nₖ)` is written as

```
T(t₁ n₁,t₂ n₂,…,tₖ nₖ)
```

with each type expression `tᵢ` written exactly as declared, a single space between each type and member name, and no other whitespace.

`encodeType(T)` is the encoding of `T`, followed by the encodings of every *other* struct type that `T` references directly or transitively (through members or array element types). These are sorted by name in ascending byte-wise order, and each type appears once. `T` itself is not repeated, even if it is recursive. Atomic and semantic types, including `utxoref`, are never expanded.

```
typeHash(T) = blake2b_256( utf8( encodeType(T) ) )
```

For a given struct type, `typeHash` is a constant. Validators SHOULD embed it as a compile-time constant.

Example:

```
encodeType(Mail) = "Mail(Person from,Person to,string contents)Person(string name,address wallet)"
```

### Encoding values

#### Plutus Data serialisation

All encodings in this standard are Plutus Data values serialised with `serialiseData`. Off-chain implementations MUST produce exactly the bytes that the Plutus builtin produces, as specified in the [Plutus Core specification][plutus-core-spec]. For the subset of Plutus Data this standard uses, that serialisation is:

- **Integer `I n`**:
  - if `0 ≤ n < 2⁶⁴`: CBOR major type 0 with argument `n`;
  - if `−2⁶⁴ ≤ n < 0`: CBOR major type 1 with argument `−1 − n`;
  - if `n ≥ 2⁶⁴`: CBOR tag 2 followed by the byte-string encoding (below) of the minimal big-endian bytes of `n`;
  - if `n < −2⁶⁴`: CBOR tag 3 followed by the byte-string encoding of the minimal big-endian bytes of `−1 − n`.
- **Byte string `B b`**:
  - if `|b| ≤ 64`: a definite-length CBOR byte string;
  - otherwise: an indefinite-length CBOR byte string (`0x5f`), made of definite-length chunks of exactly 64 bytes (the last chunk may be shorter) and terminated by `0xff`.
- **List `List [d₁, …, dₙ]`**: `0x80` if empty; otherwise an indefinite-length CBOR array (`0x9f`), the item encodings, then `0xff`.
- **Constructor `Constr 0 [d₁, …, dₙ]`**: CBOR tag 121 followed by the list encoding of the fields.

Every CBOR head (major type and argument, length or tag) uses the shortest possible form. The serialisation is therefore a deterministic, injective function of the Plutus Data value.

#### `enc`

`enc(v)` maps a member value `v` to a Plutus Data value according to its type:

- **Atomic and semantic types**: as given in the `enc` columns of [Core atomic types](#core-atomic-types) and [Cardano semantic types](#cardano-semantic-types).
- **Struct types**: the 32-byte struct hash: `enc(s) = B hashStruct(s)`.
- **Array types**: the 32-byte hash of the list of element encodings: `enc([e₁, …, eₖ]) = B blake2b_256( serialiseData( List [enc(e₁), …, enc(eₖ)] ) )`. This applies recursively to arrays of arrays.

Encoding nested structs and arrays as fixed 32-byte hashes keeps hashing compositional. The hash of a struct depends only on its own contents, never on where it appears. It also lets a validator check a single struct without rebuilding the whole message.

#### `encodeData` and `hashStruct`

For a struct instance `s` of type `T` with member values `v₁, …, vₙ` in declaration order:

```
encodeData(s) = serialiseData( List [enc(v₁), …, enc(vₙ)] )
hashStruct(s) = blake2b_256( typeHash(T) ‖ encodeData(s) )
```

`typeHash(T)` contributes its raw 32 bytes. Because every hash is prefixed with the type hash, `encodeData` only needs to be injective within a single type.

### Domain separator

```
domainSeparator = hashStruct(domain)
```

where `domain` is an instance of the struct type `CardanoDomain`. The typed data MUST declare `CardanoDomain` in `types` using a subset of the fields below, **in the order listed and with exactly the types listed**. The fields `name`, `networkId` and `networkMagic` are REQUIRED. A protocol includes the other fields only if they are meaningful for its signing domain. Omitted fields are absent from both the type declaration and the domain value.

| # | Field | Type | Meaning |
|---|---|---|---|
| 1 | `name` | `string` | REQUIRED. Human-readable name of the signing domain (the dApp or protocol). |
| 2 | `version` | `string` | The current major version of the signing domain. Signatures from different versions are not compatible. |
| 3 | `networkId` | `uint` | REQUIRED. The Cardano network id: `1` for mainnet, `0` for every other network. This is the same value carried in address headers and returned by [CIP-30] `getNetworkId`. |
| 4 | `networkMagic` | `uint` | REQUIRED. The network magic of the network the signature is for (see [Network separation](#network-separation)). Together with `networkId` it replaces EIP-712's `chainId`. |
| 5 | `verifyingScriptHash` | `scripthash` | Hash of the Plutus script expected to verify the signature. The analogue of EIP-712's `verifyingContract`. |
| 6 | `verifyingAddress` | `address` | An address associated with the domain, for protocols that bind to an address rather than a bare script hash. |
| 7 | `anchorUtxo` | `utxoref` | A UTxO that uniquely identifies one *instance* of a protocol, for example the output consumed to mint a thread token, or an L2's genesis output (see [Protocol-instance separation](#protocol-instance-separation)). |
| 8 | `policyId` | `policyid` | A minting policy that identifies the domain, for token-scoped protocols. |
| 9 | `salt` | `bytes32` | A disambiguating salt of last resort. |

#### Network separation

Every domain names its network twice: `networkId` (as in addresses) and `networkMagic` (the identifier nodes use in their handshake, which differs between test networks). The values for the public networks are:

| Network | `networkId` | `networkMagic` |
|---|---|---|
| Mainnet | `1` | `764824073` |
| Preprod | `0` | `1` |
| Preview | `0` | `2` |
| Any other network (for example a private or local test network) | `0` | that network's magic |

Rules:

- `networkId` MUST be `1` if `networkMagic` is `764824073`, and `0` otherwise. Implementations MUST reject a domain that breaks this rule.
- A wallet MUST reject a request whose `networkId` or `networkMagic` differs from the network it is connected to (see [Wallet requirements](#wallet-requirements)).

Both fields are part of `domainSeparator`, so the same message signed for mainnet, preprod and preview produces three different `signableMessage`s. A signature collected on one network can never verify for another. The `domainSeparationExamples` in the test vectors show this concretely.

#### Protocol-instance separation

`verifyingScriptHash`, `verifyingAddress` and `policyId` separate *protocols*. In the eUTxO model, many instances of the same protocol often run the same script, for example two pools, two DAOs or two L2 heads. `anchorUtxo` separates *instances*. It names an output that was consumed when the instance was created, typically the output spent to mint the instance's unique thread token. The ledger guarantees that an output can be spent only once, so no other instance can have the same anchor. A protocol whose instances share a script SHOULD include `anchorUtxo`. [Use in transactions](#use-in-transactions) describes how validators obtain these values.

### Signable message and signature

```
MAGIC           = utf8("CardanoTypedData") ‖ 0x01           -- 17 bytes: 43617264616e6f54797065644461746101
signableMessage = MAGIC ‖ domainSeparator ‖ hashStruct(message)
```

`signableMessage` is always exactly 81 bytes. Its final `MAGIC` byte is the version of this standard (see [Versioning](#versioning)).

The signature is a plain Ed25519 signature ([RFC 8032]) over `signableMessage`:

```
signature = Ed25519.sign(signingKey, signableMessage)       -- 64 bytes
```

The `signingKey` is the private key of the credential that the signer's address names:

- for an address with a key-hash payment credential, the payment key;
- for a reward (stake) address with a key-hash stake credential, the stake key.

Wallets that use BIP32-Ed25519 extended keys produce standard Ed25519 signatures. These verify under any [RFC 8032] verifier and under `verifyEd25519Signature`.

`signableMessage` is never pre-hashed before signing. This standard defines exactly one signature scheme.

### Verification

A signature consists of the 64-byte `signature` and the signer's 32-byte Ed25519 public key `key`. A verifier holding the typed data:

1. MUST validate the typed data (see [Validation](#validation)) and recompute `signableMessage` itself. It MUST NOT trust a `signableMessage`, hash or encoding supplied by the signer or a third party.
2. MUST check that `Ed25519.verify(key, signableMessage, signature)` succeeds.
3. MUST check that `blake2b_224(key)` equals the credential hash it expects the signer to have, for example the payment credential of the claimed signer address.
4. MUST apply its own application-level replay protection (see [Security considerations](#security-considerations)).

#### On-chain verification

A validator verifies a signature using only builtins. The type hashes and, when the domain is fixed, the whole `domainSeparator` are compile-time constants:

```
-- redeemer provides: the message fields, key (32 bytes), signature (64 bytes)
messageHash     = blake2b_256( TYPE_HASH ‖ serialiseData( listData [ …enc(fields)… ] ) )
signableMessage = MAGIC ‖ DOMAIN_SEPARATOR ‖ messageHash
require  blake2b_224(key) == expectedKeyHash
require  verifyEd25519Signature(key, signableMessage, signature)
```

Each nested struct or array adds one `serialiseData` and one `blake2b_256` call.

#### Use in transactions

This standard defines *what* is signed. This section defines how a signed message is carried in a Cardano transaction and checked by a validator. Protocols SHOULD follow it so that validators, SDKs, indexers and batchers interoperate.

**Flow.**

```
 1. dApp ──TypedData──▶ wallet         user reviews the decoded message and approves
 2. wallet ──{signature, key}──▶ dApp  no transaction is signed and no funds move
 3. anyone builds the transaction:     the user, a batcher or a relayer
      redeemer of the verifying script = SignedMessage { message, key, signature }
 4. validator: decode redeemer → rebuild signableMessage → check key binding → verify signature
               → check the transaction does exactly what the message authorises
               → enforce replay protection
```

The signer does not need to sign the transaction. Authorisation comes from the typed-data signature, not from a transaction witness, so any party can submit it (a meta-transaction). Validators MUST NOT assume the signer's key is among the transaction's required signers.

**Carrying the message.** A signed message is passed to the verifying script in its redeemer. This works for any script purpose: spending, minting, withdrawing, certifying, voting or proposing. A protocol MAY instead store a signed message in the datum of an output, for later consumption by another transaction. The RECOMMENDED representation is:

```
SignedMessage = Constr 0 [ message, key, signature ]
  message   : the message in carried form (below)
  key       : B (32-byte Ed25519 public key)
  signature : B (64-byte signature)
```

The **carried form** of a value is the Plutus Data that PlutusTx and Aiken derive for an equivalent record type, so the redeemer decodes directly into the protocol's own types:

| Type | Carried form |
|---|---|
| struct | `Constr 0 [carried(v₁), …, carried(vₙ)]`, members in declaration order |
| `T[]`, `T[n]` | `List [carried(e₁), …]` |
| `bool` | `Constr 0 []` for false, `Constr 1 []` for true |
| every other atomic or semantic type | the same as `enc` (see [Core atomic types](#core-atomic-types) and [Cardano semantic types](#cardano-semantic-types)) |

The carried form is *not* what is hashed. The validator converts it to `enc` while hashing: a carried struct becomes `B hashStruct(…)`, a list becomes `B blake2b_256(serialiseData(List […]))`, and a boolean becomes `I 0` or `I 1`. A protocol MAY define its redeemer to carry a nested struct or array as its 32-byte `enc` hash instead of its contents, when the validator does not need to inspect it. This saves transaction size.

**Obtaining the domain separator.**

- If every domain field is known when the script is compiled, `domainSeparator` is a constant.
- A script cannot contain its own hash as a constant. A validator that uses `verifyingScriptHash` or `verifyingAddress` for itself reads its own hash from the script context (for example the payment credential of the input being spent, or its own minting policy id). It then hashes the domain on-chain, at the cost of one more `serialiseData` and `blake2b_256`.
- `anchorUtxo` is typically a script parameter (the output consumed when the instance was created), or read from the datum of the instance's state UTxO.

**Binding the key.** The validator MUST check `blake2b_224(key)` against a credential it trusts, for example:

- the owner key hash in the datum of the UTxO being spent;
- the payment credential of an address in the message itself (for example `Order.maker`);
- a key hash read from a reference input.

**Replay protection in the eUTxO model.** The validator MUST make each signed authorisation usable only as intended (see [Security considerations](#security-considerations)). It can use one or more of these patterns:

| Pattern | Message field | Validator check |
|---|---|---|
| One-shot | a `utxoref` | the transaction spends that UTxO. Because the ledger lets an output be spent only once, the signature is usable once. No extra state is needed. |
| Nonce | a `uint` nonce | the nonce equals the counter in the protocol's state datum, and the continuing output increments it |
| Expiry | a `posixtime` deadline | the upper bound of the transaction's validity interval is at or before the deadline |
| Consumed set | (none) | `hashStruct(message)` is not yet in the protocol's on-chain set (for example a sorted list or Merkle root), and is added to it |

**Several signatures.** A redeemer MAY carry a list of `SignedMessage`s, for example votes or batched orders. Each is verified independently, and `domainSeparator` needs to be computed only once.

**Example.** The `order` test vector is a limit order on preprod. The maker signs the `Order` typed data. A batcher builds a transaction that:

- spends the maker's funds from the DEX script, with the `SignedMessage` in the redeemer;
- spends the UTxOs listed in `inputs` (one-shot replay protection);
- pays `want` to `maker`;
- sets its validity interval to end at or before `expiry`.

The validator:

- rebuilds `signableMessage` with the DEX's domain separator;
- checks that `blake2b_224(key)` is the payment credential of `maker` and that the signature verifies;
- checks the payment, the spent inputs and the validity interval.

### JSON representation

dApps and wallets exchange typed data as a JSON object, `TypedData`. It mirrors [EIP-712]'s `TypedData`.

#### Structure

```json
{
  "types": {
    "CardanoDomain": [
      { "name": "name", "type": "string" },
      { "name": "version", "type": "string" },
      { "name": "networkId", "type": "uint" },
      { "name": "networkMagic", "type": "uint" },
      { "name": "verifyingScriptHash", "type": "scripthash" }
    ],
    "Person": [
      { "name": "name", "type": "string" },
      { "name": "wallet", "type": "address" }
    ],
    "Mail": [
      { "name": "from", "type": "Person" },
      { "name": "to", "type": "Person" },
      { "name": "contents", "type": "string" }
    ]
  },
  "primaryType": "Mail",
  "domain": {
    "name": "Ada Mail",
    "version": "1",
    "networkId": 1,
    "networkMagic": 764824073,
    "verifyingScriptHash": "cdc51e04df1ff7804fda9d39d1f66e513c152d32c62611d9fafab621"
  },
  "message": {
    "from": { "name": "Alice", "wallet": "addr1vy6aahffs2sreuu70h8q8jpen98lmmpwc6cy788j6s8xrgcpajqhn" },
    "to": { "name": "Bob", "wallet": "addr1vxtha7e44d3p6wwmade8fmrhjk35wz8lf5j6qxsa7pxp7fcau533v" },
    "contents": "Hello, Bob!"
  }
}
```

- `types` maps each struct name to its ordered member list. It MUST contain `CardanoDomain`.
- `primaryType` names the struct type of `message`. It MUST NOT be `CardanoDomain`.
- `domain` is the value of the `CardanoDomain` struct.
- `message` is the value of the primary type.

#### Value representation

| Type | JSON representation |
|---|---|
| `bool` | `true` or `false` |
| `int`, `posixtime` | an integer JSON number with absolute value at most 2⁵³ − 1, or a string of decimal digits matching `-?(0\|[1-9][0-9]*)` (but not `"-0"`). Values outside the JSON-number range MUST use the string form. |
| `uint`, `lovelace`, `slot` | as `int`, and non-negative |
| `bytes`, `bytesN`, `pubkeyhash`, `scripthash`, `policyid`, `txid`, `assetname` | a hexadecimal string with an even number of digits (case-insensitive, no `0x` prefix), of the length the type requires |
| `string` | a JSON string. Its UTF-8 encoding is used unchanged, with no normalisation. Strings containing unpaired surrogates are invalid. |
| `address` | a [CIP-5] bech32 string with prefix `addr`, `addr_test`, `stake` or `stake_test`, or a hexadecimal string of the raw address bytes. The address MUST satisfy the address rules below. |
| `utxoref` | an object `{ "txId": <64 hex digits>, "index": <uint> }` |
| `T[]`, `T[n]` | a JSON array of values of `T`; for `T[n]`, exactly `n` of them |
| struct | a JSON object with exactly the declared member names |

**Address rules.** In the raw bytes of an `address` value, the high nibble of the header byte is the address type and the low nibble is the network id ([CIP-19]). An `address` value is valid only if:

- the address type is 0–7, 14 or 15. Byron addresses (type 8) and the unassigned types 9–13 are invalid;
- the network id is 0 or 1;
- a base address (types 0–3) is exactly 57 bytes, and an enterprise or reward address (types 6, 7, 14, 15) is exactly 29 bytes;
- a pointer address (types 4, 5) is the header and a 28-byte credential, followed by exactly three [CIP-19] variable-length natural numbers (slot, transaction index, certificate index) and nothing else. Each number uses its shortest form, so its first byte is not `0x80`;
- in bech32 form, the checksum is a valid Bech32 checksum (not Bech32m; the 90-character limit of [BIP-173] does not apply), and the prefix matches the header: `addr` for types 0–7 and `stake` for types 14 and 15, with the suffix `_test` exactly when the network id is 0.

These rules check structure only. Whether an address belongs to the domain's network is a display matter (see [Display](#display)).

#### Validation

Implementations MUST reject typed data that fails any of these checks:

1. The top-level object has exactly the members `types`, `primaryType`, `domain` and `message`.
2. Every struct definition is well-formed (see [Struct types](#struct-types)), and every type expression is well-formed and refers to an atomic token or a defined struct.
3. `CardanoDomain` is present and complies with [Domain separator](#domain-separator), including the network rule of [Network separation](#network-separation). `primaryType` names a defined struct other than `CardanoDomain`.
4. `domain` and `message`, and every nested struct value, have exactly the declared members. No member is missing and none is extra.
5. Every value has the representation and range its type requires (see [Value representation](#value-representation)).

Struct definitions not reachable from `primaryType` or `CardanoDomain` do not affect any hash, but MUST still be well-formed.

#### JSON Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "TypedData",
  "type": "object",
  "properties": {
    "types": {
      "type": "object",
      "propertyNames": { "pattern": "^[A-Za-z_][A-Za-z0-9_]*$" },
      "additionalProperties": {
        "type": "array",
        "minItems": 1,
        "items": {
          "type": "object",
          "properties": {
            "name": { "type": "string", "pattern": "^[A-Za-z_][A-Za-z0-9_]*$" },
            "type": { "type": "string", "pattern": "^[A-Za-z_][A-Za-z0-9_]*(\\[([1-9][0-9]*)?\\])*$" }
          },
          "required": ["name", "type"],
          "additionalProperties": false
        }
      },
      "required": ["CardanoDomain"]
    },
    "primaryType": { "type": "string", "pattern": "^[A-Za-z_][A-Za-z0-9_]*$" },
    "domain": { "type": "object" },
    "message": { "type": "object" }
  },
  "required": ["types", "primaryType", "domain", "message"],
  "additionalProperties": false
}
```

The schema checks shape only. The rules in [Validation](#validation) still apply.

### Wallet API

This CIP defines a [CIP-30] extension. Following CIP-30's extension rules, a dApp requests it with `cardano.{walletName}.enable({ extensions: [{ cip: XXXX }] })`, where `XXXX` is the number assigned to this CIP, and calls it under the `cipXXXX` namespace of the returned API object.

#### `api.cipXXXX.signTypedData(addr: Address, typedData: TypedData): Promise<TypedDataSignature>`

- `addr`: the address whose key should sign, in the same format [CIP-30] `signData` accepts.
- `typedData`: a `TypedData` object (see [JSON representation](#json-representation)).

```ts
type TypedDataSignature = {
  signature: string; // hex, 64-byte Ed25519 signature over signableMessage
  key: string;       // hex, 32-byte Ed25519 public key of the signing key
};
```

Errors are the [CIP-30] error types:

- `APIError` with code `InvalidRequest`: `typedData` fails validation (see [Validation](#validation)), or `domain.networkId` or `domain.networkMagic` does not match the wallet's active network.
- `DataSignError` with code `AddressNotPK`: `addr` has a script credential where a key credential is needed.
- `DataSignError` with code `ProofGeneration`: the wallet does not control the key for `addr`.
- `DataSignError` with code `UserDeclined`: the user declined to sign.

#### Wallet requirements

A conforming wallet MUST:

1. Validate `typedData` (see [Validation](#validation)) and reject it if invalid.
2. Reject the request if `domain.networkId` or `domain.networkMagic` differs from the wallet's active network.
3. Compute `signableMessage` itself from `typedData`, as specified from [`encodeType` and `typeHash`](#encodetype-and-typehash) through [Signable message and signature](#signable-message-and-signature).
4. Display the decoded `domain` and `message` to the user, as described in [Display](#display), before asking for approval. It MUST NOT present only a hash or the raw `signableMessage`.
5. Sign `signableMessage` as specified in [Signable message and signature](#signable-message-and-signature), and only after the user approves.

#### Display

A wallet MUST show the domain `name`, the network (by name, such as "Mainnet", "Preprod" or "Preview", when `networkMagic` is a known value), and every domain field present. It MUST show the message as a structure of named fields, including nested structs and arrays. A wallet SHOULD:

- render `address` values in bech32 and warn if an address belongs to a network other than `domain.networkId`;
- render `lovelace` as ADA, `posixtime` as a calendar date and time, `slot` as a slot number (and MAY add its approximate time), and `utxoref` as `txId#index`;
- render `string` values so that control characters, invisible characters and mixed-script confusables are visible;
- highlight `verifyingScriptHash`, `verifyingAddress` and `policyId`, and warn when they are unknown to the wallet;
- offer a raw JSON view of the request.

Hardware wallets and other devices that cannot display the full message MUST NOT sign unless the user has explicitly enabled a blind-signing mode on the device. In that mode the device MUST display `domainSeparator` and `hashStruct(message)`. A wallet that sends a request to such a device MUST display both values alongside the decoded `domain` and `message`, so the user can match them against the device. Because `domainSeparator` is constant for a given domain, applications SHOULD publish it so users and wallets can recognise it independently.

### CDDL

The following [CDDL][RFC 8610] describes the Plutus Data that `encodeData` serialises. It uses the ledger's definitions of `bounded_bytes` and `big_int` from the Conway CDDL. The byte-level rules of [Plutus Data serialisation](#plutus-data-serialisation) (indefinite-length lists, chunked byte strings, shortest heads) take precedence over CDDL, which cannot express them.

```cddl
; encodeData(s) = serialiseData( List [enc(v1), ..., enc(vn)] )
encoded_struct = [+ member]

member = int_member / bytes_member / utxoref_member

; bool, int, uint, lovelace, posixtime, slot
int_member = big_int                         ; int / #6.2(bounded_bytes) / #6.3(bounded_bytes)

; bytes, bytesN, string, address, pubkeyhash, scripthash, policyid,
; assetname, txid, and 32-byte struct / array hashes
bytes_member = bounded_bytes

; utxoref = Constr 0 [B txid, I index]
utxoref_member = #6.121([txid : bytes .size 32, index : uint])

; enc of an array is the hash of serialiseData of:
encoded_array = [* member]

; RECOMMENDED redeemer (or datum) carrying a signed message (see "Use in transactions")
signed_message = #6.121([ message   : plutus_data,       ; carried form of the message
                          key       : bytes .size 32,
                          signature : bytes .size 64 ])
```

### Versioning

This standard is versioned by the final byte of `MAGIC`, currently `0x01`. Any change that alters `signableMessage` for an existing typed message MUST increment it. This includes changes to `encodeType`, `enc`, the serialisation rules, the domain fields, `MAGIC`, or the meaning of an existing type token. Signatures under different versions then never collide.

Purely additive changes, such as new atomic type tokens or new optional `CardanoDomain` fields appended after `salt`, do not change existing signatures and do not require a version change. Adding a REQUIRED `CardanoDomain` field, or making an existing field REQUIRED, makes existing typed data invalid and MUST increment the version. Wallets and verifiers MUST reject typed data that uses a token or field they do not implement.

| Version | Description |
|---|---|
| `0x01` | Initial version. |

### Test vectors

The [`test-vectors/`](./test-vectors/) directory contains:

- [`vectors.json`](./test-vectors/vectors.json): four valid vectors, twenty-six invalid ones, and domain-separation examples.
  - Each valid vector has the typed data, every `encodeType` and `typeHash`, a trace of every `hashStruct` and array hash with its serialised preimage, `domainSeparator`, `messageHash` (`hashStruct(message)`), `signableMessage` and the signature.
  - Each invalid vector has typed data that implementations MUST reject. The error names are informative.
  - The `domainSeparationExamples` take one message and put it in five domains: mainnet, preprod, preview, and two instances anchored at different UTxOs. The message hash stays the same while the domain separator differs each time.
- [`generate.py`](./test-vectors/generate.py): a dependency-free Python reference implementation that regenerates and self-checks the vectors (`python3 generate.py --check`).

The vectors cover every domain field, every atomic type, integers that need CBOR tags 2 and 3, a byte string longer than 64 bytes, nested, empty and fixed-length arrays, non-ASCII text, and a recursive struct type. Every serialised preimage has been checked against the Haskell Plutus Data encoder (via `cardano-cli`), and every signature against an independent Ed25519 implementation.

The signing keys are the public test keys of [RFC 8032] §7.1 (TEST 1 for `alice`, TEST 2 for `bob`). They MUST NOT be used for anything else.

#### Worked example: `mail`

Typed data: as in [Structure](#structure), signed by `alice`.

```
alice publicKey          d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a
alice keyHash            35dedd2982a03cf39e7dce03c839994ffdec2ec6b04f1cf2d40e61a3

encodeType(CardanoDomain) = CardanoDomain(string name,string version,uint networkId,uint networkMagic,scripthash verifyingScriptHash)
encodeType(Person)        = Person(string name,address wallet)
encodeType(Mail)          = Mail(Person from,Person to,string contents)Person(string name,address wallet)

typeHash(CardanoDomain)  0389277347591cdecf6a594c40a55b9b929e648fa74378dd3c83233b93d5d53b
typeHash(Person)         dfa601ec5c000e4db5ff3b28f00636a0da51fa298b40d622bc27b141721f48e1
typeHash(Mail)           ad50c5935acea6be29b28a7d90a9a0b6b86eff834c636296d0f45b80211e47cb

encodeData(domain)       9f48416461204d61696c4131011a2d964a09581ccdc51e04df1ff7804fda9d39d1f66e513c152d32c62611d9fafab621ff
domainSeparator          dcc42e3f11c4b36c32a9bd1f80c6944d47f0bc314606b8a536f689d151d2a0e9

encodeData(from)         9f45416c696365581d6135dedd2982a03cf39e7dce03c839994ffdec2ec6b04f1cf2d40e61a3ff
hashStruct(from)         817e201cc844b946a3668d904b256ee16b14eb60e6ee948135024ffcccc8a06f

encodeData(to)           9f43426f62581d61977efb35ab621d39dbeb7274ec7795a34708ff4d25a01a1df04c1f27ff
hashStruct(to)           c7d2d66ba6fc903839a731d14a25100711940df3cb3cfc03583e67bda695290a

encodeData(message)      9f5820817e201cc844b946a3668d904b256ee16b14eb60e6ee948135024ffcccc8a06f
                           5820c7d2d66ba6fc903839a731d14a25100711940df3cb3cfc03583e67bda695290a
                           4b48656c6c6f2c20426f6221ff
hashStruct(message)      c5c2b19872819fbfba2a7dae33565715a1c33da3a8cbdff80fb8c0f5eac53b3d

signableMessage          43617264616e6f54797065644461746101
                         dcc42e3f11c4b36c32a9bd1f80c6944d47f0bc314606b8a536f689d151d2a0e9
                         c5c2b19872819fbfba2a7dae33565715a1c33da3a8cbdff80fb8c0f5eac53b3d

signature                693ece2a50bada72cd406cc56a59add3cdf63021aef7c05701227ed495065075
                         50e87b9270b833592b4a71f4ab31b9ebc0a6f32c1ec90f4c40460ad032384b0e
```

#### Summary of the other valid vectors

| Vector | Network | `domainSeparator` | `hashStruct(message)` |
|---|---|---|---|
| `order` | preprod | `0b8bcc5ab1101d7dea11672fa6053a2bbae2a7e6f7be47cd4401a62057cf3a93` | `aca7bc3bf32a0de296229e3e9c4d07f2ec63ec2c6c71d21da7e5e71dc71379f6` |
| `login` | preview | `ff02892c42476b554116ebbbc019675972372eb528b3bacc0aad4e349cbd828a` | `a1dcf63b01097403f543ba50560994624984e2374280d5cacfbecac5a38ee885` |
| `recursive` | mainnet | `f6d7cebcee3693d3b761d7b2e146e5092b7aed38d8b6c05891c11594dd4752ae` | `290999a72d6df571ed5229971a1f361893deb9781ae470579a0611afd4cb95c0` |

#### Domain separation examples

The `mail` message (`hashStruct(message)` = `c5c2b198…53b3d`) in five domains:

| Domain | `domainSeparator` |
|---|---|
| mainnet (`networkId` 1, `networkMagic` 764824073) | `dcc42e3f11c4b36c32a9bd1f80c6944d47f0bc314606b8a536f689d151d2a0e9` |
| preprod (`networkId` 0, `networkMagic` 1) | `e73a20ab0e1083194dd312f55fb1dfb9edf99a06635e32264f42a98ad836ddf0` |
| preview (`networkId` 0, `networkMagic` 2) | `9ffd6c7f80839cc894035e35bd5d17b9d29dc2245f1b8079c8b72d6fd11bee8b` |
| mainnet, instance anchored at output #0 | `72e194d5e6e3b39011ec02df87ca3e5b6280fe6fda443b6002f5f84120fbc4b0` |
| mainnet, instance anchored at output #1 | `f815b8f613655fde6054ea598a1b6a8551e2676b8c574e92906c6118b81265d5` |

### Security considerations

- **Replay protection.** Replay across *domains* is prevented by the standard itself. `domainSeparator` commits to the network (`networkId` and `networkMagic`, [Network separation](#network-separation)), the protocol (`verifyingScriptHash`, `verifyingAddress`, `policyId`) and the instance (`anchorUtxo`, [Protocol-instance separation](#protocol-instance-separation)), so a signature verifies in exactly one domain. Replay *within* a domain is the application's responsibility, as with [EIP-712]. This standard secures *what* is signed, not *how often* it may be acted on. Applications MUST reject duplicate messages or make the authorised action idempotent, using the patterns of [Use in transactions](#use-in-transactions): one-shot UTxO references, nonces, expiry, or a consumed set.
- **Type safety.** A signature commits to the *type* of the message, not just its bytes:
  - every struct hash is prefixed with `typeHash`, which covers the struct's name, every member's name and type, and every referenced struct type. A signature for one type cannot be reinterpreted as another type, and renaming, reordering or retyping a member changes every hash that depends on it;
  - every value is checked against its declared type before encoding (see [Validation](#validation)): integer ranges, byte lengths, address well-formedness and exact struct members. There are no implicit conversions (no booleans from integers, no integers from non-integral numbers), and unknown types and fields are rejected rather than ignored;
  - semantic types (see [Cardano semantic types](#cardano-semantic-types)) let a wallet validate and display a field by its meaning, for example an address's network or a hash's length, rather than as opaque bytes;
  - on-chain, validators SHOULD decode the redeemer into the protocol's own types (see [Use in transactions](#use-in-transactions)) and fail on any mismatch.

  Implementations MUST treat any validation failure as fatal. They MUST NOT repair, coerce or partially sign typed data.
- **Messages cannot be confused with transactions.** The keys used here also sign transactions. Transaction witnesses sign 32-byte transaction-body hashes, and [CIP-8] signs a COSE `Sig_structure` (a CBOR array, first byte `0x84`). `signableMessage` is 81 bytes long and begins with the ASCII bytes of `MAGIC`, so it can equal neither. A signature under this standard therefore cannot be a valid transaction witness or CIP-8 signature, and vice versa, unless Ed25519 itself is broken. Other specifications that sign raw messages with wallet keys SHOULD avoid 81-byte messages beginning with `MAGIC`.
- **No caller-supplied bytes.** All of the above holds only because the wallet builds `signableMessage` itself from the typed data it displays. A wallet MUST NOT offer, for the same keys, any interface that signs raw bytes supplied by a dApp. Such an interface would let a dApp obtain a signature on any `signableMessage` while the user sees something else.
- **No blind signing.** Showing only a hash reintroduces the problem this standard exists to remove (see [Wallet requirements](#wallet-requirements) and [Display](#display)).
- **Recompute, never trust, the encoding.** Verifiers MUST rebuild every encoding and hash from the typed data. Accepting a preimage from the signer breaks the injectivity argument.
- **Text is signed as bytes.** Strings are not normalised. Two strings that look identical but differ in code points produce different signatures, and an attacker may use look-alike text to mislead. Wallets SHOULD make such differences visible (see [Display](#display)).
- **Binding keys to identities.** A signature proves control of `key`. Verifiers MUST check that `blake2b_224(key)` is the credential they expect (see [Verification](#verification)). Otherwise any key's signature would be accepted.
- **Networks are always distinguished.** `networkMagic` is required, so preprod, preview and any other network get different domain separators even though they all use `networkId = 0` (see [Network separation](#network-separation)).
- **Front-running.** When a signature is submitted for on-chain use, anyone who sees it can submit it first. Protocols MUST be designed so that this is harmless, as in [EIP-712].
- **Resource limits.** Typed data can be arbitrarily large or deeply nested. Wallets MAY reject requests that exceed reasonable size or nesting limits. Every hash can be computed incrementally, which helps memory-constrained devices.

## Rationale: How does this CIP achieve its goals?

### Design goals

The goals are those of [EIP-712], adapted to Cardano:

1. a user can see exactly what they are signing, and for whom;
2. a signature is valid only in the domain (application, network, protocol instance) it was made for;
3. there is one deterministic, injective encoding, so a signature corresponds to exactly one typed message;
4. any signature can be verified both off-chain and inside a Plutus validator;
5. existing Cardano primitives are reused and no new cryptography is introduced.

### One signature scheme, and why not CIP-8 / COSE

A tempting design would offer two profiles: one wrapping the message in a [CIP-8] COSE envelope, so wallets could reuse their `signData` code, and one signing raw bytes for on-chain use. This CIP defines only the second, for three reasons.

- **On-chain verification must be first-class.** Verifying a COSE signature in Plutus means rebuilding the COSE `Sig_structure`, including a protected header that contains a CBOR text-string key (`"address"`). Plutus Data cannot represent text strings, so a validator would have to splice raw CBOR bytes together. That is expensive and easy to get wrong. A raw Ed25519 signature over a fixed 81-byte message is checked with one `verifyEd25519Signature` call.
- **One message, one signature.** With two profiles, the same typed message has two incompatible valid signatures, chosen by the dApp. Every verifier must handle both, and every request carries an extra field to get wrong. [EIP-712] has exactly one scheme, which is part of why it was adopted so widely.
- **Wallets must implement this standard anyway.** Rendering typed data safely needs new wallet code under any design (see [Wallet API](#wallet-api)). Reusing the CIP-8 envelope saves wallets very little and costs every verifier on-chain complexity. Wallets should adopt this standard. The standard should not bend to existing wallet functions.

### Signing the message, not its hash

Ed25519 hashes its input internally, so pre-hashing `signableMessage` adds nothing cryptographically. Signing the 81-byte message directly gives *structural* separation from transaction signing. Transaction witnesses always sign exactly 32 bytes, so no transaction can share a message with this standard. With a 32-byte pre-hash, the separation would instead depend on collision resistance. On-chain, verifying an 81-byte message costs about the same as verifying 32 bytes.

### Plutus Data serialisation rather than deterministic CBOR

[RFC 8949] deterministic CBOR (definite-length items, as in [CIP-21]) is not what `serialiseData` produces. The Plutus builtin uses indefinite-length lists and chunks byte strings longer than 64 bytes. A validator cannot efficiently produce RFC 8949 deterministic encodings, but it can call `serialiseData`. Defining the encoding as `serialiseData` of a Plutus Data value makes each `hashStruct` exactly one `serialiseData` plus one `blake2b_256` on-chain. Off-chain, it reuses the Plutus Data encoders that every Cardano library and many wallets already ship. The serialisation is fully determined by the Plutus Core specification, so it is deterministic and injective.

For the `mail` vector, rebuilding the whole message and verifying the signature in the Plutus V3 machine costs about 82 million CPU steps and 18.5 thousand memory units. Doing the same from a redeemer, including decoding it into record types (see [Use in transactions](#use-in-transactions)), costs about 103 million CPU steps and 82 thousand memory units. Both figures were measured with Aiken v1.1.21, and both are around 1% of the per-transaction budget.

Each struct is encoded as a Plutus `List` of its members in declaration order, not as a `Map`. Member names are already covered by `typeHash`, and a list has no ordering ambiguity. Booleans encode as `I 0` / `I 1` because Plutus Data has no boolean. Strings encode as their UTF-8 bytes because Plutus Data has no text type. This is unambiguous because the type is fixed by `typeHash`.

### Blake2b

Blake2b-256 is Cardano's standard hash (transaction ids, datum hashes) and Blake2b-224 its credential hash. Both are Plutus builtins. Choosing them instead of Keccak-256 avoids adding a hash function to wallets and makes on-chain recomputation cheap.

### Type hashes and member names

As in [EIP-712], prefixing every struct hash with `typeHash` puts hashes of different types in separate namespaces. Including member names (not just types) in `encodeType` means two structs with the same field types but different meanings get different hashes. A hashing standard should refuse to treat semantically different messages as interchangeable.

### The domain separator, adapted to Cardano

- **`chainId` → `networkId` + `networkMagic`.** Cardano has no single EIP-155-style chain integer.
  - `networkId` (in address headers and [CIP-30] `getNetworkId`) only separates mainnet from everything else.
  - `networkMagic` is what actually distinguishes networks, and it is the only identifier that tells preprod from preview.
  - Both are REQUIRED because cross-network replay is the risk [CIP-8] explicitly mentions, and checking them costs wallets nothing.
  - Keeping `networkId` as well lets wallets and validators compare a domain directly with address headers.
  - The consistency rule (see [Network separation](#network-separation)) prevents contradictory pairs.
  - A testnet signature is far less valuable than a mainnet one, but test networks are where users are most often asked to sign throwaway messages. Separating them costs nothing.
- **`verifyingContract` → `verifyingScriptHash` / `verifyingAddress`.** Cardano has no contract accounts. Authorisation logic lives in scripts identified by their hash, and value lives at addresses. Binding to either lets the wallet warn about an unfamiliar validator and tells the validator it is the intended consumer.
- **`anchorUtxo` and `policyId` for the eUTxO model.** An EVM contract is a long-lived singleton with one address. An eUTxO protocol *instance* is usually identified by a unique token or the output consumed when it was created, and many instances can share the same script. `anchorUtxo` binds a signature to one instance, so an authorisation for one deployment cannot be replayed against another deployment of the same validator. `policyId` serves the same purpose for token-scoped protocols.
- **A recommended transaction layout (see [Use in transactions](#use-in-transactions)).** Without a common layout, every protocol would invent its own redeemer format, and SDKs, batchers and indexers could not handle signed messages generically. The carried form matches the default record encoding of PlutusTx and Aiken, so a validator decodes the message into its own types with no hand-written parsing.
- **`name` is REQUIRED** so a wallet always has something meaningful to show. Together with the network fields, it is the minimum a user needs to judge a request.
- **Fixed field order and types** make `CardanoDomain` a closed vocabulary. A wallet can interpret every field it is asked to display.

### Identifiers that do not depend on the CIP number

CIP numbers are assigned by the editors during review. If `MAGIC` or the domain type name contained the number, every hash and test vector would change on assignment. `CardanoTypedData` and `CardanoDomain` are therefore number-independent. Only the [CIP-30] extension identifier uses the CIP number, and it affects no signature.

### JSON conventions

Integers beyond 2⁵³ − 1 must be strings, because JavaScript (the main environment for dApps and browser wallets) loses precision on larger JSON numbers. Typed data is validated strictly (exact members, no unknown fields) so that the user sees exactly what is signed and nothing is silently ignored. New capabilities come through the version byte.

### Relationship to CIP-8 and CIP-30, and backward compatibility

This standard does not change [CIP-8] or [CIP-30]. Plain CIP-8 signing remains valid and unaffected. This standard is opt-in for applications that want typed, domain-separated messages. It adds one [CIP-30] extension method, under the namespace CIP-30 reserves for extensions, so it does not conflict with existing APIs.

### Alternatives considered

- **Status quo: CIP-8 with an application-defined payload.** It provides the envelope but no structure, types, domain separation or shared hashing convention. Each application would have to design these itself, and could get them wrong.
- **Reusing the CIP-8 / COSE envelope for the signature.** Rejected because on-chain verification becomes costly and fragile, and the scheme would sit alongside a raw one (see above).
- **Porting EIP-712 byte for byte (Keccak-256, ABI encoding).** Rejected: it brings in a foreign hash function and serialisation, makes on-chain recomputation impossible in practice, and reuses nothing of Cardano's stack.
- **RFC 8949 deterministic CBOR.** Rejected because Plutus cannot produce it efficiently (see above).
- **Signing the full structured encoding instead of a hash-composed one.** Rejected: unbounded payloads are hostile to hardware wallets and to on-chain recomputation. Hashing nested structs and arrays keeps the signed message fixed at 81 bytes.
- **Concatenating leaf values without length prefixes.** Rejected because it is not injective.

## Path to Active

### Acceptance Criteria

- [ ] At least one wallet implements the `signTypedData` extension (see [Wallet API](#wallet-api)), displays decoded typed data to the user, and passes all test vectors (valid and invalid).
- [ ] An open-source reference SDK (JavaScript/TypeScript) implements construction, validation, hashing, signing and verification of typed data, and passes all test vectors.
- [ ] An open-source on-chain verification library, with an example validator, verifies the test vectors with `serialiseData`, `blake2b_256` and `verifyEd25519Signature`.
- [ ] At least one dApp or protocol uses this standard on mainnet.

### Implementation Plan

- [x] Test vectors and a dependency-free reference encoder, published with this CIP.
- [x] Review of this CIP by the CIP editors and by wallet, dApp and protocol engineers in the CIP pull request.
- [ ] Reference JavaScript/TypeScript SDK for dApp and wallet integration, with documentation, examples and at least 95% unit and integration test coverage.
- [ ] On-chain verification library and example validator, published with the SDK.
- [ ] Work with wallet teams to implement the `signTypedData` extension and its signing-prompt UX.

## References

- [BIP-173] - Base32 address format for native v0-16 witness outputs (Bech32)
- [CIP-5] - Common bech32 prefixes
- [CIP-8] - Message Signing
- [CIP-19] - Cardano Addresses
- [CIP-21] - Transaction requirements for interoperability with hardware wallets
- [CIP-30] - Cardano dApp-Wallet Web Bridge
- [EIP-712] - Typed structured data hashing and signing
- [Plutus Core specification][plutus-core-spec]
- [RFC 2119] - Key words for use in RFCs to Indicate Requirement Levels
- [RFC 7693] - The BLAKE2 Cryptographic Hash and Message Authentication Code
- [RFC 8032] - Edwards-Curve Digital Signature Algorithm (EdDSA)
- [RFC 8610] - Concise Data Definition Language (CDDL)
- [RFC 8949] - Concise Binary Object Representation (CBOR)

## Acknowledgements

This standard is inspired by [EIP-712] (Remco Bloemen, Leonid Logvinov, Jacob Evans) and builds on Cardano's [CIP-8] and [CIP-30].

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[BIP-173]: https://github.com/bitcoin/bips/blob/master/bip-0173.mediawiki
[CIP-5]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0005
[CIP-8]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0008
[CIP-19]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0019
[CIP-21]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0021
[CIP-30]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0030
[EIP-712]: https://eips.ethereum.org/EIPS/eip-712
[plutus-core-spec]: https://plutus.cardano.intersectmbo.org/resources/plutus-core-spec.pdf
[RFC 2119]: https://www.rfc-editor.org/rfc/rfc2119
[RFC 7693]: https://www.rfc-editor.org/rfc/rfc7693
[RFC 8032]: https://www.rfc-editor.org/rfc/rfc8032
[RFC 8610]: https://www.rfc-editor.org/rfc/rfc8610
[RFC 8949]: https://www.rfc-editor.org/rfc/rfc8949
