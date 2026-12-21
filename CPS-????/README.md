---
CPS: "?"
Title: Authenticated Access to Cardano Consensus State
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

[Mithril's documentation][distribution] explicitly identifies bridges and sidechains as intended users of certified stake distributions. Yet Mithril [does not guarantee][fallback] that it will produce a certificate every epoch. Even when it does, the certificate can cover other data. Applications that need authenticated stake distributions for every epoch cannot use Mithril as their data source.

## Problem

One node reports that a pool held 1% of active stake in a given epoch. Another reports 2%. The same block can [pass the eligibility check][praos] at [2% and fail at 1%][threshold]. A light client cannot tell which figure is correct from the [signed block header][header].

The [transaction proofs][inclusion] discussed in [CIP-0178](../CIP-0178/README.md) could show that a block included a delegation transaction. That still leaves the pool's share unknown. Applications need to verify the stake distribution Cardano used for that epoch.

Every [Ethereum beacon block header][ethereum-header] contains a `state_root` that commits to each [validator's][ethereum-validator] `effective_balance`, `activation_epoch` and `exit_epoch`. Given an authenticated header, a light client can verify these values with Merkle proofs. No separate signer network is required. [EIP-4788][eip-4788] explicitly identifies smart contract bridges as beneficiaries of authenticated access to consensus state.

[CometBFT headers][comet] commit to the next validator set, including [each validator's voting power][voting-power]. In Solana, the [Epoch Stake Root proposal][solana] would let light clients verify the next epoch's validator set and stake distribution against a Merkle root.

On Cardano, [Mithril][distribution] offers bridges and sidechains certified stake distributions under [separate trust assumptions][security]. A [valid Mithril certificate chain][chain] requires a certificate every epoch. A certificate for unrelated data counts.

If a request to sign the stake distribution [expires][timeout], the aggregator [skips it][requests] and [moves on to the next distribution][selection]. Mithril offers no documented way to certify the missing distribution later. [Asking a Cardano node][fallback] leaves the client with the original problem.

## Use Cases

**Light clients.** A light client needs the block producer's share of active stake. Mithril [certifies][fields] the snapshot epoch (`cardano_stake_distribution_epoch`), signing epoch (`current_epoch`) and Merkle root of the stake table (`cardano_stake_distribution_merkle_root`). The client checks the [table][table] against that root and divides `stake_distribution[pool_id]` by the sum of all entries.

**Partner chains.** An observer needs to verify the [stake weights used to select a committee][committee]. The Partner Chains toolkit currently [requires a synchronised Cardano node and indexer][partner-node].

**Bridges.** The [Cardano IBC light client][client] needs consecutive stake distributions for its [settlement calculation][heuristic]. One missing distribution can halt verification indefinitely. This makes Mithril unusable for Cardano IBC. We know of no suitable alternative.

## Goals

1. Applications can verify the stake distribution Cardano consensus uses in each epoch without running the full ledger or trusting the data provider.
2. Applications can rely on explicit security and availability guarantees without operating their own signer networks.

## Open Questions

1. How can Cardano make each epoch's stake distribution independently verifiable without relying on a separate signer network such as Mithril?
2. If it cannot, how can Cardano interoperate with other blockchains without requiring them to trust a third party?

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[praos]: https://github.com/IntersectMBO/ouroboros-consensus/blob/11b9ebb28d8fcbff4df775d0591a9349af9ea30d/ouroboros-consensus-protocol/src/ouroboros-consensus-protocol/Ouroboros/Consensus/Protocol/PolyPraos.hs#L984-L1000
[threshold]: https://github.com/IntersectMBO/cardano-ledger/blob/03f4706cd892013701c859ac433aad9de1c017b0/libs/cardano-protocol/src/Cardano/Protocol/TPraos/BlockHeader.hs#L354-L359
[header]: https://github.com/IntersectMBO/cardano-ledger/blob/03f4706cd892013701c859ac433aad9de1c017b0/eras/conway/impl/cddl/data/conway.cddl#L61-L74
[inclusion]: https://github.com/cardano-foundation/CIPs/pull/964#issuecomment-4198579982
[ethereum-header]: https://ethereum.github.io/consensus-specs/specs/phase0/beacon-chain/#beaconblockheader
[ethereum-validator]: https://ethereum.github.io/consensus-specs/specs/phase0/beacon-chain/#validator
[eip-4788]: https://eips.ethereum.org/EIPS/eip-4788#motivation
[comet]: https://github.com/cometbft/cometbft/blob/v0.38.17/light/verifier.go#L81-L132
[voting-power]: https://github.com/cometbft/cometbft/blob/v0.38.17/types/validator.go#L109-L120
[solana]: https://github.com/solana-foundation/solana-improvement-documents/discussions/368
[distribution]: https://mithril.network/doc/mithril/advanced/mithril-certification/cardano-stake-distribution/
[security]: https://mithril.network/doc/mithril/advanced/mithril-protocol/security/#honest-majority-in-mithril-vs-cardano
[fields]: https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/protocol_message.rs#L126-L146
[table]: https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/messages/cardano_stake_distribution.rs#L8-L24
[chain]: https://mithril.network/doc/mithril/advanced/mithril-protocol/certificates/
[timeout]: https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/signed_entity_type.rs#L145-L153
[requests]: https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-aggregator/src/runtime/runner.rs#L191-L235
[selection]: https://github.com/IntersectMBO/mithril/blob/ef6592f9ad395fc26a773f5ad1aeda8474377c2b/mithril-common/src/entities/signed_entity_config.rs#L51-L63
[fallback]: https://mithril.network/doc/mithril/advanced/threat-model/#mithril-certificates
[committee]: https://github.com/input-output-hk/partner-chains/blob/e514eb791422bc859866bbc4909492567e9f0d25/toolkit/committee-selection/selection/src/ariadne.rs#L6-L55
[partner-node]: https://github.com/input-output-hk/partner-chains/blob/e514eb791422bc859866bbc4909492567e9f0d25/docs/intro.md#running-cardano-node
[heuristic]: https://github.com/cardano-foundation/cardano-ibc-incubator/blob/8e2edb339ad1a257b194fd47e3a0d3b5013f9f19/docs/probabilistic-light-client.md#high-level-model
[client]: https://github.com/cardano-foundation/cardano-ibc-incubator/blob/8e2edb339ad1a257b194fd47e3a0d3b5013f9f19/docs/probabilistic-light-client.md#mithril-certified-stake
