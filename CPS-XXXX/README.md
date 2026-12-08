---
CPS: "?"
Title: Unique Personhood Verification for Governance
Category: Tools
Status: Open
Authors:
  - Anca Nitulescu <anca.nitulescu@iohk.io>
  - Jesus Diaz Vico <jesus.diazvico@iohk.io>
  - Fergie Miller <fergie.miller@iohk.io>
  - Sanjam Garg <sanjamg@berkeley.edu>
  - Erkan Tairi <erkan.tairi@berkeley.edu>
Proposed Solutions: []
Discussions:
  - Original PR: https://github.com/cardano-foundation/CIPs/pull/1349
Created: 2026-12-07
License: CC-BY-4.0
---

## Abstract

Cardano's on-chain governance ([CIP-1694], live since the Chang and Plomin upgrades) weights DRep and SPO votes by stake: influence is proportional to the delegated ada. This is transparent and Sybil-resistant by capital, but it offers no way to establish that a participant is a unique human.

That gap has two consequences. First, any mechanism that counts people rather than tokens (one-person-one-vote, quadratic, or hybrid schemes) is immediately Sybil-vulnerable: one actor can split holdings or identities across many wallets to manufacture influence. Second, a class of identity-dependent governance functions cannot be built on a verifiable basis: persistent reputation for treasury-funding recipients, distinguishing humans from automated agents, and guarding against committee candidates who are secretly controlled by a single entity. There is today no reliable, privacy-preserving way to assert that a voter is a unique, real person.

This CPS states that problem, its use cases, the properties a solution must have, and the questions any solution must answer. It does not prescribe a solution and takes no position on whether Cardano should shift away from stake-weighted voting. It establishes only that the option, and the functions above, require a personhood primitive the ecosystem currently lacks.

## Problem

Cardano's on-chain governance decides the merits of treasury and protocol matters by stake-weighted vote. A participant's influence is proportional to the ada they are delegated, exercised through Delegated Representatives (DReps) and stake pool operators (SPOs). Weighting by capital is a deliberate design choice: it is transparent, and it is Sybil-resistant by capital, since acquiring influence means acquiring delegated ada. Meanwhile, the Constitutional Committee (CC) is an elected body structured as one member, one vote. However, the DReps and SPOs have no guarantee that candidates are distinct persons, or systematic verification of who they are electing. This CPS does not dispute the design. It identifies a capability the design does not provide.

