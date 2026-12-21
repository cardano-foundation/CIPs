---
CPS: "?"
Title: Authenticated Access to Consensus State
Category: Consensus
Status: Open
Authors:
    - Julius Tranquilli <jtranqs@gmail.com>
Proposed Solutions: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1377
    - Light Client Protocols (closed CPS draft): https://github.com/cardano-foundation/CIPs/pull/942
    - Merkle Root of Transactions in Block Header: https://github.com/cardano-foundation/CIPs/pull/964
    - Mithril stake distribution certification: https://github.com/IntersectMBO/mithril/issues/955
    - Cardano IBC stake certification: https://github.com/cardano-foundation/cardano-ibc-incubator/pull/1207
Created: 2026-12-20
License: CC-BY-4.0
---

## Abstract

Cardano provides no general way to verify the consensus parameters like stake distribution without running the full ledger or trusting a third party, and this is massively hamstringing cross-chain interoperability.

The minimum requirement is authenticated access to the epoch stake distribution used by Cardano consensus. More general access to consensus state is desirable but is not required to satisfy this initial use case.

Mithril's documentation explicitly identifies bridges and sidechains as intended users of certified stake distributions.[^distribution] Yet Mithril does not guarantee that it will produce a certificate every epoch.[^fallback] Even when it does, the certificate can cover other data. Applications that need authenticated stake distributions for every epoch cannot use Mithril as their data source.

## Problem

One node reports that a pool held 1% of active stake in a given epoch. Another reports 2%. The same block can pass the eligibility check at 2% and fail at 1%.[^praos] A light client cannot tell which figure is correct from the signed block header.[^header]

The transaction proofs discussed in [CIP-0178](../CIP-0178/README.md) could show that a block included a delegation transaction.[^inclusion] That still leaves the pool's share unknown. Applications need to verify the stake distribution Cardano used for that epoch.

Every Ethereum beacon block header contains a `state_root` that commits to each validator's `effective_balance`, `activation_epoch` and `exit_epoch`. Given an authenticated header, a light client can verify these values with Merkle proofs. No separate signer network is required.[^ethereum] EIP-4788 explicitly identifies smart contract bridges as beneficiaries of authenticated access to consensus state.[^eip-4788]

CometBFT headers commit to the next validator set, including each validator's voting power.[^comet] In Solana, the Epoch Stake Root proposal would let light clients verify the next epoch's validator set and stake distribution against a Merkle root.[^solana]

On Cardano, Mithril offers bridges and sidechains certified stake distributions under separate trust assumptions.[^security] A valid Mithril certificate chain requires a certificate every epoch. A certificate for unrelated data counts.[^chain]

If a request to sign the stake distribution expires, the aggregator skips it and moves on to the next distribution.[^expiry] Mithril offers no documented way to certify the missing distribution later. Asking a Cardano node leaves the client with the original problem.[^fallback]

## Use Cases

**Light clients.** A light client needs the block producer's share of active stake. Mithril certifies the snapshot epoch (`cardano_stake_distribution_epoch`), signing epoch (`current_epoch`) and Merkle root of the stake table (`cardano_stake_distribution_merkle_root`). The client checks the table against that root and divides `stake_distribution[pool_id]` by the sum of all entries.[^fields]

**Partner chains.** An observer needs to verify the stake weights used to select a committee.[^committee] The Partner Chains toolkit currently requires a synchronised Cardano node and indexer.[^partner-node]

**Bridges.** The Cardano IBC light client needs consecutive stake distributions for its settlement calculation.[^ibc] One missing distribution can halt verification indefinitely. This makes Mithril unusable for Cardano IBC. We know of no suitable alternative.

## Goals

Applications can verify the stake distribution Cardano consensus uses in each epoch without running the full ledger or trusting the data provider.

Applications can rely on explicit security and availability guarantees without operating their own signer networks.

## Open Questions

