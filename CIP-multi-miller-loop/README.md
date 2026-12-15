---
CIP: "?"
Title: Plutus support for Multi-Miller Loops over BLS12-381
Category: Plutus
Status: Proposed
Authors:
    - Julius Tranquilli <jtranqs@gmail.com>
Implementors:
    - Julius Tranquilli <jtranqs@gmail.com>
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1364
Created: 2026-12-15
License: CC-BY-4.0
---

## Abstract

This is an algebraic optimization to BLS12-381 pairings that cuts verification time by 12.3% for a Groth16 proof, 6.1% for a KZG opening, and 15.3% for a BLS aggregate signature over 15 distinct messages.

I estimate that 21% more BLS signatures on distinct messages could fit in one aggregate under the same mainnet CPU budget.

Based on three votes replayed from Cardano mainnet I estimate that TrustLevel’s ZK Voting app could use 9.3% fewer CPU steps per vote with this optimization.

Groth16 verification in Plutus requires four Miller loops and one final exponentiation. All four loops square their accumulators at the same steps. Since we only need the product we can keep a single accumulator and square it once at each of those steps.

I propose a new Plutus builtin called `bls12_381_multiMillerLoop`. It takes two lists of points and returns the product of the Miller loop results for corresponding pairs. I can multiply this result by other intermediate results or pass it directly to `bls12_381_finalVerify`.

## Motivation: Why is this CIP necessary?

This optimization cut verification time by 6.1% to 15.3% in my Plutus benchmarks and requires no new dependencies or mathematical research because `blst` already implements it using a well-known algebraic identity.

### Why should this be a builtin?

This is just an algebraic optimization. The Plutus interpreter could speed up verification by combining Miller loops under the hood but the current cost model would still charge for each loop separately. A dedicated builtin lets the ledger price the entire batch and could bring previously unaffordable verifiers within the transaction CPU budget.

### Preliminary benchmarks

I benchmarked BLS aggregate verification using separate Miller loops and a single-threaded call to `blst_miller_loop_n`.

| Pairs | Existing composition | Fused computation | Time saved |
|------:|---------------------:|------------------:|-----------:|
| 2 | 868 µs | 778 µs | 10.5% |
| 4 | 1,399 µs | 1,123 µs | 19.8% |
| 8 | 2,442 µs | 1,785 µs | 26.5% |
| 16 | 4,557 µs | 3,169 µs | 30.2% |
| 17 | 4,807 µs | 3,419 µs | 28.9% |
| 32 | 8,772 µs | 6,054 µs | 31.4% |

I ran 21 rounds on an Apple M5 using `blst` 0.3.17. The table gives the median time for each implementation and the median percentage saved per round. The prototype used about 15.5 KiB of stack compared with 8.4 KiB for the existing composition. It also allocated 288 bytes per pair for the affine points.

I also benchmarked Plutus V3 validators in a modified Aiken evaluator.

| Validator | Pairs | Existing composition | Fused computation | Time saved |
|:----------|------:|---------------------:|------------------:|-----------:|
| KZG opening | 2 | 1,413 µs | 1,324 µs | 6.1% |
| Groth16 with one public input | 4 | 2,110 µs | 1,858 µs | 12.3% |
| BLS aggregate over 7 messages | 8 | 4,313 µs | 3,697 µs | 14.1% |
| BLS aggregate over 15 messages | 16 | 8,164 µs | 6,870 µs | 15.3% |

I replayed [three mainnet votes from TrustLevel’s ZK Voting app](https://github.com/TrustLevel/ZK-Voting-App/blob/v1.0/docs/testing/M4_TEST_REPORT.md#mainnet-smoke-test-2026-10-29). Batching the four Miller loops per vote cut execution time across both validators by 6.6% in one run and 6.3% in another. Under the illustrative cost model I would guess a 9.3% reduction in CPU steps per vote.

## Specification

### Function definition

I propose adding one builtin function to Plutus Core using the types defined in [CIP-0381](../CIP-0381/README.md).

```haskell
bls12_381_multiMillerLoop
  :: [bls12_381_G1_element]
  -> [bls12_381_G2_element]
  -> bls12_381_MlResult
```

As in [CIP-0133](../CIP-0133/README.md) the builtin must fail if the lists have different lengths. This includes the case where only one list is empty.

Otherwise let $n$ be the common length of the lists $P$ and $Q$. I pair the first point in $P$ with the first point in $Q$ and so on. Writing $M$ for `bls12_381_millerLoop` and using `bls12_381_mulMlResult` for multiplication I define

$$
\operatorname{multiMillerLoop}(P,Q) = \prod_{i=1}^{n} M(P_i,Q_i).
$$

For $n=0$ I get the empty product which is the multiplicative identity of the intermediate group. For $n=1$ I get the ordinary Miller loop $M(P_1,Q_1)$. If a pair occurs twice I include both factors. If either point is at infinity the pair contributes the identity to the pairing equation.

The builtin performs no final exponentiation. The result remains opaque. Substituting it for the product above must preserve the outcome of `bls12_381_finalVerify` including after multiplication by any other `bls12_381_MlResult`.

### Complexity and costing

The prototype uses $O(n)$ time and temporary space so I propose a base cost plus a charge for each point in both input lists even when their lengths differ.

### Versioning

The builtin receives a new identifier and becomes available at a protocol version boundary. Existing builtin identifiers, semantics and costs remain unchanged. Any incompatible change to this specification requires a superseding CIP.

## Rationale: How does this CIP achieve its goals?

### Sharing the squarings

Since $f^2g^2=(fg)^2$ I can square the product of the accumulators once per doubling step. In Groth16 this cuts four squarings to one but I still update four points and evaluate four lines.

### Returning an intermediate result

Returning `bls12_381_MlResult` lets me combine a batch with other Miller loop results or reuse it in several equations. The empty product lets me put all the pairs on one side of `finalVerify` and the identity on the other.

### Implementation effort

Cardano already uses `blst` which implements this optimization in C as [`blst_miller_loop_n`](https://github.com/supranational/blst/blob/54e6e55674722fc2797ebb4bbb71b26d881eb4b8/src/pairing.c#L412-L466). The builtin requires a new Haskell binding in [`cardano-base`](https://github.com/IntersectMBO/cardano-base/blob/0e09588551fc519720cba17d1016c2f25666aff6/cardano-crypto-class/src/Cardano/Crypto/EllipticCurve/BLS12_381/Internal.hs) but no new cryptographic primitives, algorithms or dependencies.

The binding can skip pairs containing a point at infinity and return the identity if no pairs remain.

### Cost of the empty product

The break-even cost for both calls combined is 507,103,169 CPU steps for KZG and 1,019,110,343 for Groth16. Both validators use more memory units to build the lists.

I would benchmark the empty call separately because charging it the full cost of starting a Miller loop could erase the KZG saving.

## Path to Active

### Acceptance Criteria

- [ ] `cardano-base` exposes `blst_miller_loop_n`, `plutus` specifies and implements the builtin and the ledger includes its costing parameters. The builtin is enabled on mainnet and supported by block producers representing at least 80% of stake.

### Implementation Plan

Add the `cardano-base` binding and implement the Plutus builtin. Test equivalence with separate Miller loops, calibrate CPU and memory costs and rerun the verifier benchmarks. Activation requires a hard fork under [CIP-0035](../CIP-0035/README.md).

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