This voting framework was specified as technical features in [CIP-1694], and also enshrined in the [Cardano Constitution](https://github.com/IntersectMBO/cardano-constitution). The initial parameters setting the voting thresholds for the DReps and SPOs are written into the [configuration file of the Chang hard fork](https://book.world.dev.cardano.org/env-mainnet.html) that adopted the voting features, and any changes since have been via a vote of the DReps, SPOs and the CC.

### The gap: there is no personhood primitive.

A wallet is not a person. One human may hold many wallets, and nothing on-chain attests that a given voter is a unique, real human. There is no reliable, privacy-preserving way to make that assertion, to establish "one verified person" without revealing which person. Two consequences follow.

**Any move to weight people is Sybil-vulnerable.** If done naively, the moment a mechanism tries to count people rather than tokens (one-person-one-vote, quadratic voting, or a hybrid that folds an identity signal into stake weight), a single actor can split holdings or spin up identities across many wallets to manufacture influence. Without a uniqueness guarantee, person-based and hybrid mechanisms are foreclosed, not merely weakened.

For example, after the first year of DRep voting, the largest DRep appeared to be Yuta. However, the Yoroi and Emurgo DReps were controlled by the same entity and created an even larger DRep ([see DRep Stake Over time at epoch 608, toggling 'merge' view off and on](https://adatool.net/gov#h_merge=true)). This fact changed the perception of how distributed the DRep voting power truly was. In addition, in the 2026 Intersect committee voting process (separate from DRep, SPO and CC voting), [suspicious voting behavior was detected](https://844111662-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2Fo50OuflyxfUMOt8hHPn2%2Fuploads%2FPINQuvvmpAK0mc6YRICc%2FStatement%20on%20the%20April%202026%20Committee%20Elections.pdf?alt=media&token=ea26c9fb-4c35-40b0-ad00-062236f5bd35) that manipulated the initial results of what was supposed to be one-member, one-vote. Without an initial identity check, Intersect relied on other methods to [retroactively address the Sybil behavior](https://intersectmbo.org/news/intersect-board-update-statement-on-2026-committee-elections).

**Identity-dependent governance functions lack a verifiable basis.** Several functions the ecosystem wants depend on a persistent, unique, privacy-preserving personhood signal and today rest on off-chain trust instead: reputation and delivery track records for those requesting treasury withdrawals; distinguishing a human-submitted governance action from an automated one; ensuring a group of committee candidates is not secretly controlled by a single entity; and letting participants gauge the real weight and personhood behind a voice in off-chain debate, so that fake grassroots campaigns run through many anonymous accounts can be discounted. Personhood would establish uniqueness, not independence: a verified person can still be coerced or act on someone else's behalf, so these functions would gain a verifiable foundation, not a complete guarantee.

Two pressures make the gap more consequential over time.

**A capital-to-influence feedback loop.** Because voting power is capital, a colluding bloc could pass treasury withdrawals, convert the proceeds into further voting power, and compound that advantage proposal by proposal. This echoes the coupling identified in research on stake-bleeding attacks at the consensus layer ([Gaži, Kiayias and Russell, 2018][stake-bleeding]), where fees and rewards feed back into the stake that secures the chain; governance exhibits an analogous feedback between extractable treasury value and voting power. [CIP-1694] constrains this: the Constitutional Committee can reject governance actions it judges unconstitutional, and changing the committee requires SPO as well as DRep approval. Concentration itself is the subject of [CPS-0033]. What the personhood gap adds is that the ecosystem cannot tell whether such a bloc is one entity or many, nor run a person-based signal alongside the stake-weighted vote to see how far the two diverge.

**The rise of autonomous agents.** As AI agents proliferate, distinguishing a unique human from a fleet of automated identities becomes a first-order requirement for fair governance rather than a refinement, and stake-weighting alone cannot make that distinction.

Currently, Cardano has a small number of self-declared AI DReps ([SyncAI](https://drep.syncai.network/), Cardano Civic AI, ONYX AI DRep) and many published DRep rationales show signs of AI-assisted drafting, along with AI proposal analysis ([Cardania](https://www.photrek.io/ai-projects/cardania-governance-assistant-for-cardano), [Cardano Proposal Examiner](https://proposalexaminer.cardanofoundation.org/)). Although AI activity is not obviously controlling governance activities, the rise of AI wallet controls (like the [Open Wallet Standard](https://openwallet.sh/)) is likely to lead to increased direct use of AI in the near future.

## Use Cases

**A community running an Info action or signalling vote.** An Info action is a [CIP-1694] governance action that records a community position without enforcing any ledger or treasury change. Voting on the action itself is limited to registered participants (DReps, SPOs and the CC), so a personhood-weighted or one-person-one-vote signal from ada holders would run as a [CIP-0179] poll attached to the Info action, alongside the stake-weighted vote rather than inside it. Today that signal cannot be produced on-chain without exposing itself to manufactured identities, and the off-chain tools that approximate it (Ekklesia, Cardano Ballot, Summon) rely on weak or centralised identity and do not bind to on-chain governance. *Who loses today:* the community, which cannot distinguish a broadly held view from a well-funded or well-automated one, and the DReps who would use that signal to inform a stake-weighted vote.

**A membership organisation running one-member-one-vote.** Bodies such as Intersect, or a prospective Cardano "political party" model, grant voting rights and responsibilities to verified members. Today they depend on centralised KYC or on trust, with no privacy-preserving, portable way to guarantee that one member is one human across venues. *Who loses today:* members, who must re-disclose their identity to every organisation they join, and the organisations, which carry the liability of holding that data and still cannot prove to outsiders that their membership rolls are Sybil-free.

**A DRep assessing a treasury-withdrawal request.** Proposer reputation already weighs heavily in DReps' decisions, and DReps check the claims made by metadata authors off-chain. What is missing is a dedicated, verifiable governance identity for proposers beyond metadata author keys: a key can be replaced, and nothing links it to a unique person, so a requester with a poor history can return under a new one. *Who loses today:* DReps, who must verify proposer claims by hand each time; honest repeat requesters, whose record is harder to prove; and the treasury.

**Anyone needing to tell a human from an agent in governance.** As agents proliferate, participants and tooling need to know whether a governance action, or a voice in off-chain debate, comes from a human or from an automated identity. Today the only filters are the governance-action deposit (currently ₳100,000) and manual perception; bot fleets and coordinated fake accounts are otherwise indistinguishable from genuine participation. *Who loses today:* every reader of governance debate, who cannot weigh an argument by the humans behind it; and tooling builders, who have no signal to filter on.

## Goals

The primary objective is that Cardano governance can establish that a participant is a unique human, privacy-preservingly, so that person-based and identity-dependent mechanisms become possible, without disrupting consensus-critical, stake-weighted voting. Goals are ranked by importance.

### Uniqueness (Sybil resistance)

One human can obtain at most one usable personhood assertion per governance context, and this holds under a plurality of independent credential issuers operating under an explicit trust model. *Acceptance criteria:* in a demonstration venue, a participant cannot manufacture multiple person-votes by splitting wallets or identities, including by obtaining credentials from more than one issuer; the design admits multiple independent issuers rather than depending on a single authority.

### Privacy

Personhood is asserted without revealing the person's real-world identity, and assertions are not linkable across contexts. *Acceptance criteria:* the voter's identity is not disclosed on-chain; two of a person's votes in different governance contexts cannot be linked by anyone other than the holder; any linkage is at the holder's choice.

### On-chain verifiability alongside existing governance

Governance logic (a Plutus script) can check a personhood assertion against an anchored root of trust for the credential issuers, and the mechanism runs alongside stake-weighted voting rather than replacing or altering it. *Acceptance criteria:* the check is performed by on-chain logic; valid issuers are anchorable without a consensus-layer change where possible; a personhood-weighted signal runs in Info actions, membership bodies or DAOs without changes to stake-weighted governance; the design states how a revoked or expired credential is handled, even if full lifecycle implementation is deferred; a personhood attestation can accompany the response of any participant, including DReps, SPOs and CC members, alongside their stake-weighted vote.

### Non-goals

- **Not a replacement for stake-weighted voting.** The problem is the absence of a personhood option, not the removal of capital-weighting. A solution is complementary.
- **Not a suggested voting model.** Whether the ecosystem should adopt one-person-one-vote, quadratic or hybrid voting, and whether to adopt any at all, is a separate, downstream governance decision.
- **Not the design of a specific identity provider or KYC scheme.** The problem is the primitive and its trust model, not a particular issuer.
- **Not concentration or incentives.** Those are [CPS-0033] and [CPS-0020]. This CPS is coordinated with, but distinct from, both.
- **Not proof of independence.** Personhood establishes that a participant is a unique human, not that they act freely or on their own behalf; coercion and hidden influence remain possible.
- **Not uses beyond governance.** Verifying human community membership has value beyond voting, for member-based organisations and wider ecosystem affiliations. This CPS is scoped to governance.

### Explored Alternatives

Several existing approaches partially address the gap. None provides what the Problem section identifies as missing: a reliable, privacy-preserving way to establish that a participant is a unique person, usable by on-chain governance logic.

**Off-chain polling tools.** Ekklesia, Cardano Ballot and Summon are used today for Intersect polls and community votes. They can approximate a per-person signal, but they rely on identity established off-chain by the operator (wallet ownership, account registration, or operator-held membership lists), their results do not bind to on-chain governance actions, and their Sybil-resistance rests on the operator's own checks rather than on a verifiable property. They solve the venue problem, not the personhood problem.

**Centralised KYC and membership registers.** Membership organisations can and do verify members directly. This establishes uniqueness within one organisation but is not portable (each venue re-verifies), is not privacy-preserving (the organisation holds identifying data and the member must disclose it repeatedly), and is not verifiable by anyone outside the organisation. It also concentrates trust in a single issuer, which is the opposite of what a governance primitive should do.

**The governance-action deposit as a spam filter.** The ₳100,000 deposit deters frivolous governance actions. It does not distinguish humans from agents (an agent with funds clears it) and it does nothing for the voting side, where the question is who is voting rather than who is proposing. It is a cost filter, not a personhood filter.

**Stake-weighting alone.** Retaining stake-weighting as the only mechanism is a legitimate position and this CPS does not argue against it. But it leaves every identity-dependent function in the Problem section without a verifiable basis, and it means the ecosystem cannot even run a person-based signal in a low-stakes venue to learn whether it wants one. The cost of the status quo is the absence of the option.

**Manual review and social trust.** Communities currently rely on reputation built through visible participation, and on DReps' own judgement about who is behind a proposal or a voice. This works at small scale and fails as participation grows, as pseudonymous keys multiply, and as agents become capable of sustaining a plausible presence.

## Open Questions

Any CIP proposing a solution should address the following.

1. **Uniqueness method, trust model, and issuer anchoring.** Which personhood or uniqueness methods (biometric, government-ID or KYC-anchored, social-graph, zero-knowledge credential schemes) are suitable, what trust assumptions does each carry, and how are valid issuers (the root of trust) anchored, ideally without a ledger change? How is revocation and refresh handled? A working choice may suffice for a demonstrator; the definitive evaluation is downstream.

2. **Cross-issuer Sybil-resistance.** If multiple issuers exist, what stops one human from obtaining personhood credentials from several and voting more than once?

3. **Plutus-compatible authentication.** How is a personhood credential verified in a way compatible with Plutus? The authors' initial review of [CIP-0179] suggests that of its two mechanisms for authenticating a participant's credential, one is not compatible with Plutus scripts and the other can be used only for governance-related actions, which would imply a third mechanism, an extension to [CIP-0179], and a dedicated security analysis. A new role tag may also be needed, since the existing roles (DRep, SPO, CC, stakeholder, keyholder) are orthogonal to "person". This review requires cross-checking with the [CIP-0179] authors.

4. **On-chain feasibility.** Do candidate cryptographic constructions fit Cardano's constraints? Candidate constructions may depend on elliptic curves or pairing-friendly curve families that Cardano does not currently support in Plutus, and any construction must meet script memory and CPU budgets. What is the minimum ledger or Plutus change, if any, that a feasible construction requires?

5. **Binding to a voting identity and resolving outcomes.** How is personhood bound to a DRep ID or other voting identity, what is the precise logic that resolves a person-based or hybrid outcome, and how do personhood-weighted results carry legitimacy alongside stake-weighted ones? Whether and how the community adopts any of this is out of scope for the primitive, but the question shapes solution design. By what criteria would a personhood-weighted signal improve decisions at all, given that participants without stake at risk may be more exposed to cheap, AI-scaled disinformation and manipulation? And how should a personhood-weighted result that conflicts with a binding stake-weighted vote be presented, so that it does not undermine confidence in governance?

6. **Privacy model.** What metadata leaks in practice, how is unlinkability across votes guaranteed, and what is the threat model for an adversary who controls one or more issuers? How should unlinkability by default be reconciled with a holder's wish to disclose their own voting record to build reputation (Use Case 3), given that the ability to prove how one voted also enables vote-selling and coercion? Note that [CIP-1694] votes are currently public, so this question arises only where a personhood-based mechanism introduces ballot secrecy.

7. **Relationship to existing standards.** How does a solution relate to [CIP-0179] (surveys and polls); to governance metadata under [CIP-0100] and [CIP-0108], which a proposer's personhood attestation could extend through its own JSON-LD context without changing either standard; to [CIP-0169] and [CIP-0185], which could recognise such an attestation; and to W3C [Decentralized Identifiers][DID] and [Verifiable Credentials][VC]?

8. **Cost and adoption economics.** What does it cost to issue and verify a personhood credential, who bears that cost, and how is it kept low enough to be viable when governance participants are currently uncompensated and community approval for further governance funding is difficult to obtain? Self-sovereign identity deployments have repeatedly stalled on agreeing issuer and verification standards and on who pays for verification; a solution should state its issuer onboarding model and its per-verification cost, and whether any part of it depends on treasury funding.

## References

- [CIP-1694], A First Step Towards On-Chain Decentralized Governance
- [CIP-0100], Governance Metadata
- [CIP-0108], Governance Metadata - Governance Actions
- [CIP-0169], Governance Metadata - On-Chain Binding
- [CIP-0179], On-Chain Surveys and Polls
- [CIP-0185], Governance Action Addendums
- [CPS-0007], Voltaire era Governance
- [CPS-0020], Governance Stakeholder Incentivization
- [CPS-0033], DRep Voting Power Concentration
- A. R. Choudhuri, S. Garg, K. Lee, H. Montgomery, G. V. Policharla, R. Sinha, [A Cryptographic Framework for Proof of Personhood][ePrint-2026-333], Cryptology ePrint Archive 2026/333 (formalises Sybil-resistance, authenticated personhood and unlinkability for personhood credentials; reference implementation: [zkbk])
- P. Gaži, A. Kiayias, A. Russell, [Stake-Bleeding Attacks on Proof-of-Stake Blockchains][stake-bleeding], 2018 (Crypto Valley Conference on Blockchain Technology)
- W3C, [Decentralized Identifiers (DIDs) v1.0][DID]
- W3C, [Verifiable Credentials Data Model][VC]
- Off-chain governance tooling referenced as current alternatives: Ekklesia, Cardano Ballot, Summon.

## Acknowledgements

We thank Nicolas Cerny (Cardano Foundation) for his review of an earlier draft.

AI tools were used to assist with drafting and editing this document; all content was reviewed by the authors.

## Copyright

This CPS is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

<!-- Reference links -->

[CIP-0100]: https://cips.cardano.org/cip/CIP-0100
[CIP-0108]: https://cips.cardano.org/cip/CIP-0108
[CIP-0169]: https://cips.cardano.org/cip/CIP-0169
[CIP-0179]: https://cips.cardano.org/cip/CIP-0179
[CIP-0185]: https://cips.cardano.org/cip/CIP-0185
[CIP-1694]: https://cips.cardano.org/cip/CIP-1694
[CPS-0007]: https://cips.cardano.org/cps/CPS-0007
[CPS-0020]: https://cips.cardano.org/cps/CPS-0020
[CPS-0033]: https://cips.cardano.org/cps/CPS-0033
[ePrint-2026-333]: https://eprint.iacr.org/2026/333
[zkbk]: https://github.com/LF-Decentralized-Trust-labs/zkbk
[stake-bleeding]: https://eprint.iacr.org/2018/248
[DID]: https://www.w3.org/TR/did-core/
[VC]: https://www.w3.org/TR/vc-data-model/
