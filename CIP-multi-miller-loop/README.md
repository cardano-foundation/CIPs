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

An illustrative cost model suggests that 21% more BLS signatures on distinct messages could fit in one aggregate under the same mainnet CPU budget.

Based on a replay of three Cardano mainnet votes the same model estimates a 9.3% reduction in CPU steps per vote for TrustLevel’s ZK Voting app.

Groth16 verification in Plutus requires four Miller loops and one final exponentiation. All four loops square their accumulators at the same steps. Since the verifier only needs the product it can use a single accumulator and square it once at each of those steps.

This CIP proposes a new Plutus builtin called `bls12_381_multiMillerLoop`. It takes two lists of points and returns the product of the Miller loop results for corresponding pairs. A verifier can multiply this result by other intermediate results or pass it directly to `bls12_381_finalVerify`.

## Motivation: Why is this CIP necessary?

This optimization cut verification time by 6.1% to 15.3% in the Plutus benchmarks and requires no new dependencies or mathematical research because `blst` already implements it using a well-known algebraic identity.

### Why should this be a builtin?

This is just an algebraic optimization. The Plutus interpreter could combine Miller loops automatically but the current cost model would still charge for each loop separately. A dedicated builtin lets the ledger price the entire batch and could bring previously unaffordable verifiers within the transaction CPU budget.

### Preliminary benchmarks

