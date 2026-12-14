---
CPS: "?"
Title: Contracts cannot keep secrets
Category: Tools
Status: Open
Authors:
  - Lukas Aumayr <lukas.aumayr@iog.io>
  - Andreas Evangelatos <a.evangelatos@ed.ac.uk>
  - Aggelos Kiayias <aggelos.kiayias@iohk.io>
  - Fergie Miller <fergie.miller@iog.io>
Proposed Solutions: []
Discussions:
  - Original PR: https://github.com/cardano-foundation/CIPs/pull/1363
Created: 2026-12-14
License: CC-BY-4.0
---

## Abstract

Cardano smart contracts can verify Bitcoin-style signatures but cannot produce them. A validator has no secret state, so no contract can hold a private key. Every Cardano application whose logic must end in a signature (releasing BTC from a bridge, liquidating native-BTC collateral, moving a treasury held on another chain, signing a software release) therefore hands its key to an off-chain custodian, federation, or fixed committee, and inherits that party's security in place of Cardano's. Compromise of such key holders has cost bridges billions since 2022 and remains a leading cause of crypto theft.

Letting Cardano's stake-weighted population hold keys jointly is a natural remedy, but no known approach achieves this both securely and practically. Committees small enough to run threshold protocols efficiently can be identified and corrupted by an adversary whose budget is a small fraction of total stake; the known techniques for hiding committees require thousands of members. This CPS documents the gap, who is affected by it today, what has been tried, and the properties a solution must have.

## Problem

### Contracts cannot keep secrets

Plutus validators are deterministic functions of public data. Since CIP-0049[^CIP-0049] they can verify ECDSA and BIP-340[^BIP-340] Schnorr signatures over secp256k1, so a contract can check that a Bitcoin key authorized something. The converse is impossible by construction: producing a signature requires a secret, and nothing on a public ledger is secret.

Any application whose outcome is "a signature under key K on message m" therefore needs an off-chain party that holds K and promises to sign exactly what the contract authorizes. The contract's logic is only as binding as that promise. What is missing is therefore not secret state inside a contract, but a signing service, secured by Cardano's stake, that signs exactly what a given contract authorizes.

### What this costs today

The key holder becomes the application's security. In the two largest 2022 bridge failures of this shape, attackers obtained 5 of the 9 Ronin validator keys (~USD 625M)[^Ronin] and 2 of the 5 Harmony Horizon multisig keys (~USD 100M)[^Harmony]. By August 2022, Chainalysis counted about USD 2B stolen across 13 bridge attacks, 69% of all funds stolen that year[^Chainalysis22]. In January 2024, Orbit Bridge lost ~USD 81M after attackers reportedly compromised 7 of its 10 multisig signers[^Orbit]. The vector is not specific to bridges: in February 2025, ~USD 1.5B was taken from Bybit by subverting the signers of a multisig wallet, and private-key compromises at centralized services accounted for 88% of all value stolen in Q1 2025[^Chainalysis25].

Bitcoin–Cardano bridges available today follow the same pattern. In Rosen Bridge, external-chain funds sit in an m-of-n wallet controlled by a predefined set of Guards, and safety holds only while fewer than m Guards are corrupted[^Rosen]. The stake securing Cardano's ledger does not secure the BTC; a handful of named signers do.

### Why the stake-weighted population is not yet an answer

The obvious remedy is threshold cryptography across Cardano's stake-weighted population: a committee jointly generates a key, signs with it, and hands its shares to the next committee, while the public key never changes. This exposes a second, technical dimension of the problem, a conflict between efficiency and adaptive security:

- **Efficiency requires small committees**: Share handover alone sends a ciphertext from every member to every member of the next committee, so cost grows quadratically in committee size.
- **Small, known committees are cheap to attack**: If membership is public before members act, an adversary controlling a small fraction of total stake can concentrate on the committee through key theft, coercion, or bribery, which is how Ronin and Harmony fell. Security then reflects the committee's size, not Cardano's stake.

Two research lines each resolve half of this:

1. **Hidden committees** (YOSO)[^Benhamouda20][^Gentry21][^Canetti23] conceal who holds a role until it acts, leaving nobody to target. But the nomination step that hides members amplifies adversarial representation, capping tolerable adversarial stake near 29% and forcing large committees: for 25% adversarial stake and failure probability 2<sup>-128</sup>, the analyses of Benhamouda et al.[^Benhamouda20] and Kędzior et al.[^Kedzior26] require roughly 24,600 and 11,300 members, respectively (5,800 and 2,600 at 2<sup>-30</sup>).
2. **Stake-aware selection** (Fait Accompli)[^Gazi23] exploits skewed real-world stake distributions: seats are assigned deterministically to large holders, and only the tail is sampled. Committees shrink sharply, and a variant is used for relay selection in Alpenglow's block dissemination, Rotor[^Alpenglow]. But deterministic seats publicly name future role holders, which is exactly what hidden-committee security forbids.

