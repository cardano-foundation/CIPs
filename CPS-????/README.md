---
CPS: "?"
Title: Verifiable historical voting weight for Cardano DAOs
Category: Tools
Status: Open
Authors:
    - Agustín Garassino <ajgarassino@eryx.co>
    - Tomás Grosso <tgrosso@eryx.co>
    - Paolo Penna <paolo.penna@iog.io>
Proposed Solutions: []
Discussions:
    - Original PR: https://github.com/cardano-foundation/CIPs/pull/1354
Created: 2026-12-09
License: CC-BY-4.0
---

## Abstract

Application DAOs on Cardano should be able to base governance rights on a historical snapshot while allowing governance tokens to remain freely transferable. A participant could vote using the weight they held at the snapshot, and the DAO's contracts could enforce the resulting decision without requiring those tokens to remain locked throughout voting.

The documented Plutus script context provides transaction-specific information but no built-in query for historical native-token holdings. [\[1\]](https://plutus.cardano.intersectmbo.org/haddock/master/plutus-ledger-api/PlutusLedgerApi-V3-Data-Contexts.html#t:TxInfo) Applications therefore need an additional mechanism to authenticate the state from which voting weight is derived. Existing approaches illustrate different design choices: snapshot voting keeps tokens transferable and treats execution as a separate step, while deposit-based governance can let contracts enforce decisions.

This CPS describes the challenges of providing practical, reusable historical voting-weight verification for Cardano DAOs. A solution must authenticate holdings at one or more defined chain points, support integration with governance rules that prevent duplicated voting weight, and make its security assumptions and operating costs explicit. Verification must remain local and deterministic.

The implementation is left open. Ledger support, stake-based certification, or an application-level protocol may offer suitable approaches. The capability should support governance frameworks while leaving their voting rules, tallying and execution logic under their control.

## Problem

### Historical voting weight and enforceable decisions

A DAO may want to fix governance rights at a snapshot before voting begins, let holders transfer their tokens afterwards, and authorize a treasury payment or application update if the proposal passes. To enforce that decision, its contracts need authenticated voting weights rather than an unverified balance supplied by a voter or service.

Reading current transaction inputs does not establish what a participant held at an earlier point. Reference inputs expose outputs that are still unspent when the transaction is validated, so they show current state rather than state at an earlier chain point. [\[1\]](https://plutus.cardano.intersectmbo.org/haddock/master/plutus-ledger-api/PlutusLedgerApi-V3-Data-Contexts.html#t:TxInfo) [\[2\]](https://cips.cardano.org/cip/CIP-0031) Once tokens have moved, their original outputs are spent and can no longer be referenced.

The missing capability is a practical way for scripts to authenticate historical holdings and derive voting weight under application-defined rules. Voting weight may aggregate several outputs or include delegated rights, so it need not equal the balance of a single address. The integration must also distinguish ownership at the snapshot from later ownership, preventing transfers from creating additional voting weight for the same proposal.

### Why this matters

Several major governance systems on other blockchains, as well as Cardano's own protocol governance, deliberately support participation without locking the assets that confer voting power:

- Compound's Governor Alpha release describes historical delegated-vote tracking as a way to avoid token locking while supporting execution through a timelock. [\[3\]](https://github.com/compound-finance/compound-protocol/releases/tag/v2.5-rc3) Its design became the basis of OpenZeppelin Governor, which reported more than 5,600 Governor contract deployments across over a dozen networks in November 2024. [\[4\]](https://www.openzeppelin.com/news/announcing-a-new-working-group-for-openzeppelin-governor)

- Aave, a decentralized lending protocol, explicitly retained voting without asset locking in its Governance V3 proposal. [\[5\]](https://governance.aave.com/t/arc-aave-governance-v3/6980) Its current governance documentation describes historical balance and delegation proofs, followed by permissionless execution subject to timelocks and governance safeguards. [\[6\]](https://www.aave.com/docs/ecosystem/governance)

- Cardano itself permits DRep delegation without locking the delegated ADA and enforces protocol governance decisions. Registration and proposal deposits are separate from locking voting balances. Its voting weights change at epoch boundaries, and the machinery serves protocol governance rather than arbitrary application DAOs. [\[7\]](https://cardano.org/governance/delegate/) [\[8\]](https://cips.cardano.org/cip/CIP-1694)

The Ethereum Name Service (ENS) DAO also combines delegation without token locks with binding proposals. [\[9\]](https://docs.ens.domains/dao/governance/process/) Historical voting power is supported by OpenZeppelin Governor and reflected in ERC-5805's proposed voting-with-delegation standard. [\[10\]](https://docs.openzeppelin.com/contracts/5.x/governance) [\[11\]](https://eips.ethereum.org/EIPS/eip-5805) These precedents demonstrate the relevance of the capability beyond any single Cardano project.

### Existing approaches

WingRiders' published governance framework records votes, including each voter's claimed voting power, as on-chain transaction metadata, but validates that power against a snapshot and tallies results off-chain, and it explicitly avoids enforced outcomes. [\[12\]](https://github.com/WingRiders/on-chain-dao-governance) It provides an example of auditable snapshot voting, but a DAO wanting contracts to enforce a treasury payment would need an additional mechanism.

Liqwid's governance is built on Agora, whose contracts can execute approved proposals directly. [\[13\]](https://docs.liqwid.finance/docs/governance/) Agora derives voting weight from governance tokens deposited in its contracts, so even when used as designed, contract-enforced decisions require participants to deposit their tokens rather than vote from unrestricted holdings in their wallets.

These are valid governance choices. They do not provide the specific combination sought here: historical voting weight, freely transferable voting tokens and script-enforced decisions. A DAO that wants that combination must undertake additional design, implementation and security review. The cited projects are included because their designs are well documented and they illustrate the alternatives, not to suggest that they should change them.

An oracle could attest to historical balances, but its honesty would become part of the security model. A single operator's signature establishes who made an assertion, not whether the asserted holdings match the chain. A reusable verification capability could reduce the work each DAO needs to perform while making the remaining trust assumptions explicit.

In Agora, the deposit prevents double counting rather than securing lasting commitment: a stake can be unlocked once voting closes without removing its votes, so deposited tokens can be withdrawn while an approved proposal is still in its timelock. [\[14\]](https://github.com/Liqwid-Labs/agora/blob/4869f48cd89752e4b7ab69a3ce023aa3f6cac4c7/agora/Agora/Proposal/Scripts.hs) Still, a lock that extends beyond the decision remains a valid choice for a DAO that requires continuing commitment. This CPS seeks to make locking an optional governance policy rather than a prerequisite for enforceable voting.

### Technical context

Any approach must authenticate both the snapshot and the claims made against it. A proof against a data commitment is useful only if the application can establish that the commitment represents the intended chain state. Proving that an output was created is insufficient: counted outputs must also have been unspent at the snapshot. Where a rule depends on a complete balance or an aggregate, the mechanism must establish completeness for the stated set of eligible holdings.

Mithril certifies Cardano data using signatures weighted by stake, making it a possible building block for authenticating a historical snapshot. [\[15\]](https://mithril.network/doc/mithril/beginner/mithril-in-a-nutshell/) A governance application would still need a definition of the state being certified, proofs of the relevant holdings, and verification that is practical on-chain. Plutus already provides BLS12-381 and multi-scalar multiplication builtins, so compact certificates might be verifiable without Plutus changes. [\[16\]](https://cips.cardano.org/cip/CIP-0381) [\[17\]](https://cips.cardano.org/cip/CIP-0133) Mithril's honest-majority assumption is separate from Cardano's consensus assumption and must be stated as an additional security requirement. [\[18\]](https://mithril.network/doc/next/mithril/advanced/mithril-protocol/security/)

Mithril is included as a possible direction for investigation. This CPS does not assume it already provides the required governance snapshots or prescribe it over ledger support or other protocols.

## Use Cases

### Binding treasury payments

A DAO member wants a successful funding vote to authorize a payment from a treasury contract. The DAO fixes voting weight before the voting period and allows members to transfer tokens afterwards. Under a framework such as WingRiders' documented design, the snapshot vote can be audited, but payment enforcement requires additional machinery. [\[12\]](https://github.com/WingRiders/on-chain-dao-governance) The member wants the treasury contract to recognize the approved decision without depending on an operator to carry out the result. Once the governance framework's conditions are satisfied, anyone should be able to submit the transaction that executes the approved payment.

### Application updates without governance deposits

A token holder wants to participate in a vote changing an application's fees or risk parameters while retaining the ability to transfer their tokens. Liqwid demonstrates governance deposits through Agora, which also supports contract-enforced updates. [\[13\]](https://docs.liqwid.finance/docs/governance/) A DAO choosing to remove the deposit requirement would need another way to authenticate voting weight. Its users should be able to vote from historical holdings, while its contracts continue to enforce the approved update and any timelock or other safeguards.

### Delegated participation

A holder wants a representative to vote using rights delegated at the DAO's chosen snapshot, without transferring custody of the tokens. The representative's weight may combine several holders' balances. The DAO needs authenticated holdings and delegation records, with rules that prevent the holder and representative from counting the same entitlement twice. A raw balance proof alone does not establish that allocation of rights. The capability should let a framework implement its delegation policy without imposing a single delegation model on all DAOs.

### Testing governance incentive schemes

A DAO wants to reward representatives who attract sustained delegation, paying eligible representatives from a treasury script based on their delegation over a reward period rather than at a single vote. For protocol governance, the ledger tracks DRep delegation and computes its distribution each epoch; nothing equivalent exists for a DAO's own governance tokens, and scripts cannot authenticate that history. Without authenticated historical weight, aggregated over the period, the DAO cannot run such a scheme or compare variants of it, for example different eligibility thresholds. Reward schemes studied for proof-of-stake governance, such as threshold rules that pay representatives holding at least a set fraction of delegation, take authenticated delegation weights as their input. [\[19\]](https://www.iog.io/papers/reward-schemes-and-committee-sizes-in-proof-of-stake-governance) Testing them in DAOs would also give evidence on how they behave in practice.

### Reuse across DAO applications

A developer maintaining a governance framework wants to offer snapshot-based voting to several DAOs without building a separate historical-state authentication system for each. DAOs may use different assets, weights and snapshots, including concurrent proposals with different eligibility dates. Reusable verification would let the developer concentrate on those governance rules. Without it, each integration carries additional implementation, infrastructure and review work, which the DAO must fund and maintain.

## Goals

The following goals are ranked by importance.

1. **Authenticate historical voting weight without restricting token transfers.** Enable scripts to verify holdings for the intended asset, participant and historical chain point, and derive voting weight under the DAO's rules, even after tokens have moved. Weight may come from a single chain point or be aggregated across several, for example over a reward period. The capability should support individual and aggregated holdings, with explicit completeness guarantees, and integrate with governance rules that prevent duplicated weight through transfers or delegation.

2. **Preserve deterministic validation under an explicit security model.** Verification must remain local and deterministic, without live external queries. A solution should state how snapshots are authenticated and settled, its trust assumptions and its handling of rollbacks or unavailable authentication. It should support contract-enforced decisions without making a single operator's assertion authoritative by default.

3. **Make the capability practical and reusable.** Provide a documented capability that multiple governance frameworks can integrate. Establish feasibility within the targeted protocol's transaction and execution limits, identifying any required changes, and provide evidence of the costs of obtaining and verifying historical voting weight, verification resources and user fees at representative scales. Account for shared infrastructure costs, data retention and proof availability.

### Non-goals

- Redesigning CIP-1694 or using protocol governance to govern arbitrary application DAOs.

- Requiring changes to native-token transfer semantics.

- Prescribing quorum, vote aggregation, delegation policy, timelocks, tallying or execution logic. These remain responsibilities of the governance framework.

- Eliminating all governance risks. Historical verification does not by itself prevent vote buying, borrowed voting power or loss of economic exposure after the snapshot.

- Replacing locking-based governance where a DAO deliberately requires continuing commitment, or snapshot voting where a DAO prefers to keep execution as a separate step.

- Requiring nodes to retain historical state or to serve proofs.

## Open Questions

1. **Adoption and acceptable tradeoffs.** Which DAOs and framework maintainers want this capability, which concrete restrictions or costs would it remove, and what security assumptions, fees and availability delays would they accept?

2. **Snapshot authentication.** Should state be authenticated through ledger support, a stake-certified mechanism such as Mithril, or an application-level protocol? How would scripts obtain and validate the authoritative snapshot commitment? What would each option cost block producers? Which options avoid ledger or Plutus changes?

3. **Coverage and completeness.** Should snapshots cover every native asset or selected assets? Which holdings are eligible, including assets at script addresses, and how would exact balances or aggregate totals be established without omissions or duplicated outputs?

4. **Identity and delegation.** How should holdings across addresses be associated with an entitled credential? What evidence establishes delegation, and how can frameworks avoid overlapping claims while retaining control over delegation and vote-replacement rules?

5. **Time and settlement.** Which chain points can be selected, how far back can they be queried, and how long must applications wait before using them? What happens to proposals and votes if the selected point is rolled back? Can weight be aggregated over a period, and at what granularity?

6. **Availability and operation.** Who generates, retains and serves snapshots and proofs, and how is this work funded? Can users obtain or regenerate evidence independently if a provider withholds it or disappears?

7. **Validation at useful scale.** What is the smallest end-to-end treasury-vote demonstration, and which workload reflects expected DAO usage? How do costs change with holders, outputs, assets and concurrent proposals, including any shared snapshot-authentication overhead?

## References

Sources consulted between 1 October and 1 December 2026.

1. [Plutus ledger API](https://plutus.cardano.intersectmbo.org/haddock/master/plutus-ledger-api/PlutusLedgerApi-V3-Data-Contexts.html#t:TxInfo). V3 script context and TxInfo fields.

2. [CIP-0031 Reference inputs](https://cips.cardano.org/cip/CIP-0031). Abstract and Specification.

3. [Compound Comp and Governor release](https://github.com/compound-finance/compound-protocol/releases/tag/v2.5-rc3). Historical delegated votes, token locking and timelock execution.

4. [OpenZeppelin Governor working group announcement](https://www.openzeppelin.com/news/announcing-a-new-working-group-for-openzeppelin-governor). 7 November 2024. Origins in Compound and more than 5,600 Governor contract deployments.

5. [ARC Aave Governance V3](https://governance.aave.com/t/arc-aave-governance-v3/6980). Voting experience and retention of voting without locking assets.

6. [Aave Governance documentation](https://www.aave.com/docs/ecosystem/governance). Storage Proofs, Proposal Lifecycle and Guardians.

7. [Cardano Delegate to a DRep](https://cardano.org/governance/delegate/). Delegation without custody or a lock-up of delegated ADA.

8. [CIP-1694 On-chain governance](https://cips.cardano.org/cip/CIP-1694). Governance actions, deposits and changes to the stake snapshot.

9. [ENS Governance Process](https://docs.ens.domains/dao/governance/process/). Binding proposals and delegation without token locks.

10. [OpenZeppelin on-chain governance documentation](https://docs.openzeppelin.com/contracts/5.x/governance). Governor, historical voting power and execution.

11. [ERC-5805 Voting with delegation](https://eips.ethereum.org/EIPS/eip-5805). Motivation and getPastVotes.

12. [WingRiders On-Chain DAO Governance](https://github.com/WingRiders/on-chain-dao-governance). Solution Design and Architecture; Polls, Proposals and Votes.

13. [Liqwid Governance documentation](https://docs.liqwid.finance/docs/governance/). LQ deposits, voting power and execution through Agora's Governor contract.

14. [Agora proposal validator](https://github.com/Liqwid-Labs/agora/blob/4869f48cd89752e4b7ab69a3ce023aa3f6cac4c7/agora/Agora/Proposal/Scripts.hs). Liqwid Labs, commit 4869f48. Unlocking stakes and when votes are retracted.

15. [Mithril in a nutshell](https://mithril.network/doc/mithril/beginner/mithril-in-a-nutshell/). Stake-based certification of Cardano data.

16. [CIP-0381 Plutus support for pairings over BLS12-381](https://cips.cardano.org/cip/CIP-0381). BLS12-381 builtins.

17. [CIP-0133 Plutus support for multi-scalar multiplication over BLS12-381](https://cips.cardano.org/cip/CIP-0133). Multi-scalar multiplication builtins.

18. [Mithril Protocol security](https://mithril.network/doc/next/mithril/advanced/mithril-protocol/security/). Honest majority in Mithril versus Cardano, next-version documentation.

19. [Reward Schemes and Committee Sizes in Proof of Stake Governance.](https://www.iog.io/papers/reward-schemes-and-committee-sizes-in-proof-of-stake-governance) Birmpas et al, Financial Cryptography and Data Security – FC 2025.

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

Portions of this text were drafted or edited with the assistance of an AI model and reviewed by the authors.