The benchmark source code, recorded results and instructions for reproducing them are available in [plutus-bls12-381-benchmarks](https://github.com/jtranq/plutus-bls12-381-benchmarks/tree/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2).

The native benchmark compares separate Miller loops with a single-threaded call to `blst_miller_loop_n` for BLS aggregate verification.

<div align="center">

| Pairs | Existing composition | Fused computation | Time saved |
|------:|---------------------:|------------------:|-----------:|
| 2 | 868 µs | 778 µs | 10.5% |
| 4 | 1,399 µs | 1,123 µs | 19.8% |
| 8 | 2,442 µs | 1,785 µs | 26.5% |
| 16 | 4,557 µs | 3,169 µs | 30.2% |
| 17 | 4,807 µs | 3,419 µs | 28.9% |
| 32 | 8,772 µs | 6,054 µs | 31.4% |

</div>

The benchmark ran for 21 rounds on an Apple M5 using `blst` 0.3.17. The table gives the median time for each implementation and the median percentage saved per round. The prototype used about 15.5 KiB of stack compared with 8.4 KiB for the existing composition. It also allocated 288 bytes per pair for the affine points.

<div align="center">
  <img src="images/time-saved-by-batch-size.svg" width="90%" alt="At 64 pairs the median time saved reaches 32.8% for native BLS verification and 15.5% for the Plutus V3 verifier.">

*The points show the median time saved over 21 paired rounds at each batch size tested in both BLS benchmarks. The whiskers span the middle 50% of those rounds.*

</div>

The Plutus V3 timings come from a modified Aiken evaluator. CPU savings and extra memory units are estimates based on the [illustrative cost model](#complexity-and-costing).

<div align="center">

| Validator | Pairs | Existing | Fused | Time saved | CPU steps saved | Extra memory units |
|:----------|------:|---------:|------:|-----------:|----------------:|-------------------:|
| KZG opening | 2 | 1,413 µs | 1,324 µs | 6.1% | 5.6% | 2,418 |
| Groth16 with one public input | 4 | 2,110 µs | 1,858 µs | 12.3% | 12.3% | 2,730 |
| BLS aggregate over 7 messages | 8 | 4,313 µs | 3,697 µs | 14.1% | 14.6% | 3,354 |
| BLS aggregate over 15 messages | 16 | 8,164 µs | 6,870 µs | 15.3% | 16.3% | 4,602 |

</div>

<div align="center">
  <img src="images/bls-verification-capacity.svg" width="90%" alt="The 10 billion CPU step budget fits 19 BLS signatures with existing Plutus or an estimated 23 under the illustrative model and 22 if the proposed builtin costs 5% more.">

*The markers show the largest aggregate the standalone verifier can check within the transaction CPU budget. Raising the proposed builtin's CPU charge by 5% puts 23 signatures just over the limit at 10,006,994,736 steps.*

</div>

The benchmark also replayed [three mainnet votes from TrustLevel’s ZK Voting app](https://github.com/TrustLevel/ZK-Voting-App/blob/v1.0/docs/testing/M4_TEST_REPORT.md#mainnet-smoke-test-2026-10-29). Batching the four Miller loops per vote cut execution time across both validators by 6.6% in one run and 6.3% in another. The illustrative cost model gives an estimated 9.3% reduction in CPU steps per vote.

### Batch verification of Groth16 proofs

The [Cardano Foundation’s Aiken implementation](https://github.com/cardano-foundation/bls/blob/303e3f688b393d839331d6fd6d3e7926697e40ea/aiken/groth16/lib/groth16/batch.ak#L1-L19) already reduces the number of Miller loops required to verify ten Groth16 proofs from 40 to 13. The proposed builtin allows all 13 remaining Miller loops to share their accumulator squarings.

Benchmarking distinct proofs generated for the same circuit yielded the following results under the illustrative cost model.

<div align="center">

| Proofs | Current CPU steps | Proposed CPU steps |
|------:|------------------:|-------------------:|
| 4 | 5.07 billion | 4.57 billion |
| 9 | 9.81 billion | 8.88 billion |
| 10 | 10.75 billion | 9.74 billion |
| 11 | 11.70 billion | 10.60 billion |

</div>

So for the case of 11 proofs, this would be 1.1B fewer CPU steps.

Under the current Cardano mainnet transaction CPU limit of 10 billion steps the standalone verifier could verify **ten Groth16 proofs instead of nine**. Measured execution time for ten proofs fell by 8.4% to 8.5% across two benchmark runs.

These benchmarks use one varying public input per proof and exclude additional transaction validation costs.

### Combined savings with CIP-0133 and CIP-0166

Combining multi-Miller loops with [CIP-0133](../CIP-0133/README.md) and [CIP-0166](https://github.com/cardano-foundation/CIPs/pull/1087) cut measured verification time for the same ten Groth16 proofs by **13.4%**.

Under the illustrative cost model multi-Miller loops and CIP-0133 together saved **12.2% of CPU steps**. In this example the conversions in the CIP-0166 prototype cost more CPU steps than the arithmetic they replaced.

CIP-0133 can save more when a Groth16 verifier combines many public inputs. CIP-0166 targets repeated multiplication in the scalar field such as when computing polynomial coefficients for KZG commitments.

### Hydrozoa’s pairing-based accumulator

The [Hydrozoa treasury validator](https://github.com/cardano-hydrozoa/hydrozoa/blob/806b71addd851c9cfe4a396c25a951149eab17d0/cardano-onchain/src/main/scala/hydrozoa/rulebased/ledger/l1/script/plutus/RuleBasedTreasuryScript.scala#L483-L530) uses a pairing-based accumulator to check that outputs being withdrawn belong to the L2 UTxO set. This use case motivated [CIP-0166](https://github.com/cardano-foundation/CIPs/pull/1087).

In a standalone membership check for ten simulated outputs roughly 4% of CPU steps went to calculating polynomial coefficients, 83% to preparing curve points and computing the commitment and 13% to verifying the pairing equation.

Using CIP-0133 to compute the commitment reduced G2 decompressions from 47 to 24 and cut CPU steps from 6.65 billion to 4.45 billion. The verifier runs two Miller loops regardless of batch size. Fusing them saves an estimated **73 million additional CPU steps** per membership check.

All three changes together cut measured verification time by **31%**. The CIP-0166 prototype added conversion costs without a measurable improvement in runtime.

The relative benefit of CIP-0133 and multi-Miller loops depends on the verification equation. CIP-0133 accounts for 97% of their combined estimated CPU savings in the Hydrozoa example whereas multi-Miller loops account for 78% in the Groth16 example. The two optimizations are complementary.

<div align="center">
  <img src="images/combined-savings.svg" width="90%" alt="Multi-Miller loops account for 77.8% of combined CPU savings in Groth16 and 3.2% in Hydrozoa. CIP-0133 accounts for the remainder.">

*Each bar shows how the two optimizations divide the estimated CPU savings. Together they save 12.2% of CPU steps for ten Groth16 proofs and 34.2% for the Hydrozoa membership check with ten outputs.*

</div>

### BLS signature aggregation in Aiken

In the [Cardano Foundation’s Aiken example](https://github.com/cardano-foundation/bls/blob/4dad636f34122f2bc52e7283db2ef18dba5ea123/aiken/signature-aggregation-case/validators/use-case.ak#L21-L45) three parties each sign a different message. Their signatures are aggregated into a single BLS signature and verified against all three public keys and messages.

The underlying [`ilap/bls` library](https://github.com/ilap/bls/blob/0.4.0/lib/bls/g1/core.ak#L148-L180) runs one Miller loop for each public key and message pair and a fourth for the aggregate signature. These four Miller loops alone account for **44.2% of the total verification CPU cost**.

Batching all four reduced measured verification time by 9.7% to 10.2% across two benchmark runs. Under the illustrative cost model the total verification cost falls from 2.30 billion to 2.05 billion CPU steps, a reduction of **10.6%**.

### Relevance to CPS-0018

[CPS-0018 | Greater Transaction Throughput](https://cips.cardano.org/cps/CPS-0018) identifies Plutus execution limits as one of several constraints on transaction throughput. At the time of writing the authors have not identified a major Cardano mainnet protocol which aggregates BLS signatures over distinct messages for on-chain verification. This may change as pairing-based cryptography becomes cheaper and more attractive to protocol developers.

For a protocol using the pattern demonstrated in the Cardano Foundation’s three-party BLS aggregation example, the estimated 10.6% reduction in CPU cost translates to an **11.9% increase in verification throughput per unit of CPU budget**.

## Specification

> [!NOTE]
> This CIP introduces no new cryptography or algebra. The underlying mathematical identity is included here for clarity. As the mathematics is well established the most valuable areas for review are likely to be the proposed API design, implementation considerations and costing assumptions.

### Function definition

The proposed Plutus Core builtin uses the types defined in [CIP-0381](../CIP-0381/README.md).

```haskell
bls12_381_multiMillerLoop
  :: [bls12_381_G1_element]
  -> [bls12_381_G2_element]
  -> bls12_381_MlResult
```

As in [CIP-0133](../CIP-0133/README.md) the builtin must fail if the lists have different lengths. This includes the case where only one list is empty.

For lists $P$ and $Q$ of equal length $n$ the builtin pairs points by position. In the product below $M$ denotes `bls12_381_millerLoop` and multiplication uses `bls12_381_mulMlResult`.

$$
\Large \mathrm{multiMillerLoop}(P,Q) = \prod_{i=1}^{n} M(P_i,Q_i).
$$

For $n=0$ the builtin returns the multiplicative identity of the intermediate group. For $n=1$ it returns $M(P_1,Q_1)$. Each occurrence of a repeated pair contributes a factor. If either point is at infinity the pair contributes the identity to the pairing equation.

The builtin performs no final exponentiation. The result remains opaque. Substituting it for the product above must preserve the outcome of `bls12_381_finalVerify` including after multiplication by any other `bls12_381_MlResult`.

### Complexity and costing

The prototype uses $O(n)$ time and temporary space. Costing must account for the original lengths of both lists even if they differ or contain points at infinity.

For two lists of length $n$ the benchmarks use the following [illustrative charges](#how-were-the-illustrative-costs-determined) per call.

```text
CPU steps    = 2,000,000 + 170,000,000 × n + 90,000,000 × ceil(n / 16)
Memory units = 72 + 36 × n
```

### Versioning

The builtin receives a new identifier and becomes available at a protocol version boundary. Existing builtin identifiers, semantics and costs remain unchanged. Any incompatible change to this specification requires a superseding CIP.

## Rationale: How does this CIP achieve its goals?

### Sharing the squarings

Since $f^2g^2=(fg)^2$ the fused loop can square the product of the accumulators once per doubling step. In Groth16 this cuts four squarings to one but the loop still updates four points and evaluates four lines.

<div align="center">
  <img src="images/shared-squarings.svg" width="90%" alt="Four separate Miller loops each square an accumulator. The fused loop squares their product once and multiplies by the same four line values.">

*Each box represents a squaring. The fused loop carries the product $F$ forward from the previous step and each $\ell_i$ is the line value for pair $i$.*

</div>

### API design

There are two API design decisions worth discussing here, the following recommendations are based on consistency with existing Plutus builtins but both are open to discussion.

**Why return `MlResult` instead of `Bool`?**

A `multiPairingCheck` builtin returning `Bool` would simplify some verification equations but [CIP-0381](../CIP-0381/README.md) already separates Miller loops from final verification and it makes sense to preserve that flexibility. Returning `MlResult` allows developers to combine or reuse intermediate results before calling `finalVerify`.

**Why two parallel lists instead of a list of pairs?**

A list of pairs is arguably more intuitive and rules out mismatched input lengths but two parallel lists follow the convention established by [CIP-0133](../CIP-0133/README.md) for multi-scalar multiplication and avoid the need for additional support in Plutus Core for constructing pairs of curve points.

### Comparison with Ethereum

Ethereum already benefits from this optimization through [EIP-2537](https://eips.ethereum.org/EIPS/eip-2537) which introduced the `BLS12_PAIRING_CHECK` precompile. Geth uses the same algebraic optimization through the [multi-Miller loop implementation in `gnark-crypto`](https://github.com/Consensys/gnark-crypto/blob/v0.18.1/ecc/bls12-381/pairing.go#L101-L195).

Ethereum exposes a complete pairing check returning a boolean. This CIP proposes exposing the intermediate result to preserve the flexibility of the existing Plutus pairing API introduced by [CIP-0381](../CIP-0381/README.md).

### Comparison with Solana

Solana introduced batched BLS12-381 pairings through [SIMD-0388](https://github.com/solana-foundation/solana-improvement-documents/blob/main/proposals/0388-bls12-381-syscalls.md#pairing-operation). The [Firedancer implementation](https://github.com/firedancer-io/firedancer/blob/d31f2b5167b0d667349b7ab1e8a87329c6afd849/src/ballet/bls/fd_bls12_381.c#L398-L438) uses the same `blst_miller_loop_n` function proposed here and likewise accepts two parallel arrays of points.

Solana limits each call to eight pairs and performs the final exponentiation internally. This CIP would allow all 13 pairing terms in the ten-proof Groth16 benchmark above to be evaluated together with a single final exponentiation.

### Implementation effort

The builtin requires a new Haskell binding to `blst_miller_loop_n` in [`cardano-base`](https://github.com/IntersectMBO/cardano-base/blob/0e09588551fc519720cba17d1016c2f25666aff6/cardano-crypto-class/src/Cardano/Crypto/EllipticCurve/BLS12_381/Internal.hs) but no new cryptographic primitives, algorithms or dependencies.

### Implementation safety and resource bounds

[CIP-0035](../CIP-0035/README.md#additions-to-the-plutus-core-builtins) expressly requires the rationale for a new builtin to address the external implementation’s trustworthiness, termination, exception behavior, predictable resource use, and the derivation of its resource measures and costing functions. These requirements apply when moving to Proposed status.

Plutus already uses `blst` for the pairing operations introduced by [CIP-0381](../CIP-0381/README.md). [NCC Group audited an earlier version of the library](https://static1.squarespace.com/static/5eb0c72a0914c75f344e55db/t/5fd3f2a0c22572489c5ca171/1607725730065/NCC%2BGroup%2BAudit%2B-%2Bblst.pdf#page=2). The proposed builtin accepts the same `G1` and `G2` point types which already guarantee subgroup membership.

The [C implementation](https://github.com/supranational/blst/blob/54e6e55674722fc2797ebb4bbb71b26d881eb4b8/src/pairing.c#L412-L459) processes up to 16 pairs at a time by default. Each batch follows a fixed sequence of Miller loop steps. List traversal and affine conversion take bounded time per point so the builtin terminates in linear time. The [prototype](https://github.com/jtranq/plutus-bls12-381-benchmarks/blob/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2/benchmarks/native/README.md) allocates 288 bytes of temporary affine storage per input pair.

The builtin must check and charge for both original list lengths before filtering. Unequal lengths must cause ordinary builtin failure. The Haskell binding must check allocation sizes and integer conversions for overflow and keep all buffers valid throughout the C call. No input may cause a host exception.

`blst_miller_loop_n` leaves the output untouched for an empty batch and does not handle points at infinity. As in the [benchmark prototype](https://github.com/jtranq/plutus-bls12-381-benchmarks/blob/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2/src/multi.rs#L18-L45) the binding must skip any pair containing a point at infinity. If no pairs remain it must return the multiplicative identity without calling `blst_miller_loop_n`.

### Compiler and library support

Developers could use the builtin directly or through cryptographic libraries. Contracts that use the [patterns below](#minimum-compiler-requirements) could benefit without source code changes once recompiled and redeployed.

### What changes are required in ecosystem compilers?

Both Aiken and Plinth can implement these rewrites in their existing optimization passes. Aiken also needs support for the builtin in its evaluator and cost model.

The author(s) of this CIP volunteer to explicitly scope and collaborate on these changes in both compilers.

### Minimum compiler requirements

Both Aiken and Plinth must enable the optimization by default in optimized builds when the target Plutus ledger language and protocol version support `bls12_381_multiMillerLoop`. For earlier targets both compilers must retain the existing builtins.

On supported targets both compilers must pass the following tests without changes to the source programs.

1. A direct product of two `bls12_381_millerLoop` calls using `bls12_381_mulMlResult` compiles to one call to `bls12_381_multiMillerLoop` with two pairs.
2. The same rewrite applies when each Miller loop result is bound to a local variable used once.
3. In the [Groth16 verifier](https://github.com/jtranq/plutus-bls12-381-benchmarks/blob/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2/src/validators.rs#L144-L165) `bls12_381_finalVerify` compares one Miller loop with a product of three. The compiler must combine all four pairs in one batch. The [benchmark](https://github.com/jtranq/plutus-bls12-381-benchmarks/blob/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2/src/validators.rs#L42-L60) negates the first `G1` point and compares the result with the empty product.
4. Two independent calls to `bls12_381_finalVerify` must remain separate. Use inputs where both checks fail individually but multiplying the equations together would make the combined check pass.

Every rewrite must preserve operand evaluation order, sharing and failure behavior.

The tests do not require optimization across function boundaries or through recursion or folds. Combining both sides of a two-pair KZG check is optional because the [cost of the empty product](#cost-of-the-empty-product) can outweigh the savings.

### How were the illustrative costs determined?

Scaling the current CPU charge for a product of Miller loops by the [ratio of fused to separate native execution times](https://github.com/jtranq/plutus-bls12-381-benchmarks/blob/9aa98a74e4c08a5de7799bb093ad1676af6c6cf2/docs/methods.md#cpu-and-memory) gives roughly 415 million steps for two pairs and 746 million for four. The illustrative model assumes slightly higher charges of 432 million and 772 million respectively.

The model assigns 90 million steps per batch to the work shared by up to 16 pairs in `blst`. It allows 72 memory units for the result and 36 per pair for affine storage.

Calibration on the Plutus costing machines must include the Haskell binding, list traversal and allocation. Benchmarks must cover empty and unequal lists, points at infinity and batch sizes just below and above multiples of 16.

### Cost of the empty product

The empty product lets the verifier put all pairs on one side of `finalVerify` and the identity on the other.

The break-even cost for both calls combined is 507,103,169 CPU steps for KZG and 1,019,110,343 for Groth16.

The illustrative model charges 2 million CPU steps for the empty call and 432 million for two pairs. A linear model charging 92 million per call plus 170 million per pair would keep the two-pair cost unchanged but turn the estimated 5.6% CPU saving for KZG into a 1.3% increase. The empty call should therefore be benchmarked separately.

### Post-quantum considerations

Multi-Miller loops are an optimization specific to elliptic curve pairings. No direct application is anticipated in lattice-based or hash-based cryptography such as [ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) or [SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) as neither scheme uses elliptic curve pairings.

## Path to Active

### Acceptance Criteria

- [ ] `cardano-base` exposes `blst_miller_loop_n`, `plutus` specifies and implements the builtin and the ledger includes its costing parameters. The builtin is enabled on mainnet and supported by block producers representing at least 80% of stake.
- [ ] Released versions of Aiken and Plinth meet the [minimum compiler requirements](#minimum-compiler-requirements). Published results for both compilers include the four test cases, generated Untyped Plutus Core and execution costs under the calibrated model.
- [ ] A benchmark using the calibrated Plutus cost model demonstrates a reduction in CPU steps for an existing pairing-based verifier.

### Implementation Plan

Add the `cardano-base` binding and implement the Plutus builtin. Test equivalence with separate Miller loops, calibrate CPU and memory costs and rerun the verifier benchmarks. Activation requires a hard fork under [CIP-0035](../CIP-0035/README.md).

Implement the rewrites in Aiken and Plinth and update Aiken’s evaluator and cost model. Run the four tests in both compilers with and without the rewrites. Compare the generated builtin calls, verification results, failures and execution costs. Check that earlier targets never emit the new builtin. Release both compilers and publish the results with the compiler versions and build settings.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