No published or deployed approach provides committees that are simultaneously small on Cardano's actual stake distribution, hidden from an adaptive adversary, and able to maintain a long-lived key. Until one exists, Cardano applications cannot control external assets or credentials without re-introducing a trusted intermediary.

## Use Cases

### Wrapped BTC without a federation

**Scenario**: A user moves BTC into Cardano DeFi as a fungible token and later redeems it.

**Example**: Peg-in locks BTC on Bitcoin; on burn, a Bitcoin transaction releasing the BTC must be signed. The bridge contract knows when release is authorized but cannot sign it.

**Who loses today**: BTC holders, who accept the corruption risk of a federation or custodian; Cardano DeFi protocols accepting the token, which inherit that risk systemically and forgo the liquidity of holders unwilling to bear it.

### Native BTC as collateral, without wrapping

**Scenario**: A borrower pledges BTC that stays on Bitcoin; a Cardano lending contract decides repayment and liquidation.

**Example**: BTC sits in a Taproot output under a key controlled by the lending contract; liquidation is a contract-authorized Bitcoin transaction to the liquidator.

**Who loses today**: Borrowers, who must bridge first (Wrapped BTC without a federation's risk) or use centralized lenders; Cardano lending protocols, which cannot list BTC collateral without an intermediary able to seize it.

### Treasury diversification under on-chain governance

**Scenario**: The Cardano Treasury, governed through CIP-1694[^CIP-1694], or a Cardano DAO decides to hold part of its reserves in assets native to other chains.

**Example**: A governance action approves acquiring BTC. Someone must hold it; today that is a custodian or a multisig of named individuals.

**Who loses today**: ADA holders and DReps, whose votes over external assets become advisory, since key holders can ignore or reverse them; the named key holders, who become personal targets and carry legal exposure.

### Spending policies Bitcoin Script cannot express

**Scenario**: A Bitcoin holder wants to restrict spending of coins based on more expressive scripting capabilities.

**Example**: Covenant proposals such as OP_CTV (BIP-119[^BIP-119]) and OP_VAULT (BIP-345[^BIP-345]) remain unactivated. A Cardano contract could encode the policy and authorize only compliant spends.

**Who loses today**: Bitcoin holders, who must trust a collaborative-custody co-signer or go without.

### DAO-governed Web2 credentials

**Scenario**: A DAO governs a software project or service whose infrastructure authenticates by signature: release signing, commit signing, SSH deploy keys.

**Example**: The release-signing key of a governed codebase sits with one maintainer. A DAO vote to rotate maintainers does not rotate the key.

**Who loses today**: Downstream users, exposed to supply-chain compromise of a single key holder; the DAO, whose decisions over its own infrastructure are unenforceable.

## Goals

A solution must provide:

### Security at the population's stake threshold

Keys and signatures remain secure against an adversary that controls less than a stated fraction of total stake and corrupts participants adaptively, including after learning who they are. No set of operators whose compromise costs less than that fraction can sign or reconstruct the key. Security is argued formally.

### Practical cost on Cardano's real stake distribution

For realistic adversarial thresholds and negligible failure probability, per-operation computation, communication, and on-chain footprint stay within what an opt-in operator set and ordinary Cardano transactions can sustain, and grow sublinearly in the number of operators, evaluated on measured stake distributions rather than idealized ones.

### A stable key accepted by unmodified verifiers

A single long-lived public key and application-specific keys derived from it without per-application setup persist across operator turnover. Every output is a standard signature (e.g., BIP-340[^BIP-340] Schnorr, Ed25519) that external systems verify without special support. Rotations that change the public key, and thus force asset migration on the external chain, do not meet this goal.

### Constraints

- No changes to consensus or ledger rules; the solution deploys as an independent, opt-in layer. In particular, stake pool operator participation is not required; SPOs and other stakeholders may opt in as operators.
- Operator registration, collateral, request intake, and fee distribution are enforceable by Plutus contracts within current transaction and execution budgets.
- The service signs only messages authorized by the contract it is bound to.

### Non-Goals

- Observing external-chain state. How a contract learns that a BTC deposit occurred (light client, oracle) is assumed, not addressed.
- Protecting against bugs in the application contract that authorizes a signature.
- General-purpose MPC, beyond being a desirable extension (see Open Questions).

### Explored Alternatives

#### Custodial wrapped assets

A single entity holds the external asset and issues a token. Contract logic binds nothing; users bear counterparty and regulatory risk.

#### Federated multisig or threshold wallets

A fixed, named set holds k-of-n keys (e.g., Rosen Guards). More transparent than custody, but the attack cost is corrupting k known parties, independent of Cardano's stake. This is the configuration behind Ronin and Harmony.

#### External threshold-signing networks

Some ecosystems already offer threshold Schnorr as a service; on the Internet Computer, a production BIP-340[^BIP-340] key is threshold-shared across a high-replication subnet (34+ nodes) and reshared to a backup subnet[^ICP]. This demonstrates demand and feasibility, but the node set is public, permissioned, and small.

#### Threshold signing across the SPO set

BIFROST is the closest existing effort to securing external assets with Cardano’s stake[^BIFROST][^Heimdall]. Each epoch, registered SPOs run a FROST[^FROST] DKG, with the threshold set so that any group able to sign holds more than 51% of the registered stake; a federation key signs at launch and keeps a timelocked fallback path afterwards. Because every registered SPO signs, rather than a sampled committee, there is no small set to target, but the design sits at the other end of the trade-off above: every SPO takes part in every round, liveness becomes more fragile as stake skews, and the 51% is relative to registered rather than total stake, so the guarantee is only as strong as adoption. Keys are regenerated every epoch, so deposit and treasury addresses change and each handoff moves the treasury on Bitcoin. The signing set signs only protocol-defined messages (treasury movements and its own key rotations), not arbitrary messages authorized by a contract.

#### BitVM-family bridges

BitVM1[^Aumayr24], X[^Lerner24], 2[^Woll25], and 3[^Woll26], or designs such as IOG's Cardinal[^Aumayr25] reduce peg-out trust to a single honest operator. They secure a specific Bitcoin bridge well, but rely on pre-signed transaction graphs as well as specific operator/signer sets, and cannot sign arbitrary contract-authorized messages; the second to fifth use cases remain out of reach.

#### Hash time-locked swaps

Trustless exchange between two online parties. They solve trading, not custody: no contract ever controls an external asset.

#### Mithril

Mithril uses stake-based threshold multisignatures to certify Cardano state[^Mithril]. It shows that stake-weighted cryptography can be layered on Cardano without consensus changes, but it holds no shared secret key, signs protocol-determined chain state rather than contract-authorized messages, and its certificates are not standard signatures, so they cannot be verified by Bitcoin or other external systems.

#### Hidden-committee protocols from the literature

Covered under Problem: secure against adaptive adversaries, but at committee sizes (thousands to tens of thousands) impractical for interactive threshold protocols.

## Open Questions

### Practical committee size

Below what committee size do key maintenance and signing become practical, in per-operator bandwidth, latency, and on-chain footprint?

### Sizes on Cardano

What committee sizes, given Cardano's measured stake distributions, are achievable for different adversarial thresholds and failure probabilities, and how sensitive are they to drift in the stake distribution?

### Throughput

What signing throughput and latency can be sustained as committees rotate, and can work be precomputed ahead of demand without weakening security?

### Interface

Are Schnorr-family signatures (BIP-340[^BIP-340], Ed25519) with derived keys sufficient for a first deployment, or does demand for threshold ECDSA (e.g., Ethereum accounts) or threshold decryption change priorities?

### Incentives

Should operators be paid per request, per epoch, or per verified work, and how are inactivity and misbehavior penalized on-chain[^Chaidos24]?

### Integration

Beyond the registration, intake and fee logic assumed under Constraints, which Plutus capabilities (proof verification, built-in costs) are needed to verify completed operations on-chain?

[^Alpenglow]: Q. Kniep, J. Sliwinski, R. Wattenhofer. [Solana Alpenglow Consensus. Anza white paper v1.1](https://www.scribd.com/document/993998991/Solana-Alpenglow-White-Paper-v1-1), 2025.
[^Aumayr24]: L. Aumayr et al. [BitVM: Quasi-Turing Complete Computation on Bitcoin](https://eprint.iacr.org/2024/1995). AFT 2026.
[^Aumayr25]: L. Aumayr, J. Diaz, D. Jetchev, A. Kiayias. [Cardinal: Bridging Bitcoin with Ownership Preservation](https://eprint.iacr.org/2025/2196).
[^Benhamouda20]: F. Benhamouda et al. [Can a Public Blockchain Keep a Secret?](https://eprint.iacr.org/2020/464) TCC 2020.
[^BIFROST]: FluidTokens. [BIFROST bridge documentation](https://github.com/FluidTokens/ft-bifrost-bridge/blob/main/documentation/technical_documentation.md).
[^BIP-119]: [BIP-119](https://github.com/bitcoin/bips/blob/master/bip-0119.mediawiki) (OP_CHECKTEMPLATEVERIFY).
[^BIP-340]: [BIP-340](https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki) (Schnorr signatures for secp256k1).
[^BIP-345]: [BIP-345](https://github.com/bitcoin/bips/blob/master/bip-0345.mediawiki) (OP_VAULT).
[^FROST]: [FROST](https://www.rfc-editor.org/info/rfc9591/) (FROST).
[^Canetti23]: R. Canetti, S. Kolby, D. Ravi, E. Soria-Vazquez, S. Yakoubov. [Taming Adaptivity in YOSO Protocols: The Modular Way](https://eprint.iacr.org/2023/1077). TCC 2023.
[^Chaidos24]: P. Chaidos, A. Kiayias, E. Markakis. [Blockchain Participation Games](https://arxiv.org/abs/2312.02769). WINE 2024.
[^Chainalysis22]: Chainalysis. [Vulnerabilities in Cross-chain Bridge Protocols Emerge as Top Security Risk](https://blog.chainalysis.com/reports/cross-chain-bridge-hacks-2022/). Aug 2022.
[^Chainalysis25]: Chainalysis. [North Korea Drives Record $2 Billion Crypto Theft Year, Pushing All-Time Total to $6.75 Billion](https://www.chainalysis.com/blog/crypto-hacking-stolen-funds-2026/). December 2025.
[^CIP-0049]: [CIP-0049](https://cips.cardano.org/cip/CIP-0049) ECDSA and Schnorr signatures in Plutus Core.
[^CIP-1694]: [CIP-1694](https://cips.cardano.org/cip/CIP-1694) A First Step Towards On-Chain Decentralized Governance.
[^Gazi23]: P. Gaži, A. Kiayias, A. Russell. [Fait Accompli Committee Selection: Improving the Size-Security Tradeoff of Stake-Based Committees](https://eprint.iacr.org/2023/1273). ACM CCS 2023.
[^Gentry21]: C. Gentry et al. [YOSO: You Only Speak Once](https://eprint.iacr.org/2021/210). CRYPTO 2021.
[^Harmony]: rekt.news. [Harmony Bridge - REKT](https://rekt.news/harmony-rekt). June 2022.
[^Heimdall]: Heimdall: [SPO program for the Bifrost bridge](https://github.com/lantr-io/heimdall).
[^ICP]: DFINITY. [Chain-key cryptography](https://docs.internetcomputer.org/concepts/chain-key-cryptography/).
[^Kedzior26]: P. Kędzior, M. Mielniczuk, D. Venturi. [Towards Practical Committee Sizes in YOSO MPC](https://eprint.iacr.org/2026/919). CRYPTO 2026.
[^Lerner24]: S. D. Lerner et al. [BitVMX: A CPU for Universal Computation on Bitcoin](https://arxiv.org/abs/2405.06842).
[^Mithril]: P. Chaidos, A. Kiayias. [Mithril: Stake-based Threshold Multisignatures](https://eprint.iacr.org/2021/916). CANS 2024.
[^Orbit]: Blockworks. [$80M lost in first hack of 2024](https://blockworks.com/news/80-million-lost-orbit-bridge). January 2024.
[^Ronin]: rekt.news. [Ronin Network - REKT](https://rekt.news/ronin-rekt). March 2022. 
[^Rosen]: Ergo Platform. [Rosen Bridge: Concepts and Assumptions](https://docs.ergoplatform.com/eco/rosen/concepts-assumptions/).
[^Woll25]: R. L. Woll et al. [Bridging Bitcoin to Second Layers via BitVM2](https://eprint.iacr.org/2025/1158). USENIX Security 2026.
[^Woll26]: R. L. Woll et al. [BitVM3: Efficient Bitcoin Bridges via Garbled Circuits](https://eprint.iacr.org/2026/933). ACM CCS 2026.

## Acknowledgments

We thank FluidTokens and BIFROST for reviewing relevant sections of an earlier draft.
AI tools were used to assist with drafting and editing this document; all content was reviewed by the authors.

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).