1. How can Cardano make each epoch's stake distribution independently verifiable without relying on a separate signer network such as Mithril?
2. If it cannot, how can Cardano interoperate with other blockchains without requiring them to trust a third party?

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[^distribution]: Mithril, [Cardano stake distribution](https://mithril.network/doc/mithril/advanced/mithril-certification/cardano-stake-distribution/).

[^fallback]: Mithril, [Threat model analysis for Mithril certificates](https://mithril.network/doc/mithril/advanced/threat-model/#mithril-certificates).

[^praos]: [Ouroboros Consensus leader eligibility check](https://github.com/IntersectMBO/ouroboros-consensus/blob/11b9ebb28d8fcbff4df775d0591a9349af9ea30d/ouroboros-consensus-protocol/src/ouroboros-consensus-protocol/Ouroboros/Consensus/Protocol/PolyPraos.hs#L984-L1000) (commit `11b9ebb2`, 19 December 2026) and [Cardano Ledger stake threshold](https://github.com/IntersectMBO/cardano-ledger/blob/03f4706cd892013701c859ac433aad9de1c017b0/libs/cardano-protocol/src/Cardano/Protocol/TPraos/BlockHeader.hs#L354-L359) (commit `03f4706c`, 19 December 2026).

[^header]: Cardano Ledger, [Conway block header format](https://github.com/IntersectMBO/cardano-ledger/blob/03f4706cd892013701c859ac433aad9de1c017b0/eras/conway/impl/cddl/data/conway.cddl#L61-L74) (commit `03f4706c`, 19 December 2026).

[^inclusion]: [Discussion of Mithril transaction proofs in the review of CIP-0178](https://github.com/cardano-foundation/CIPs/pull/964#issuecomment-4198579982), 7 April 2026.

[^ethereum]: Ethereum consensus specifications, [beacon block header](https://ethereum.github.io/consensus-specs/specs/phase0/beacon-chain/#beaconblockheader) and [validator record](https://ethereum.github.io/consensus-specs/specs/phase0/beacon-chain/#validator).

[^eip-4788]: [EIP-4788, Beacon block root in the EVM](https://eips.ethereum.org/EIPS/eip-4788#motivation).

[^comet]: CometBFT `v0.38.17` (3 February 2025), [verification of adjacent headers](https://github.com/cometbft/cometbft/blob/v0.38.17/light/verifier.go#L81-L132) and [validator encoding](https://github.com/cometbft/cometbft/blob/v0.38.17/types/validator.go#L114-L134).

[^solana]: Solana improvement discussion, [Epoch Stake Root Sysvar](https://github.com/solana-foundation/solana-improvement-documents/discussions/368).

[^security]: Mithril, [Honest majority in Mithril vs Cardano](https://mithril.network/doc/mithril/advanced/mithril-protocol/security/#honest-majority-in-mithril-vs-cardano).

[^chain]: Mithril, [Certificate chain design](https://mithril.network/doc/mithril/advanced/mithril-protocol/certificates/).

[^expiry]: Mithril commit `ef6592f9` (18 December 2026), [signing timeouts](https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/signed_entity_type.rs#L145-L153), [handling of expired requests](https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-aggregator/src/runtime/runner.rs#L191-L235) and [selection of the stake distribution by epoch](https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/signed_entity_config.rs#L51-L63).

[^fields]: Mithril commit `ef6592f9` (18 December 2026), [signed message fields](https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/protocol_message.rs#L126-L146) and [Cardano stake distribution table](https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/messages/cardano_stake_distribution.rs#L8-L24).

[^committee]: Partner Chains toolkit, [stake weighting in committee selection](https://github.com/input-output-hk/partner-chains/blob/e514eb791422bc859866bbc4909492567e9f0d25/toolkit/committee-selection/selection/src/ariadne.rs#L6-L55) (commit `e514eb79`, 23 April 2026).

[^partner-node]: Midnight, [Partner Chains requirements for `cardano-node` and `db-sync`](https://github.com/midnightntwrk/midnight-node/blob/main/partner-chains/docs/intro.md#running-cardano-node).

[^ibc]: Cardano IBC, [probabilistic light client model](https://github.com/cardano-foundation/cardano-ibc-incubator/blob/main/docs/probabilistic-light-client.md#high-level-model) and [Mithril-certified stake](https://github.com/cardano-foundation/cardano-ibc-incubator/blob/main/docs/probabilistic-light-client.md#mithril-certified-stake).
