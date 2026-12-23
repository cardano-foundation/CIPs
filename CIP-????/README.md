---
CIP: "?"
Title: Post-Quantum Technical Migration Roadmap
Category: Consensus
Status: Proposed
Authors:
  - Dmytro Kaidalov <dmytro.kaidalov@iog.io>
  - Jia Liu <jia.liu@iog.io>
  - Jesus Diaz Vico <jesus.diazvico@iog.io>
  - Christian Badertscher <christian.badertscher@iog.io>
  - Raphael Toledo <raphael.toledo@iog.io>
Implementors: []
Discussions:
  - Original PR: https://github.com/cardano-foundation/CIPs/pull/1371
Solution To:
  - CPS-0030: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0030
Created: 2026-11-16
License: CC-BY-4.0
---

## Abstract

This CIP proposes an initial technical roadmap for migrating Cardano's
core components to post-quantum (PQ) cryptography. It covers pool
identities and block-production keys, payment and stake credentials,
governance authorization and historical verification. It develops
candidate migration paths for each component separately to make their
mechanisms, constraints and dependencies easier to assess. Eventually,
changes could be developed separately or together, depending on what is
technically preferable.

We carried out preliminary assessments, developed prototypes and measured
network performance to inform this proposal. The goal is to clarify which
components have viable migration paths today and where gaps and
bottlenecks require further research. The CIP provides a shared, revisable
baseline for broad community and focused engineering discussion, from
which component CIPs can develop concrete specifications. Final primitive
selection, activation dates and treatment of unmigrated funds remain open.

<details>
  <summary><h2>Table of contents</h2></summary>

- [Abstract](#abstract)
- [Motivation: Why is this CIP necessary?](#motivation-why-is-this-cip-necessary)
  - [The migration problem](#the-migration-problem)
  - [Purpose, scope and intended outcome](#purpose-scope-and-intended-outcome)
  - [Related proposals](#related-proposals)
- [Specification](#specification)
  - [1. Technical assessment](#1-technical-assessment)
    - [1.1 Protection goals](#11-protection-goals)
    - [1.2 Cardano components and quantum exposure](#12-cardano-components-and-quantum-exposure)
    - [1.3 PQ signature candidates and trade-offs](#13-pq-signature-candidates-and-trade-offs)
    - [1.4 Performance impact of PQ migration](#14-performance-impact-of-pq-migration)
    - [1.5 Readiness for migration design](#15-readiness-for-migration-design)
  - [2. Component migration paths](#2-component-migration-paths)
    - [2.1 Pool identities, cold keys and operational certificates](#21-pool-identities-cold-keys-and-operational-certificates)
    - [2.2 Block signing and key-evolving signatures (KES)](#22-block-signing-and-key-evolving-signatures-kes)
    - [2.3 Slot leader election and randomness](#23-slot-leader-election-and-randomness)
    - [2.4 Payment and stake credentials](#24-payment-and-stake-credentials)
    - [2.5 Governance credentials](#25-governance-credentials)
    - [2.6 Native scripts and Plutus](#26-native-scripts-and-plutus)
    - [2.7 Recovery mechanisms for unmigrated credentials](#27-recovery-mechanisms-for-unmigrated-credentials)
    - [2.8 Historical verification and checkpoints](#28-historical-verification-and-checkpoints)
- [Rationale: How does this CIP achieve its goals?](#rationale-how-does-this-cip-achieve-its-goals)
  - [Open questions and research priorities](#open-questions-and-research-priorities)
- [Path to Active](#path-to-active)
  - [Acceptance Criteria](#acceptance-criteria)
  - [Implementation Plan](#implementation-plan)
- [References](#references)
- [Copyright](#copyright)

</details>

## Motivation: Why is this CIP necessary?

### The migration problem

A cryptographically relevant quantum computer is one capable of breaking
the public-key cryptography on which a system relies. Shor's algorithm
would allow such an attacker to recover Cardano's classical signing keys
from their public verification keys. The consequences extend beyond
unauthorized payments: an attacker could compromise pool authorization,
block production and governance, and create competing forks by forging
long stretches of previously settled chain history.

Quantum computing research has made substantial progress in the past years,
but major technical challenges remain in building machines large and
reliable enough to carry out these attacks. Whether and when such a
machine will become practical [remains uncertain][quantum-outlook].

Preparing for this transition takes time. The US National Institute of Standards
and Technology (NIST) has published PQ signature standards and transition
guidance. Its final [IR 8547][nist-transition], published in October 2026,
sets deprecation after 2030 and disallowance after 2035 for the covered
quantum-vulnerable algorithms. These dates could serve as a baseline for
planning, but we expect them to be adjusted in light of recent advances
in AI-assisted cryptanalysis, including the findings reported by
[OpenAI and Anthropic][cryptanalysis-announcement]. In its
[statement of December 3, 2026][nist-acceleration], NIST urged organizations to
accelerate migration and announced that a more aggressive deprecation
timeline would follow. The US National Security Agency (NSA) also
[called for immediate acceleration][nsa-acceleration] of PQ migration
for National Security Systems. PQ migration therefore
now matters both for protection against quantum adversaries and for addressing
potential weaknesses in existing classical public-key cryptography.

Cardano should therefore prepare for the possibility that PQ cryptography
needs to be introduced as early as 2027. This requires advancing research,
implementation and ecosystem coordination now, with deployment priorities
guided by security needs and component readiness. The
[strategic roadmap][roadmap-paper], particularly its discussion of protection
goals and reference timelines in Section 4,
provides broader planning context and guidance. It can be adjusted as new
evidence emerges.

Migration itself introduces costs and risks. Larger signatures can
permanently increase storage, bandwidth and fees, or reduce the number of
transactions that fit in a block. New cryptographic implementations add
opportunities for bugs, side-channel leakage and integration errors.
Changes to key management can make familiar backup and recovery practices
unsafe. Protocol changes also consume engineering and review capacity
that must be sustained after activation.

User coordination is a separate challenge. Moving funds requires usable
wallets, hardware support and custody procedures, followed by action from
many independent holders. Even correct software cannot remove mistakes
in address selection, lost recovery material, fraudulent migration
instructions or failures during institutional signing ceremonies. A
compressed migration window could increase these losses. 

Migration therefore needs careful planning, with enough time to assess
the options and avoid rushing decisions. Early research, prototypes and
migration tooling help evaluate these trade-offs before activation and
retirement decisions are made.
The pace of migration should reflect evolving quantum threats and advances
in classical cryptanalysis, alongside the costs and risks of changing the
system.

This CIP focuses on the engineering work needed to migrate Cardano's core
components, while also considering the costs and practical challenges for
users and stake pool operators (SPOs).

### Purpose, scope and intended outcome

This proposal establishes common constraints and concrete migration
directions for scrutiny. Focused component CIPs can develop from it to
define exact specifications and activation procedures. The
baseline should establish a shared technical direction and help align
research and engineering efforts across components.

Migration paths are described separately for each component to make their
technical requirements and intermediate states easier to assess. Each
path identifies dependencies on other components and the protection
achieved at each step. Implementation can combine transitions where
shared validation changes, testing or SPO procedures make a joint
upgrade preferable.

The core scope covers Praos consensus and the credentials used for
payments, staking and governance. This includes the stake credentials
used for pool ownership and reward accounts.

Two supporting reports inform the migration proposals for these
components. The [primitives assessment report][primitives] evaluates
candidate PQ primitives and their cryptographic performance. The
[PQ performance assessment report][benchmarks] examines the impact
of integrating PQ cryptography into Cardano, with measurements and
projections of storage, transaction capacity and block diffusion. The
[strategic roadmap][roadmap-paper] covers wider coordination and policy
considerations.

The proposal responds to the Cardano Problem Statement
[CPS-0030, Quantum-secure settlement layer][cps30]. The CIP also
considers the changes needed in scripts, wallets and related protocols to
support migration. Migration of applications, bridges, partner chains and
scaling protocols is outside this CIP's scope and would need separate
proposals.

The intended outcome is sufficient agreement among engineering and
research teams to use this baseline for work over the coming years,
with revisions as evidence develops. Component deployment would build on
the resulting specifications, security review and integrated testing,
alongside the applicable governance decisions.

### Related proposals

Several CIPs and proposals already develop more detailed specifications
for parts of the migration discussed here. This CIP provides the broader
technical context and identifies dependencies across these efforts:

- [Post-Quantum Credential Migration (CIP draft, PR #1346)][credential-migration]
  proposes credential and address formats, algorithm management and
  migration rules for governance participants and users.
- [Post-quantum additions to CIP-0175 (draft amendment, PR #1373)][pool-pq-readiness] propose
  pool cold-key rotation and PQ governance hot credentials.
- [ML-DSA-44 KES Leaf for Post Quantum Consensus (CIP-0213 draft, PR #1341)][kes-leaf]
  specifies an ML-DSA-44 leaf for Cardano's key-evolving signatures, with
  an encoding and test vectors.
- [ML-DSA and SLH-DSA Signature Verification Builtins (CIP-0206)][cip206],
  merged into the CIP repository through [PR #1300][cip206-pr], specifies
  Plutus verification builtins for ML-DSA and SLH-DSA signatures.
- [Legacy Signature Retirement (CIP draft, PR #1347)][legacy-retirement] proposes
  rules for retiring classical credentials and recovering access to
  unmigrated value.
- [Unclaimed Property (CIP draft, PR #1348)][unclaimed-property] proposes a policy for
  legacy value that remains unrecovered after signature retirement.
- [Post-Quantum ZK Signatures for HD Wallets (CIP-0197 draft, PR #1242)][cip197-draft]
  explores authorization through zero-knowledge proofs of wallet-seed
  knowledge, with potential relevance to legacy credential recovery.

## Specification

### 1. Technical assessment

The changes required for PQ migration span Cardano's consensus, ledger,
networking and supporting infrastructure. This CIP focuses on cryptographic
components represented in on-chain data, including block authentication,
transaction witnesses and credentials. Migration of networking protocols
and supporting infrastructure is not considered in this CIP, although we
assess how the on-chain changes affect network performance and what support
they require.

The cost of replacing each primitive depends on where and how often it is
used. We therefore begin with an overview of
the components in scope, their quantum exposure and possible replacements.
We then compare PQ signature candidates and review the main performance
findings. Section 2 develops migration paths component by component,
building on this assessment.

#### 1.1 Protection goals

The migration aims to preserve Cardano's security properties against
quantum attacks. The following goals, aligned with the
[strategic roadmap][roadmap-paper], provide a basis for assessing
the proposed replacements and migration paths.

| Component | Protection goal |
| --- | --- |
| Payments | Prevent forged signatures from authorizing spending of protected funds. |
| Stake | Prevent forged delegation changes and reward withdrawals. |
| Governance | Prevent forged votes and unauthorized replacement of voting credentials. |
| Block production | Prevent pool impersonation and forged block signatures, preserving the leader-selection and randomness properties required by consensus. |
| Historical verification | Allow new or returning nodes to identify the authentic chain, including the records that established replacement keys. |

*Table 1. Protection goals by component.*

The migration needs to address all these goals, although they may be reached
at different stages. For example, PQ signatures
can protect payment credentials while consensus components remain
vulnerable. Each migration path should explain what protection it achieves,
which other components it depends on and what remains exposed.

#### 1.2 Cardano components and quantum exposure

Cardano uses cryptography in block headers and transactions.
Headers establish which pool produced a block and whether that pool was elected to do so.
Transaction witnesses supply the verification keys,
signatures or scripts needed to authorize ledger actions. These roles
place different requirements on their PQ replacements, as assessed in
the [primitives report][primitives] and the
component overview in the [PQ performance assessment report][benchmarks].

| Component | Current role | Quantum exposure | Replacement direction | Main constraints |
| --- | --- | --- | --- | --- |
| Pool cold keys and operational certificates (OpCerts) | Ed25519 cold keys authorize pool management and certify block-signing keys. The cold public-key hash defines the pool ID. | Key recovery allows forged certificates and pool-management actions. | PQ cold signatures with support for cold-key rotation. | Cold signing is infrequent, but OpCerts are currently included in every block header. Preserve existing delegations when replacing the cold key. |
| Block signing | Key-evolving signatures (KES) over Ed25519 authenticate headers. Evolving the secret key and erasing old secrets protects earlier signing periods. | Public keys exposed in KES signatures allow recovery of period signing keys, including for past periods. | PQ KES constructions preserving key evolution and erasure. | One signature per header, fast verification and safe signer state through restarts and recovery. |
| Slot leader election and randomness | A verifiable random function (VRF) lets a pool privately check slot eligibility and publish a proof. Its outputs also contribute to epoch randomness. | Recovering a pool's VRF secret key exposes its leader schedule and lets an attacker compute its VRF outputs and proofs. | A practical PQ VRF remains a research dependency. Alternative leader-election designs need separate analysis. | VRF output unpredictability and uniqueness, proof size, verification cost and resistance to epoch randomness manipulation. |
| Payment credentials | Ed25519 key witnesses authorize spending. | Recovery of an exposed key enables unauthorized spending. | PQ key credentials. | Witness size, transaction capacity, fees and wallet recovery. |
| Stake credentials | Ed25519 key witnesses authorize delegation and reward withdrawals. Stake credentials also identify pool owners and pool reward accounts. | Forged actions can redirect delegation or steal rewards. | PQ stake credentials, with delegation re-established during fund migration. | Keep stake snapshots, links to funds, delegation and rewards consistent during migration. |
| Governance credentials | Delegated representatives (DReps) and Constitutional Committee members use credentials separate from payment and stake credentials. | Key recovery enables forged votes or credential-management actions. | PQ credentials for each governance role. | Separate registration and replacement rules, including the committee's cold/hot credential roles. |
| Script signature checks | Native scripts use Ed25519. Plutus provides builtins for Ed25519 and for [ECDSA/Schnorr over secp256k1][cip49], plus [BLS12-381 operations](https://cips.cardano.org/cip/CIP-0381) that enable BLS signature verification. | Forged signatures can authorize spending or other actions protected by those checks. | New PQ verification builtins to help existing applications migrate. | Signature and key sizes, verification costs and existing applications' upgrade paths. |
| Historical verification | Old headers and transactions establish the chain history and earlier key registrations. | Forged historical signatures and proofs can support competing histories. | PQ-authenticated checkpoints of chain history. | Establish an authentic checkpoint that new nodes can trust. |

*Table 2. Cardano components, their quantum exposure and replacement directions.*

Note that payment, stake and governance credentials can also use scripts,
whose quantum exposure depends on the checks they perform. Our
[Plutus benchmarks (Section 4)][primitives] show that some PQ signature schemes,
including SLH-DSA variants, can already be verified within transaction
limits using existing builtins. This makes PQ protection for the actions
authorized by these scripts feasible even today without changes to the Cardano
protocol.

Hashes need a separate assessment. They identify keys and scripts, commit
to block headers, block bodies and transaction data, and support key
evolution. Their security
against quantum attacks depends on the required hash property, output
length and construction. Each use needs review before deciding whether
its parameters or algorithm must change.

The dependency chart below connects credential protection to consensus and
governance. A stake credential controls delegation but does not authorize
spending. A payment-key compromise can nevertheless change stake ownership
by moving the funds. DRep and committee voting use their own credentials,
while stake pool voting uses the pool's cold key, as described in
[CIP-1694][cip1694].

```mermaid
flowchart TB
  PAY["Payment credential"] -->|attaches funds to|STAKE["Stake credential"]
  PAY -->|controls funds|PDIST(["Pool stake distribution"])
  PAY -->|controls funds|DDIST(["DRep stake distribution"])
  STAKE -->|delegates to pool|PDIST
  STAKE -->|delegates to DRep|DDIST
  PDIST -->|stake weight|BLOCK(["Block production"])
  PDIST -->|SPO voting weight|GOV(["Governance"])
  DDIST -->|DRep voting weight|GOV
  GC["DRep and committee credentials"] -->|authorize vote|GOV
  COLD["Pool cold key<br/>defines pool identity"] -->|authorizes through OpCert|KES["KES key"]
  KES -->|signs header|BLOCK
  COLD -->|registers|VRF["VRF key"]
  VRF -->|eligibility proof|BLOCK
  COLD -->|authorize vote|GOV
```

*Figure 1. Dependencies between credentials, block production and
governance. Rectangles are keys and credentials. Rounded nodes are the
ledger state and protocol outcomes that rely on them. An arrow from A to
B means that B relies on A, so a compromise of A also affects B.*

These dependencies mean that component migrations need to be assessed
together. Migrating one component does not protect it if its dependencies remain classical. For example, forged delegations can still
undermine consensus even after the block
production components (KES, cold-key signatures and VRF) have migrated.

Other related Cardano protocols, such as [Hydra][hydra], [Mithril][mithril] and
[Leios][leios], have their own migration requirements. For example, Leios
relies on signature aggregation to produce compact certificates from
committee votes. Migrating these votes to PQ signatures also requires a
compatible PQ aggregation scheme. The [aggregation assessment (Section 8)][primitives]
reviews candidate constructions and
performance questions, although this CIP does not consider the migration
of these protocols in detail.

#### 1.3 PQ signature candidates and trade-offs

The component overview shows that replacing Ed25519 signatures accounts
for much of the migration work, alongside changes to KES, VRFs and other
constructions. PQ signatures are substantially larger, and their signing
costs and operational requirements also vary. Different Cardano components
may therefore favour different schemes. This section compares the main
candidates that we will use when discussing each component's migration.
It summarizes our experiments and prototypes, with the full analysis and
benchmark methods in the [primitives report][primitives].

The candidates fall into two main families:

- Lattice-based signatures rely on the difficulty of mathematical problems
  on structured lattices.
- Hash-based signatures rely on the security of cryptographic hash
  functions.

Some hash-based schemes are *stateful*: the signer must record
which one-time keys it has used and prevent their reuse. Stateless schemes
avoid this requirement, making them easier to use safely.

The table presents selected schemes from our assessment that we will
refer to later in this CIP, with Ed25519 as the current baseline.
The [primitives report][primitives] provides the full assessment, covering a wider range of
schemes and parameter variants. Total bytes is the sum of the public-key and
signature sizes, excluding Cardano encoding overhead.
Signing and verification times come from
[native benchmarks (Section 3.2.1)][primitives] on an Intel Core i7-1260P
laptop, with hardware SHA-256
acceleration where applicable.

[NIST security categories][nist-security-categories] range from 1 to 5,
with higher numbers indicating stronger security targets. For example,
categories 1 and 5 correspond roughly to $2^{128}$ and $2^{256}$ guesses
in a classical brute-force attack.

##### Signature schemes and measurements

| Scheme and parameters | Family / signing state | NIST category | Public key (bytes) | Signature (bytes) | **Total bytes** | Sign / verify (ms) | Standardization |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Ed25519 (baseline) | Elliptic curve / stateless | Not PQ | 32 | 64 | **96** | 0.0134 / 0.0308 | Specified in [RFC 8032][rfc8032]. |
| ML-DSA-44 | Lattice / stateless | 2 | 1,312 | 2,420 | **3,732** | 0.1772 / 0.0610 | Final standard: [FIPS 204][fips204]. |
| Falcon-512 | Lattice / stateless | 1 | 897 | 666 | **1,563** | 0.1322 / 0.0230 | Selected by NIST. FN-DSA standard is under development. |
| SLH-DSA-SHA2-128s | Hash / stateless | 1 | 32 | 7,856 | **7,888** | 184.9 / 0.191 | Final standard: [FIPS 205][fips205]. |
| XMSS-SHA2_10_256 | Hash / stateful | 5 | 68 | 2,500 | **2,568** | 0.1053 / 0.1217 | [RFC 8391][rfc8391], with selected parameters approved in [NIST SP 800-208][sp800208]. |

*Table 3. Selected signature schemes and measurements.*

These schemes also have properties that can make them suitable for one
application but difficult to use in another. For example, Falcon-512 has the smallest
key-plus-signature payload in this comparison, but its signing algorithm
needs careful implementation to prevent attacks that could expose the
secret key. The
Module-Lattice-Based Digital Signature Algorithm (ML-DSA) avoids these
particular complications, making it easier to support in user wallets,
although its larger payload increases substantially on-chain costs.

The eXtended Merkle Signature Scheme (XMSS) also offers a smaller combined
payload than ML-DSA-44, but its statefulness makes wallet use challenging.
Users must ensure that one-time signing keys are never reused, which
makes them difficult to manage safely. XMSS-based constructions could
still be useful for KES, where pool
operators already manage evolving signing keys and erase obsolete secrets
(see more details in [Section 2.2.3](#223-slot-indexed-xmss-and-signer-state)).

Different Cardano components have their own security and operational requirements, which affect the suitability of the schemes discussed above.
Section 2 discusses these requirements and the corresponding migration
trade-offs.

#### 1.4 Performance impact of PQ migration

The larger PQ keys and signatures are one of the main constraints on PQ
migration. A blockchain has limits on how much data it can propagate
through the network and store on-chain. Larger witnesses leave room for
fewer transactions, while larger blocks require more storage and take
longer to reach other nodes. We need to understand these costs early to
guide migration decisions and the technical roadmap.

The impact depends on where the cryptography is used. KES signatures and
VRF proofs appear once per block. Cold keys sign infrequently, but
operational certificates carrying a cold-key signature are repeated in
every header. Each transaction
carries witnesses, so their total size grows with the number of
transactions and signing keys. Verification costs also need to fit within
node processing budgets.

Our [PQ performance assessment report][benchmarks] brings together
various evaluations and experiments to assess these effects:

- Historical mainnet data provides transaction structures and volumes for
  projecting storage growth and transaction capacity with larger witnesses.
- Mainnet block-adoption timings show how propagation varies with block
  body size.
- Network simulations vary header and body sizes across different
  topologies to examine their effects on diffusion.
- A devnet experiment integrates ML-DSA into KES, cold-key signatures
  and transaction witnesses, testing the changes in actual node software.

The main goal of these experiments is to understand the scale of the
performance impact, rather than obtain precise mainnet performance
estimates, which are difficult to produce in simulations and testnets.
We therefore use several methods to examine the same effects. Agreement
between them gives us more confidence in the overall findings and a basis
for choosing migration directions to explore in greater depth and with
more precise measurements.

This subsection summarizes the main insights obtained from the experiments.
The full results and descriptions of the methods are available
in the [PQ performance assessment report][benchmarks].

##### 1.4.1 Transaction capacity and storage

Larger transaction witnesses have the greatest performance impact among
the replacements we examined. To estimate this impact, we analyzed
60,334 transactions from 11,000 sampled mainnet blocks spanning
May–September 2026. The sampled transactions have
an average size of 1,164 bytes and an average of 1.41 signatures each.

Table 4 estimates how many such transactions could fit in a full block under the
existing 88 KiB block body limit after replacing their signatures and
public keys with different PQ alternatives.

| Signature scheme | Signature + public key size | Capacity retained |
| --- | ---: | ---: |
| Ed25519 (current baseline) | 96 B | 100% |
| Falcon-512 | 1.6 kB | 36% |
| ML-DSA-44 | 3.7 kB | 19% |
| SLH-DSA B-10 | 4.4 kB | 16% |
| SLH-DSA-128s | 7.9 kB | 10% |

*Table 4. Projected capacity with larger transaction signatures, assuming
the historical transaction mix and unchanged block limits and production
rate.
Source: [PQ performance assessment report][benchmarks], Section 4.4.*

For the illustrative 3.7 kB case (ML-DSA-44's size), mean
transaction size grows from 1,164 to 6,228 bytes. Keeping the 88 KiB block
body limit would therefore reduce transaction capacity to about one fifth.
In this case, about 2% of sampled transactions would exceed the current
16,384-byte transaction size limit. Supporting these operations would
require changes to how applications construct transactions or an increase
in that limit.
Preserving the original transaction capacity would require
block bodies of roughly 482 kB. At full utilization, annual body storage
would grow from about 142 GB to 760 GB, excluding headers. These estimates help us understand the scale of the changes. The actual capacity
reduction depends strongly on future transaction structure, including the number
of witnesses and the amount of other data. For example, larger witnesses
can increase the size of a simple payment proportionally more than a
transaction that already carries substantial script data. Our interactive
[PQ chain growth calculator][growth-calculator] lets readers explore how
different cryptographic sizes and traffic scenarios affect capacity and
storage growth.

The devnet experiment with modified Cardano nodes using ML-DSA confirms
a throughput reduction of a similar scale for the tested payment
transactions.

Whether larger blocks can safely compensate for this loss of capacity
remains an open question. Larger blocks take longer to propagate, and
consensus security depends on blocks reaching nodes within the protocol's
time budget. We examine these diffusion costs next.

##### 1.4.2 Block diffusion

We assessed block diffusion using different methods: simulations with different
topologies, devnet experiments with modified Cardano nodes and historical
mainnet observations. The main goal was to understand the added cost of
larger headers and bodies, helping us assess how far their size limits
could increase.

For body sizes up to about 90 kB, the different methods indicate a similar
scale of added delay: roughly 6–15 ms per additional kB for blocks to reach
95% of nodes. Mainnet observations give an
estimate of 7.3 ms per kB for adoption by 95% of reporting relays. The
figure below shows absolute block adoption times on mainnet for different
block body sizes. These observations were used to estimate the added
delay per kB, showing roughly how much additional block data slows adoption.

![Mainnet block adoption times by body-size range, showing median per-block p50 and p95.](images/mainnet-adoption.svg)

*Figure 2. Time from slot start for 50% (p50) and 95% (p95) of reporting
relays to adopt a block. Points show median times for each block-size
range, based on 5,259 mainnet blocks from June–September 2026.
Source: [PQ performance assessment report][benchmarks], Section 5.1.*

Simulations and devnet measurements show a similar scale of added cost,
although their timing definitions and network populations differ.
Experiments with larger bodies (up to 460 kB), also show that delay does not grow linearly. Larger blocks
still take longer to propagate, but the added delay per kB decreases.
These findings suggest there may be room to increase block limits and
justify investigating that option further.

The results for larger headers also give grounds for optimism. The
simulations tested headers up to several dozens of kB. Simulations and devnet results suggest that headers of a few kB could be accommodated
with little added diffusion delay. 

One constraint is that with the [current block-relaying design][block-relaying],
a node waits for the full block before forwarding its header. Larger
bodies can therefore also delay header propagation, as observed in the
[PQ performance assessment report][benchmarks]. Block-size increases need
to be assessed for their wider effects on diffusion and consensus security.

#### 1.5 Readiness for migration design

The primitive assessment and performance experiments help identify which
components have enough evidence to develop concrete migration proposals,
and which still depend on research. The table below gives an initial
assessment of readiness for this engineering work. Deployment would still
require detailed specifications, security review and integrated testing.

- **High:** a supported technical direction exists, with mainly engineering
  and security-review work remaining.
- **Medium:** candidate approaches exist, but substantial design, security or
  performance questions remain.
- **Low:** fundamental research or policy questions remain unresolved.

The "Related proposals" column links to CIPs and drafts that develop
more detailed specifications and migration mechanisms for individual
components (the table will be updated as this work progresses).

| Component | Readiness | Basis and remaining work | Related proposals |
| --- | --- | --- | --- |
| Cold signatures and OpCerts | High | Primitives exists. Mostly engineering work remains: select a scheme, optimize OpCerts and preserve pool delegations during migration (see [Section 2.1](#21-pool-identities-cold-keys-and-operational-certificates)). | [Pool PQ readiness (CIP-0175 draft amendment, PR #1373)][pool-pq-readiness]; [Credential migration (CIP draft, PR #1346)][credential-migration]. |
| Block signing with KES | High | Primitives exists. More efficient alternatives, such as slot-indexed XMSS, may need further research and security analysis (see [Section 2.2](#22-block-signing-and-key-evolving-signatures-kes)). | [ML-DSA-44 KES leaf (CIP-0213 draft, PR #1341)][kes-leaf]. |
| Slot leader election and randomness | Medium | Approaches exist. PQ VRF constructions need further work to reduce proof sizes and verification costs (see [Section 2.3](#23-slot-leader-election-and-randomness)). |  |
| Payment credentials | Medium | Primitives exist. Ways to compensate for larger witnesses need further exploration (see [Section 2.4.3](#243-payment-credentials)). | [Credential migration (CIP draft, PR #1346)][credential-migration]. |
| Stake credentials | High | Primitives exist. Less frequent staking operations should limit the impact of larger witnesses. Delegation is re-established under the new credential during fund migration (see [Section 2.4.4](#244-stake-credentials)). | [Credential migration (CIP draft, PR #1346)][credential-migration]. |
| Governance credentials | High | Primitives exist. Governance operations are expected to generate less witness traffic than payments. Migration must preserve voting authority across credential roles (see [Section 2.5](#25-governance-credentials)). | [Credential migration (CIP draft, PR #1346)][credential-migration]; [Pool PQ readiness (CIP-0175 draft amendment, PR #1373)][pool-pq-readiness]. |
| Script signature checks | High | Primitives and verifier prototypes exist. The main work is adding efficient PQ verification builtins and native-script support (see [Section 2.6](#26-native-scripts-and-plutus)). | [PQ Plutus builtins (CIP-0206)][cip206]. |
| Legacy credentials and unmigrated funds | Low | Treatment and retirement rules need policy decisions. Possible recovery mechanisms require further research (see [Section 2.7](#27-recovery-mechanisms-for-unmigrated-credentials)). | [Legacy signature retirement (CIP draft, PR #1347);][legacy-retirement]<br>[Unclaimed property (CIP draft, PR #1348);][unclaimed-property]<br>[ZK signatures for HD wallets (CIP-0197 draft, PR #1242)][cip197-draft]. |
| Historical verification | Medium | [Lightweight checkpointing][lightweight-checkpointing] already exists. Its coverage and trust assumptions need assessment for PQ migration (see [Section 2.8](#28-historical-verification-and-checkpoints)). |  |

*Table 5. Readiness for detailed component engineering, subject
to revision as designs and evidence develop.*

Note that "readiness" here means having enough evidence to support
developing a concrete specification, while the design details and
deployment schedule remain to be worked out. 
Section 2 describes how each component could migrate and how the changes depend on each other.

### 2. Component migration paths

#### 2.1 Pool identities, cold keys and operational certificates

##### 2.1.1 Current mechanism

A pool's cold key authorizes its block-signing KES key through an
operational certificate (OpCert). The [ledger CDDL][conway-header-cddl] describes their
structure. The fields involved in block authentication are highlighted below:

<pre>
header = [header_body, <strong>body_signature : kes_signature</strong>]

header_body =
  [ block_number     : block_number
  , slot             : slot
  , prev_hash        : hash32 / nil
  , <strong>issuer_vkey      : vkey</strong>
  , vrf_vkey         : vrf_vkey
  , vrf_result       : vrf_cert
  , block_body_size  : uint .size 4
  , block_body_hash  : hash32
  , <strong>operational_cert</strong>
  , protocol_version
  ]

operational_cert =
  [ <strong>hot_vkey        : kes_vkey</strong>
  , sequence_number : sequence_number
  , kes_period      : kes_period
  , <strong>sigma           : signature</strong>
  ]
</pre>

The `header_body` includes `issuer_vkey`, which is the pool's cold public key, and
`operational_cert`. The cold key verifies the cold signature `sigma` over the certificate's
other three fields. The KES key, `hot_vkey`, verifies `body_signature`
over the header body.

The SPO issues a new OpCert before the KES key expires, at most
roughly 90 days after its starting period, so the same certificate is
repeated in every block produced by the pool throughout this period.
Its cold public key and signature
occupy 96 bytes today. A direct PQ replacement, for example with ML-DSA-44, would increase their
combined size to 3,732 bytes: 1,312 bytes for the public key and 2,420 bytes for the signature.

The cold public key also defines the pool identity used by delegators:
`pool_id = hash(issuer_vkey)`. Registering under another key creates
a new pool identity and requires existing delegators to redelegate.
Coordinating this across all affected delegators could be a major migration
challenge. Later in this section, we discuss mechanisms to preserve
existing delegations while allowing pools to rotate their cold keys.

##### 2.1.2 Signature scheme choices

The standardized signature schemes [SLH-DSA][fips205] and
[ML-DSA][fips204] are the main options for pool cold signatures.
SLH-DSA is the more conservative choice because it relies on well-studied
hash-function security assumptions. For SLH-DSA-SHA2-128s, the combined
public key and signature size is 7,888 bytes. The optimizations in
[Section 2.1.4](#214-reducing-opcert-overhead) would carry the signature only when a certificate is
introduced, keeping the average overhead per block small.

ML-DSA-44 has a smaller combined public key and signature size of
3,732 bytes, but its lattice-based construction raises concerns about
possible future attacks exploiting the algebraic structure of lattices.
The [primitives assessment][primitives] analyzes a wider range of schemes
and their trade-offs.

We consider using a hybrid signature scheme that combines a PQ scheme
with the [EdDSA][rfc8032]
as a precaution against unexpected weaknesses in PQ schemes or their
implementations. Cardano currently uses the Ed25519 instance of EdDSA,
which adds 96 bytes for its public key and signature, a small overhead
compared with the PQ options available today. In light of recent advances
in cryptanalysis, variants with higher classical security targets, such
as Ed448, could also be considered. Following the
[hybrid construction in the primitives assessment (Section 2.3)][primitives],
a hybrid signature is accepted only if both the EdDSA and PQ
signatures are valid:

```text
vk_H  = (vk_EdDSA, vk_PQ)
sk_H  = (sk_EdDSA, sk_PQ)
sig_H = (sig_EdDSA, sig_PQ)

Sign_H(sk_H, m) =
    (Sign_EdDSA(sk_EdDSA, m), Sign_PQ(sk_PQ, m))

Verify_H(vk_H, m, sig_H) =
    Verify_EdDSA(vk_EdDSA, m, sig_EdDSA)
    AND Verify_PQ(vk_PQ, m, sig_PQ)
```

Here `vk_H` is the pair of public verification keys and `sk_H` is the pair
of secret signing keys. The verification-key pair is
authenticated as one key. Both signatures cover the same
message and application context, with exact encoding and domain
separation to be specified. This retains protection against forgery while
either component remains secure. 

##### 2.1.3 Pool cold-key rotation

Pools currently cannot rotate their cold keys without requiring holders
to redelegate. We need a mechanism that preserves delegations so operators
can migrate independently of their delegators. Additionally, we want not only to allow pools to
migrate once, but also to preserve this feature for the future, so that
pools have the agility to rotate their cold keys and possibly change
signature schemes.

One option is to preserve pool identities by decoupling the pool ID from
the underlying cold public key. The cold credential would become an
updatable parameter in `pool_params`, stored in the existing pool state
and changed through re-registration. Rotation and header validation could
follow a similar pattern to VRF keys: the pool registers a replacement,
and header validation checks against the applicable registered key through
the ledger view. Keeping pool IDs reduces the impact on external
infrastructure, since existing references to a pool remain valid when its
keys change.

This approach adds **`cold_credential`**, containing the full public key
and its signature scheme identifier, to `pool_params` and allows it to be
updated through re-registration. The [existing CDDL][pool-registration-cddl]
would become:

<pre>
pool_registration_cert = (3, pool_params)

pool_params =
  ( operator         : pool_keyhash
  , vrf_keyhash      : vrf_keyhash
  , pledge           : coin
  , cost             : coin
  , margin           : unit_interval
  , reward_account   : reward_account
  , pool_owners      : set<addr_keyhash>
  , relays           : [* relay]
  , pool_metadata    : pool_metadata / nil
  , <strong>cold_credential  : pool_cold_credential</strong> ; new field
  )

pool_cold_credential =
  [ scheme     : uint
  , public_key : bytes
  ]
</pre>

The `operator` field within `pool_params` is the stable pool ID. On first
registration, it must equal the hash derived from the initial
`cold_credential`.
Existing pool IDs remain unchanged. For new PQ or hybrid credentials, the key hash
should commit to both the scheme identifier and the verification key. The pool ID stays
fixed after registration, even when the cold credential changes. Rotation requires authorization from the current cold key and proof of
possession of the replacement key.

Here, `cold_credential` contains the full verification key rather than a
key hash. Registering the key lets nodes retrieve it
from pool state when verifying OpCerts, avoiding repeated copies in
headers. For example, an [ML-DSA-44][fips204] public key occupies 1,312
bytes, which would otherwise need to be included in the header whenever
a new OpCert is signed and submitted on-chain.

The [CIP-0175 amendment (PR #1373)][pool-pq-readiness] develops the
details of cold-key rotation and also considers a separate update
certificate for pool parameters as an option.

The [Credential migration CIP (PR #1346)][credential-migration]
develops algorithm identifiers, credential hashing and witness formats
in more detail. It also considers an alternative approach where pool IDs remain hashes of the
current cold keys. Each rotation changes the pool ID, and the ledger
remaps existing delegations and transfers the pool registration to the
new ID. Both approaches let operators rotate without asking delegators to act.
Which approach works better should be assessed with ledger and consensus
implementers, considering implementation complexity and the impact on
existing infrastructure.

It is worth noting that key rotation could make it easier to transfer
ownership between parties (e.g., through a sale). The impact of this
should be explored further.

##### 2.1.4 Reducing OpCert overhead

With the full cold public key registered in pool state as described in
[Section 2.1.3](#213-pool-cold-key-rotation), headers can carry the pool ID
in place of that key. We also propose including the cold signature only
when an OpCert is first introduced on a chain and omitting it when that
certificate is reused. The proposed format is shown below (unrelated
header fields omitted):

```cddl
header_body =
  [ ...
  , issuer : pool_keyhash  ; pool ID
    ...
  , operational_cert
    ...
  ]

operational_cert =
  [ hot_vkey        : kes_vkey
  , sequence_number : sequence_number
  , kes_period      : kes_period
  , auth            : [ ? cold_auth ]
  ]

cold_auth =
  [ sigma : cold_signature
  ]
```

On OpCert introduction, `auth` contains the cold signature. The node uses
`issuer` to obtain the pool's active cold public key and signature scheme
from the ledger view, verifies the signature and records the authenticated
certificate in consensus state. The cold public key need not appear in
the header.

On reuse, `auth` is an empty array. The node checks that the certificate
fields match a previously verified certificate from an ancestor header
on the same chain, authenticated by the pool's current cold key. Every
block still carries its KES public key and signature, which the node
verifies as usual.

Existing pools must register their full public key before using this
format. Until then, validation still needs a header-supplied key checked
against the registered hash.

This is one possible reuse design, and the implementation details may
differ. The overall goal is to avoid repeatedly including large
certificate fields, or potentially the entire OpCert, in block headers.
Our historical measurements found certificate changes in only about
0.38% of headers, suggesting that most repeated cold-key data could be
removed, largely compensating for the larger PQ keys and signatures
([PQ performance assessment report][benchmarks], Section 4.3).

##### 2.1.5 Transition

The transition separates support for cold-key rotation from retirement
of classical cold credentials:

1. **Introduce rotation and PQ cold credentials.** A hard fork adds the
   re-registration extension, authority tracking and support for
   the approved replacement schemes. SPOs can then register PQ or hybrid
   cold credentials through the normal transaction flow. Each replacement
   activates at a scheduled point, while the existing cold credential
   remains authoritative until then.
2. **Retire classical-only cold credentials.** At a coordinated cutoff,
   OpCerts and other cold-key actions require an active PQ or hybrid
   credential. Pools that have not migrated cannot continue operating
   under their classical-only credentials. Rotation remains available
   afterwards, authorized by the pool's active credential.

Cold-key updates could follow the existing activation mechanism for VRF
key updates. The exact integration should be confirmed with ledger and
consensus implementers.

At activation, the pool needs an OpCert authenticated by its new cold
key. It can still use the existing KES scheme, so cold-key migration can
proceed independently of PQ KES or VRF deployment. Those components can
follow their own migration paths.

#### 2.2 Block signing and key-evolving signatures (KES)

##### 2.2.1 Current mechanism and requirements

KES signs each block's `header_body` using the hot key authorized by its
OpCert. Cardano's current construction, [Sum6KES][sum6kes], combines
Ed25519 keys for 64 signing periods in a binary tree. Each period lasts
36 hours under current parameters. The tree root is the KES verification
key, which commits to all period verification keys. The
[mainnet parameters][mainnet-kes-parameters] limit OpCert validity to
62 periods, requiring KES key rotation at least every 93 days.

```mermaid
---
config:
  themeVariables:
    fontSize: "14px"
  flowchart:
    padding: 6
    nodeSpacing: 20
    rankSpacing: 18
---
flowchart TB
  ROOT["KES verification key<br/>periods 0–63"]
  ROOT --> L(["H<br/>periods 0–31"])
  ROOT --> R(["H<br/>periods 32–63"])
  L -.->|"… levels 2–4 omitted"| LL(["H<br/>periods 0–1"])
  R -.->|"… levels 2–4 omitted"| RR(["H<br/>periods 62–63"])
  LL --> P0["vk₀"]
  LL --> P1["vk₁"]
  RR --> P62["vk₆₂"]
  RR --> P63["vk₆₃"]
```

*Figure 3. The KES tree has six branching levels and 64 period keys.
Node labels show the periods covered by each subtree.
`H` hashes two child nodes, and each leaf `vk_i` is the
Ed25519 verification key for period `i`.*

At each period boundary, the signer evolves its key and erases obsolete
secrets. This provides forward security: compromise of the current key
does not enable forgery for earlier periods. However, KES signatures reveal Ed25519 public keys, so quantum attacker could use them to recover erased signing keys and sign altered past blocks to rewrite the chain’s history.

A replacement must preserve key evolution and allow a pool to sign
multiple blocks within each KES period. Every block includes a KES signature, so the scheme must be efficient in size and computation to fit block-production and validation budgets.

##### 2.2.2 Proposed KES constructions

We propose retaining the Malkin–Micciancio–Miner (MMM) sum composition
underlying the current KES tree and replacing Ed25519 at the tree’s leaves with a PQ-secure signature scheme.
The [primitives assessment (Section 6)][primitives] evaluates three approaches:
ML-DSA-44, reduced-budget SLH-DSA and slot-indexed XMSS.
As with cold keys, we recommend a hybrid signature at each leaf, combining
EdDSA with the PQ scheme and requiring both signatures to verify.

The [ML-DSA-44 KES Leaf proposal (CIP-0213 draft, PR #1341)][kes-leaf]
develops the ML-DSA-44 option further, specifying the leaf encoding and
providing test vectors.

We propose an optimised `HashedCompactSum6` construction, evaluated in the
[primitives assessment report (Section 6.2)][primitives]. It reduces
signature size in two ways:

1. **Use hashes for period verification keys.** Current KES signatures
   contain the period's signature, two sibling verification keys and the
   hashes linking them to the KES root. Using hashes as tree leaves allows
   us to include only the verification key used for signing, with a
   32-byte hash for its sibling. For schemes with large PQ public keys,
   this can save kilobytes per block header.
2. **Omit hashes the verifier can calculate.** Currently, the signature
   includes hashes that the verifier can recalculate himself, so we can omit them
   and keep only the neighbouring hash at each tree level.  This optimization already exists in [CompactSum6KES][compactsum6kes] in `cardano-crypto-class`, although Cardano's [standard configuration][standard-crypto] still uses `Sum6KES`.

Together, these changes give PQ KES constructions with the following
characteristics (the current scheme is included for comparison).

| Period signing scheme | KES signature (bytes) | Sign (ms) | Verify (µs) | Key evolution, cached (ms) |
| --- | ---: | ---: | ---: | ---: |
| Ed25519 / current `Sum6KES` | 448 | 0.0116 | 24.6 | 0.0110 |
| ML-DSA-44 | 3,924 | 0.2794 | 86.4 | 0.1117 |
| Reduced-budget SLH-DSA bb-6 | 3,584 | 46.0 | 39.5 | 24.9 |
| Cached slot-indexed XMSS | 1,192 | 11.15 | 8.68 | 0.00400 |

*Table 6. Complete KES signatures over 64 periods. PQ rows use
`HashedCompactSum6` and exclude the classical hybrid component.
Timings are from Rust prototypes with hardware-accelerated SHA-256.*

ML-DSA-44 and SLH-DSA were discussed in
[Section 2.1](#21-pool-identities-cold-keys-and-operational-certificates).
The SLH-DSA variant bb-6 evaluated here uses non-standard
parameters from [fd24] for a reduced signing budget, allowing significantly smaller
signatures. This could suit KES because each period key has a short lifetime and is expected to sign relatively few blocks.

Another option is slot-indexed XMSS, which offers the smallest signatures
among these candidates and could be particularly suitable for KES. The
following subsection examines this experimental construction in more detail.

##### 2.2.3 Slot-indexed XMSS and signer state

Ordinary XMSS is a stateful scheme, meaning the operator must track how many times the key has been used to avoid reusing a one-time key. Losing or restoring an old counter can cause key reuse and enable forgery. Chain history cannot
reconstruct that counter reliably because some signed blocks may never
appear on-chain.

We instead explore assigning a one-time key to each slot within a KES period, which could significantly simplify state tracking for the operator.
With 129,600 slots per KES period, a single height-17 XMSS tree provides enough
one-time keys, one at each leaf. Both the signer and verifier could then derive the one-time key’s index from the slot number:

```text
leaf_index = slot mod slotsPerKESPeriod
```

Signing in a later slot selects a fresh key, reducing the risks of key reuse.
Signing at most once per slot is already the expected behaviour of an
honest node. Corner cases, such as restarts or concurrent block producers, still need technical consideration. With slot-indexed XMSS, a pool must never sign two different headers for the same slot, and each KES key must be used by only one pool. We could also explore key evolution and erasure within XMSS itself to provide forward security.

Note that this is an experimental XMSS variant that needs further security analysis.
For any PQ signature used in KES, we also need to establish the security of
the full construction against quantum attacks, including its composition
and the proposed optimizations.

##### 2.2.4 Key rotation and crypto agility

An SPO can replace a KES key by generating a new key and obtaining an
OpCert signed by the pool's active cold key. The pool ID and delegations
remain unchanged. The same mechanism could be adapted to switch between KES schemes supported by the protocol.

We propose adding a KES scheme identifier to the OpCert to make future
scheme changes easier. This could also allow SPOs to choose among several
approved KES constructions and parameter sets.

For example, classical KES could remain available to save header space
until the quantum threat becomes more pressing and a coordinated decision is made to require PQ KES.
With PQ support deployed in advance, SPOs could
then switch quickly through the existing key rotation procedure.

Extending the OpCert structure introduced in Section 2.1 could give:

```cddl
operational_cert =
  [ kes_scheme      : uint
  , hot_vkey        : kes_vkey
  , sequence_number : sequence_number
  , kes_period      : kes_period
  , auth            : [ ? cold_auth ]
  ]
```

`kes_scheme` identifies an approved construction and parameter set.
Header validation can then use the corresponding KES verifier.
For example, [CIP-0213][kes-leaf] identifies the leaf within Sum6KES.
`kes_scheme` would identify the complete KES construction, including
the leaf signature scheme, tree structure and parameters.
This supports crypto agility while keeping accepted schemes subject to protocol rules.

##### 2.2.5 Transition

The proposed transition has two stages:

1. **Introducing PQ KES.** A hard fork would be needed to integrate `kes_scheme` in
   OpCerts and introduce approved PQ KES schemes and their validation
   rules. Classical KES remains permitted, while SPOs can adopt PQ KES by
   generating new keys and OpCerts.
2. **PQ KES becomes mandatory.** The initial hard fork could introduce a
   protocol parameter for the activation epoch and the logic to enforce
   it. Governance could then set the epoch later through the
   [existing protocol parameter update process][cip1694], without further
   code changes. From that epoch, new blocks
   require PQ KES signatures. 

Cold keys and KES can migrate together or separately. If cold keys remain classical, a quantum attacker could still authorize a replacement KES key. We therefore propose making PQ KES mandatory together with, or after, PQ cold-key migration.

#### 2.3 Slot leader election and randomness

##### 2.3.1 Current mechanism

Praos uses a verifiable random function (VRF) to determine slot leader
eligibility. Each pool evaluates it using its secret key, the slot number and the epoch nonce, which is a shared random value for that epoch. The result determines
whether the pool may produce a block according to its stake. A block's
header carries the VRF verification key and proof. VRF outputs also
contribute to future epoch randomness.

Cardano's current elliptic-curve VRF is vulnerable to Shor's algorithm.
A sufficiently capable quantum attacker could recover a pool's secret key
from its published verification key, exposing its leader schedule and
future randomness contributions. This enables targeted attacks on block
production and gives an attacker more information for manipulating epoch
randomness (see the [primitives assessment (Section 7)][primitives]).

Unlike signatures, there is no practical PQ replacement for Cardano’s VRF yet.
A suitable construction still needs to be developed and assessed for security and performance.
Its key and proof sizes must be practical for on-chain
storage and network propagation, while verification must remain affordable
for normal operation and chain synchronization.

##### 2.3.2 Research status

Recent research has made significant progress in designing PQ VRFs,
introducing a generic construction with a security proof against quantum
attacks under assumptions on its underlying primitives. It combines a
key-encapsulation mechanism and a pseudorandom function with a
non-interactive zero-knowledge proof of correct evaluation.

However, current experimental instantiations produce large proofs and
pose a risk to a deployment target in 2027. Concrete proof systems also
need their own quantum-security analysis. Further research will explore
more efficient instantiations of PQ VRFs as well as a potential redesign
of slot leader election and randomness generation, potentially leading
to separate proposals. 

In the following section, we outline a possible migration path in case a
suitable VRF is found, to give a better understanding of the engineering
and coordination effort involved.

##### 2.3.3 Key registration and crypto agility

The [pool registration certificate][pool-registration-cddl] records the
VRF key hash (`vrf_keyhash`) and is submitted in a regular transaction.
An SPO can replace its VRF key through pool re-registration while retaining
the pool's identity and delegations. Header validation checks that the VRF verification key in the header matches the registered key hash for that epoch.

The pool registration certificate could be extended with a VRF scheme identifier. The current `vrf_keyhash` field in `pool_params` can be replaced with:

```cddl
vrf_credential =
  [ vrf_scheme  : uint
  , vrf_keyhash : hash32
  ]
```

`vrf_scheme` identifies an approved construction and parameter set. The
header would carry the corresponding verification key and proof, and
validation would use the scheme registered for that pool. This supports
crypto agility without affecting pool identities. 

If a future scheme has a large verification key, the certificate could
instead register the full key, with headers carrying its hash and the
proof. Nodes would look up the registered key for that epoch, avoiding
repetition of the full key in every header.

##### 2.3.4 Transition

The transition could follow a similar approach to KES migration. An
initial hard fork could introduce a PQ VRF scheme and allow SPOs to choose
between the classical and PQ schemes. Governance decision could later set a cut-off
epoch after which classical VRF proofs would no longer be accepted.

Each pool would still use only one active VRF key and scheme at a time.
However, allowing both schemes to coexist across pools would require
additional consensus security analysis. 

In any case, the migration path
and eventual transition rules can only be worked out once the slot leader
election and randomness generation procedures are finalized and their
characteristics are well understood.

#### 2.4 Payment and stake credentials

Payment and stake credentials use similar authorization mechanisms but
control different actions. As described in [CIP-19][cip19], either role
can use a key hash (`KeyHash`), which requires a valid Ed25519 signature
from the corresponding key, or a script hash (`ScriptHash`), which
requires successful validation of the corresponding script.

Script credentials already provide a path to PQ payment and staking
authorization through PQ signatures verified in Plutus, without requiring protocol changes. [Section 2.6](#26-native-scripts-and-plutus) discusses
this approach in more detail. Here we focus on migrating native
`PaymentKeyHash` and `StakeKeyHash` credentials.

Payment credentials authorize spending transaction outputs. Stake
credentials authorize delegation and reward withdrawals. A base address
contains both credentials, which can use different keys or authorization
schemes.

Their migration involves different trade-offs. Payment signatures
accompany spending, so larger PQ witnesses can substantially affect
transaction capacity and fees. Stake credentials sign less frequently,
making recurring witness costs less restrictive. Their replacement
requires attention to delegation, reward balances and the association
between existing outputs and stake credentials.

We consider their migration together because they share similar
mechanisms and interfaces, though their requirements may favour different
timelines. PQ payment and
classical stake credentials could coexist in an address, or vice versa.
Wallets could combine both
migrations into one coordinated operation to reduce transaction costs
and simplify the user experience. Their security remains connected: a
compromised payment credential allows an attacker to move funds and
change their stake association, even if the stake credential is PQ.

##### 2.4.1 Credential formats

A key requirement for the future format is to support multiple signature
schemes and allow new ones to be added. This would help make the transition
from classical to PQ cryptography smoother and leave room to introduce new
PQ schemes later. The field is evolving quickly, so a scheme chosen for
the initial migration may not remain the best option in the long term.

We should also take into account, that migration affects a wide range of external infrastructure, including existing applications, wallets, key derivation schemes, hardware signers, and exchanges. Changing the address format would require substantial coordination across these systems, so the choice of approach should consider how to reduce migration effort. The following options illustrate some of the design choices and their trade-offs.

One option is to include an explicit scheme identifier alongside each
key hash in the address. This would identify the signature scheme and
parameter set behind `PaymentKeyHash` or `StakeKeyHash`, while retaining
the key/script combinations described in [CIP-19][cip19]. It would make
the scheme visible before authorization, but would require changes to
the address format and the systems that use it.

Another option is to keep the address encoding unchanged and reveal the
scheme only in the witness. Currently, a payment or stake key credential
contains a hash of the Ed25519 verification key:

```text
key_hash = Blake2b-224(verification_key_bytes)
```

`verification_key_bytes` is the raw 32-byte public key, which the
[ledger's `hashKey` function][ledger-key-hash] hashes with Blake2b-224.

A new key credential could contain a hash
committing to the scheme identifier and verification key:

```text
key_hash = Blake2b-224(
    canonical_encode(domain_tag, scheme_id, verification_key_bytes)
)
```

Here, `domain_tag` separates the new commitment construction from legacy
key hashing, and `verification_key_bytes` contains the public key encoded
for the selected scheme. Keeping 28-byte hashes
would leave the address format unchanged, which could simplify migration
of external infrastructure. Existing Ed25519 credentials would keep
their current hashing and verification rules. A new witness for a native PQ signature could take this form:

```cddl
scheme_witness = [
    scheme_id        : uint,   ; signature scheme and parameter set
    verification_key : bytes,
    signature        : bytes
]
```

Validation would check that the scheme is supported, its key commitment
matches the credential, and the signature authorizes the transaction.
Keeping the address format could preserve existing address handling, although
wallets and exchanges would still need PQ key management and signing,
and libraries would need new witness support. 

Note that in this case, addresses would not reveal their signature
scheme, making PQ adoption harder to track. Scheme restrictions could
apply when validating witnesses, but not to new outputs based on their
addresses alone.
Additional mechanisms would need to be considered if these capabilities
are required.

This decision affects many external systems, so choosing a final
approach requires further investigation, deeper engineering and security
analysis, and prototypes to assess compatibility and migration effort.

The [Credential migration CIP draft (PR #1346)][credential-migration]
develops scheme identifiers, credential hashing, address formats and
witness formats in more detail.

##### 2.4.2 Scheme choice and activation

With these agile credential formats, payment and stake credentials could
support multiple signature schemes with different security and
performance trade-offs, letting holders choose independently for each role.
Infrequently used stake keys and cold wallets could favour conservative
security assumptions, while active payment wallets could favour smaller
witnesses. The [primitives assessment (Section 3)][primitives] compares
these trade-offs: for example, Falcon offers smaller witnesses but needs careful
signing implementations, while ML-DSA and SLH-DSA offer standardized
alternatives with larger witnesses. The credential design should support
adding schemes as better options become available.

Our [performance assessment][benchmarks] identifies transaction witnesses
as the main performance bottleneck among all PQ replacements examined for Cardano.
With Falcon-512's roughly 1.6 kB key-and-signature payload, projected
transaction capacity falls by a factor of about three under the same block limits.
Given the uncertain quantum threat, deferring this cost could limit the
immediate performance impact while keeping a clear path to PQ protection
(these estimates use baseline Praos throughput and do not account for
the planned [Leios][leios] upgrade).
Alongside flexible scheme selection, we could consider hybrid EdDSA + PQ
credentials that commit to both keys but initially require only the
EdDSA signature. If activation is controlled by a configurable protocol
parameter, a later [governance decision][cip1694] could enable PQ witness
enforcement, so spending would require both signatures without moving the
funds again.

The transition could follow these steps:

| Step | Change |
| --- | --- |
| 1. Introduce support | Deploy the new credential and witness formats, PQ verifiers and rules for governance to activate PQ enforcement. Wallets support hybrid signing and backup of both keys. |
| 2. Migrate credentials | Holders adopt hybrid payment and stake credentials. Authorization requires an EdDSA signature. The PQ witness remains optional. |
| 3. Stop new classical credentials | New native key outputs and stake registrations must use PQ or hybrid credentials. Existing classical credentials remain usable for migration. Restricting new outputs requires identifying their credential types. |
| 4. Enforce PQ authorization | Governance sets an activation epoch. Hybrid spending and stake actions then require both signatures. Classical-only spending and stake actions are blocked. Any later recovery would depend on a special legacy mechanism (discussed in [Section 2.7](#27-recovery-mechanisms-for-unmigrated-credentials)). |

*Table 7. Transition steps for payment and stake credentials.*

Step 3 requires the ledger to identify each key's scheme when creating an
output or registering a stake credential. The
[Credential migration CIP (PR #1346)][credential-migration]
proposes tagged addresses for outputs and a status per algorithm and role.
Its hybrids require both signatures from the outset. If adopted, our
deferred-enforcement option should have a separate algorithm identifier,
with rules specifying when both signatures become required. Changing an
algorithm's status controls whether it is accepted, not which signatures
it requires.

The credential formats, scheme choices and deferred PQ enforcement
discussed above apply to both payment and stake credentials. The following
subsections describe the migration details specific to each component.

##### 2.4.3 Payment credentials

Holders migrate by spending existing outputs to addresses containing
their new payment credentials, using the old credentials to authorize
the move.

Rarely spent delegated funds could move to PQ protection earlier, since
their recurring PQ witness costs would be low. Measuring their
value and the traffic needed to move them would help assess the benefit.

##### 2.4.4 Stake credentials

Users migrate their staking credentials by moving funds to addresses
containing the new stake credential, then registering and delegating it
to their chosen pool and
[voting representative][cip1694] or voting option. Essentially it's a new registration that will record
the credential in the ledger and requires a deposit. These actions could
share one transaction with payment migration, and wallets could present
the combined migration as a single user action. 

Users still need their old stake credential to withdraw accumulated
rewards. They should wait for any pending rewards and withdraw them
before deregistering it and recovering the deposit.

Pool operators must also update the owner and reward credentials in
their pool registration, keeping pledge attributed to the correct owners.
[Section 2.7](#27-recovery-mechanisms-for-unmigrated-credentials) covers the
treatment of existing delegations, unclaimed rewards and deposits when
classical authorization ends.

#### 2.5 Governance credentials

Under [CIP-1694][cip1694], governance decisions depend on delegated
representatives (DReps), the Constitutional Committee and stake pool
operators (SPOs). Their credentials control different actions and have
different replacement procedures. Migration should preserve existing
delegations so ADA holders can continue to be represented by their chosen
DReps. PQ protection must cover governance votes and the certificates used to change governance credentials.

The following table outlines the roles involved in governance and their
migration dependencies.

| Role | Current authorization | Migration dependency |
| --- | --- | --- |
| ADA holder | A stake credential authorizes delegation to a DRep or a predefined voting option. | Stake-credential migration is covered in [Section 2.4](#24-payment-and-stake-credentials). |
| DRep | A registered key or script credential authorizes votes, registration updates and retirement. Delegations refer to this credential. | Replacing the credential needs a mechanism to preserve existing delegations. |
| Constitutional Committee member | A cold credential identifies the member and authorizes a hot credential, which casts votes. | Both cold and hot credentials need PQ protection. |
| SPO | The [pool cold key][governance-witnesses] authorizes governance votes. | The replacement authority in [Section 2.1](#21-pool-identities-cold-keys-and-operational-certificates) must also apply to governance voting. |

*Table 8. Governance roles and their migration dependencies.*

The credential formats and signature schemes discussed in Section 2.4
could also support native governance credentials. The following proposals
focus on DReps and committee members, whose migration procedures have not
been covered above. Governance credentials backed by scripts need their
own authorization rules reviewed, as discussed in
[Section 2.6](#26-native-scripts-and-plutus).

##### 2.5.1 DRep credentials

DReps use a dedicated governance credential for voting and registration
management. This can be a key hash or a script hash and is registered
through a DRep registration certificate with a deposit. The same
credential identifies the DRep in delegation records, similarly to how a cold-key
hash identifies a stake pool.

The current [DRep update certificate][governance-certificates] changes metadata
and renews activity status, but cannot replace that credential. A
straightforward way to migrate DRep credentials would be to register a new
PQ identity. But the problem is that this would not transfer existing
delegations automatically, so holders who miss the change could lose
representation when the old DRep retires. A migration requiring widespread redelegation is therefore both a practical and a security concern: it could reduce participation and concentrate voting power among the DReps whose delegators respond promptly.

We could follow the approach of extending the existing DRep update
certificate with a field for changing the DRep's authorization credential,
as proposed in the
[Credential migration CIP (PR #1346)][credential-migration]. This would
let DReps migrate and rotate their credentials without requiring
delegators to act. Rotation requires authorization from both the current
and replacement credentials.

As in the case for pools in [Section 2.1.3](#213-pool-cold-key-rotation),
there are different ways to preserve existing delegations. One option is
to preserve DRep IDs by decoupling them from the underlying authorization
credential, which would be recorded in the existing DRep state.
The DRep would keep its delegations, registration and deposit.
Keeping DRep IDs could also simplify upgrades to external infrastructure
that relies on them.

Another option, proposed in the
[Credential migration CIP (PR #1346)][credential-migration], is to derive
the DRep ID from the
replacement credential and remap existing delegations to the new ID,
carrying over the registration and deposit. As with pools, the choice between these approaches should be
assessed with ledger implementers, considering implementation complexity
and the impact on existing infrastructure.

It is worth noting that key rotation could make it easier to transfer
ownership between parties (e.g., through a sale). The impact of this
should be explored further.

DReps that use script-based credentials could use the extended update
certificate to move to a new credential, provided their current script
authorizes the change. Scripts designed with upgrade mechanisms may also
be able to adopt PQ authorization while keeping the same script hash,
if their existing logic supports the required verification. This would
allow the DRep to keep its credential without a ledger-level migration.

##### 2.5.2 Constitutional Committee credentials

Committee migration can build on the existing cold/hot arrangement of committee credentials.
The [committee hot-key authorization certificate][governance-certificates]
lets a cold credential change
hot credential. Once PQ credentials are
supported, this could be used to appoint a new PQ hot credential.

On the other hand, classical cold credentials could be replaced through the existing committee-update governance action, while keeping the same members, term expiries and committee threshold.

As of November 2026, 5 of the 7 [committee members][committee-state]
use script hashes for their cold credentials and 4 for
their hot credentials. These are custom Plutus V3 scripts, whose authorization currently relies on
classical Ed25519 signatures. They could migrate to PQ authorization
through their custom upgrade policies or by replacing the
committee credentials through the mechanisms outlined above.
As discussed below in [Section 2.6](#26-native-scripts-and-plutus), Plutus
can already verify some PQ signature schemes using existing builtins, so
migration of these script credentials may be possible today
without protocol changes.

##### 2.5.3 Transition and activation

Governance must remain able to approve the wider PQ migration. This gives
a reason to enforce PQ authorization for governance earlier than for
routine payments. Governance votes and credential updates are relatively
infrequent, so witness size is less restrictive than for routine payments.
This makes the most conservative variants, such as hash-based [SLH-DSA][fips205], suitable candidates, provided the selected parameters and
witness combinations fit transaction limits.

The transition could follow these steps:

| Step | Change |
| --- | --- |
| 1. Introduce support | Extend native PQ credentials and witnesses to governance votes and certificates, and add PQ signature support to native scripts. Extend DRep update certificates to support credential rotation and define governance activation rules. Update voting tools and hardware signers. |
| 2. Migrate authorities | DReps rotate credentials through update certificates or register new identities. Committee members migrate both cold and hot credentials. Classical and PQ credentials could coexist during this period. |
| 3. Check readiness | Check that DReps and committee members have migrated their credentials and can use them for PQ authorization. Resolve pending-vote handling and the treatment of unmigrated participants. |
| 4. Enforce PQ authorization | Retire classical-only native governance authorization once replacement credentials are active. |

*Table 9. Transition steps for governance credentials.*

Before enforcing PQ authorization, transition rules need to settle whether previously
recorded classical votes on pending actions remain effective or require
PQ confirmation. They must also define how unmigrated participants affect
voting thresholds. Simply rejecting new classical votes could leave
governance unable to act, while excluding their delegated stake could
concentrate authority among the remaining participants.

Protecting governance credentials also depends on the payment and stake
migration that are discussed in Section 2.4. Compromised stake credentials could redirect
voting delegation, while compromised payment credentials could move the
underlying stake and replace staking credential.

#### 2.6 Native scripts and Plutus

Cardano supports two types of scripts.
[Native scripts][native-script-rules] are simple scripts that only specify
required signatures and time restrictions, which the ledger checks
directly. They are useful for implementing simple authorization logic,
such as n-of-m multisignature wallets or time-locked wallets.
[Plutus scripts](https://docs.cardano.org/developer-resources/smart-contracts/plutus)
are programs that can express custom validation logic. Both can authorize
spending, minting and burning of native tokens, staking operations and
governance actions, so their migration affects several components
discussed above.

[Minting policies][native-minting-policy] need separate consideration
because a token's identity includes the hash of its policy script.
Replacing the policy with a PQ version would therefore create different tokens.

##### 2.6.1 Native scripts

Native scripts currently rely on Ed25519 signatures to satisfy their
signing requirements, including thresholds such as two of three signers.
PQ migration would require native scripts to support PQ signatures.

This extension could follow the agile credential design discussed in
[Section 2.4](#24-payment-and-stake-credentials), allowing signers to use
different supported PQ or hybrid schemes. Signer key hashes could commit to the scheme identifier and
public key.

The performance constraints discussed for payment credentials also
apply to native scripts used in transactions. Smaller witnesses help
limit transaction size and preserve throughput. This is particularly
relevant for multisignature scripts, where several signature witnesses
may be needed in one transaction.

###### Transition

Once PQ signatures are supported, users can create new PQ multisignature wallets and move their funds to them.
For the script to provide PQ protection, every authorization path must require PQ signatures.

Migrating native minting policies requires separate consideration.
Moving tokens to a PQ address protects their spending, but does not
change the policy that controls minting and burning. If that policy
requires Ed25519 witnesses, retiring them would prevent further minting
and burning. Existing tokens could still circulate, provided holders
can spend the UTXOs containing them. To migrate the minting policies themselves, two options could be considered:

- Create a new PQ policy and issue replacement tokens to existing
  holders. These would be different assets, so holders and applications
  would need to agree on the replacement and the treatment of old tokens.
  Any required burning of old tokens would need to happen while the old
  policy still permits it.
- Introduce a ledger mechanism that associates the original policy ID
  with a replacement PQ script. This would preserve asset identities,
  but requires a protocol change and further analysis of who could
  authorize replacement and how to respect the original policy's
  restrictions. Such a mechanism is not supported today and requires
  further feasibility and security studies.

Individual applications may also consider other migration options, depending on their needs and existing policies.

##### 2.6.2 Plutus scripts

Plutus provides [signature verification builtins](https://plutus.cardano.intersectmbo.org/haddock/latest/plutus-tx/PlutusTx-Builtins-Internal.html#v:verifyEd25519Signature)
for Ed25519, ECDSA and Schnorr signatures, with the latter two using
the secp256k1 curve. It also provides [BLS12-381 operations](https://cips.cardano.org/cip/CIP-0381)
that enable BLS signature verification. All of these signature schemes
rely on classical cryptography.
Applications that rely on them for authorization will need to migrate
to PQ verification to protect against quantum forgery.

The migration path depends on each application's existing scripts and
upgrade policies. Maintainers will need to assess how to update their
authorization rules or move funds to new scripts. Adding PQ support to
Plutus would not automatically protect existing contracts.

Cardano can support this process by making PQ signature verification
practical in Plutus. Some hash-based schemes can already be verified
using existing operations, while new builtins could support additional
schemes and reduce verification costs.

###### Verifying PQ signatures in Plutus

Plutus scripts can verify hash-based signatures using
the existing hash functions and byte operations supported in Plutus V3.
This enables applications to use PQ authorization today, including
PQ Plutus vaults: script-based wallets that require PQ signatures to
spend funds. Users can move their funds into such a vault under today's
ledger rules, without waiting for native payment credentials to migrate.
Our [verifier benchmarks (Section 4)][primitives] show that verifying a hash-based signature fits within the execution limits for a single
transaction (a maximum of 10 billion CPU steps and 17.5 million memory units).

| Scheme | Signing state | Signing budget per key | Signature bytes | Memory (% of transaction limit) | CPU (% of transaction limit) |
| --- | --- | ---: | ---: | ---: | ---: |
| SLH-DSA-SHA2-128s | Stateless | 2⁶⁴ | 7,856 | 47% | 36% |
| SLH-DSA B-10 | Stateless | 2²⁰ | 4,368 | 25% | 19% |
| SLH-DSA E-2 | Stateless | 2³⁰ | 4,960 | 40% | 32% |
| XMSS-SHA2_10_256 | Stateful | 2¹⁰ | 2,496 | 28% | 31% |

*Table 10. Hash-based signature verification in Plutus.*

B-10 and E-2 use nonstandard parameters with reduced signing budgets.

The [primitives report (Section 4)][primitives] provides a detailed analysis
of these schemes and recommendations for their practical use in Plutus. Stateless schemes are generally preferable for users because they do not require tracking which one-time signing keys have already been used.

Verification costs and signature sizes limit transaction throughput, making these schemes better suited to applications that require infrequent authorization, such as long-term storage of funds. PQ scripts can also protect delegation and reward withdrawals, allowing users and stake pool operators to secure their funds and stake before native credentials migrate.

###### Plutus verification builtins

Hash-based signature verification already fits within a single
transaction's execution limits, and new builtins could reduce its
execution cost. Signature size, however, would remain a fundamental
constraint that builtins cannot reduce. New builtins could also
make lattice-based signatures more practical to verify in scripts.

Falcon is a particularly interesting lattice-based scheme because of its
short signatures. Our [prototype Falcon-512 verifier in
Plutus (Section 4.1.2)][primitives] used 94% of the transaction memory
limit and 88% of the CPU limit, leaving little room for other contract
logic. Our ML-DSA-44 prototype exceeded both limits.

| Scheme | Signing state | Public key (bytes) | Signature (bytes) | Key + signature (bytes) | Memory (% of tx limit) | CPU (% of tx limit) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Falcon-512 | Stateless | 897 | 666 | 1,563 | 94% | 88% |
| ML-DSA-44 | Stateless | 1,312 | 2,420 | 3,732 | 251% | 244% |

*Table 11. Lattice-based signature verification in Plutus.*

These prototypes also use modified hash functions. Plutus does not
support SHAKE, so we replaced it with Blake2b. A SHAKE builtin would
allow them to use the functions required by their specifications:
SHAKE256 for [Falcon][falcon-spec], and SHAKE128 and SHAKE256 for
[ML-DSA][fips204].

To reduce verification costs, one option is to add reusable builtins
for operations shared by lattice-based schemes. Much of the cost in our
prototypes comes from decoding and processing polynomial coefficients.
Builtins for these operations could significantly reduce verification
costs and support other lattice-based schemes, giving applications more
flexibility. Another option is to provide a complete verifier
for a specific scheme and parameter set, which could reduce execution
costs further.

The [ML-DSA and SLH-DSA Signature Verification Builtins proposal
(CIP-0206)][cip206] develops this approach, specifying verification
builtins for both schemes, with key and signature encodings and test
vectors.

#### 2.7 Recovery mechanisms for unmigrated credentials

Once PQ authorization is enforced as outlined in
[Section 2.4](#24-payment-and-stake-credentials), classical-only payment
and stake credentials can no longer authorize ledger actions. Users who
have not migrated through the standard path can no longer spend outputs
controlled by their classical payment credentials, or use their classical
stake credentials to change delegation, withdraw rewards or recover
registration deposits. Blocking these actions does not necessarily mean
that existing delegations should be removed. Their treatment would need to be defined as part
of the retirement policy.

The [Legacy Signature Retirement CIP draft (PR #1347)][legacy-retirement]
develops the rules for retiring classical signatures and recovering
access to unmigrated value.

The main research direction for recovering access is a zero-knowledge
proof of seed knowledge. A holder would prove that they know the wallet
seed from which the blocked credential was derived, without revealing
the seed. A quantum attacker who recovers an Ed25519 signing key from
its public key would not thereby be able to construct such a proof,
because recovering the signing key does not reveal the original seed
used in the hash-based derivation. This could allow the
ledger to distinguish a legitimate holder from an attacker able to forge
classical signatures. The proof would need to authorize a specific
recovery transaction and its PQ destination or replacement credential,
so that another party could not reuse it to redirect the funds or
authority.

The [ZKPoSP research][zkposp] and related
[CIP-0197 draft][cip197-draft] explore this approach for hierarchical
deterministic wallets. A recovery mechanism for Cardano would still need
a reviewed proof system secure against quantum attackers, practical
proof sizes and verification costs, and ledger rules for recovering
funds, rewards and deposits. Coverage of different wallet derivation methods
and legacy address formats also needs investigation. Holders who have
lost the required seed material could not use this recovery path.

Although the approach appears technically feasible and early
proofs of concept exist, the overall mechanism remains primarily a
research direction requiring further analysis. Performance constraints can be less strict for
an occasional recovery mechanism than for routine transactions, allowing
higher proving costs and larger proofs.

Recovery proofs could also satisfy legacy key requirements in native
scripts. They would not automatically provide recovery for Plutus
contracts, whose migration depends on their existing logic and upgrade
mechanisms.

The [Unclaimed Property CIP draft (PR #1348)][unclaimed-property]
considers a policy for legacy value that remains unrecovered.

#### 2.8 Historical verification and checkpoints

Migrating consensus to PQ cryptography protects future block production,
but old blocks retain their classical signatures and proofs. A future
quantum attacker could forge these artifacts to construct a competing
history. New nodes, or nodes returning after a long absence, would then
need a reliable way to identify the authentic chain. This also affects
the migration records: the pool and DRep credential updates described
above initially rely on classical authorization, which could later be forged in an
alternative history.

Cardano already implements [lightweight checkpointing][lightweight-checkpointing].
The node configuration lists expected header hashes for specific block
numbers, and header validation rejects blocks that do not match.
The [mainnet configuration][mainnet-config] already includes a checkpoint
file with block-hash checkpoints covering an early part of the chain's
history. For PQ migration, new checkpoints would need to cover the potentially
vulnerable pre-migration history, including the blocks where PQ replacement
keys were registered.

The main design question is how a node obtains authentic checkpoint
configuration. Nodes need a trusted source for the checkpoint file.
PQ signatures alone,
even from DReps or the Constitutional Committee, do not resolve this if the
signing keys and their authority are established only by the same
potentially forged history.
Two candidate approaches are:

- **Distribute checkpoints with node configuration.** This builds on the
  existing mechanism. Trust relies on the authenticity of the software and
  configuration distribution process. It effectively becomes
  additional genesis information for synchronizing nodes.
- **Use an independently trusted authority.** A designated group could
  certify checkpoints with PQ signatures. This group would need broad
  trust across the community and could include community leaders and
  well-established, trusted organizations. Nodes would need a trusted way
  to obtain the group's verification keys, with rules for membership and
  key replacement.

[Mithril's certificate chain][mithril-certificates] is an example of how
initial trust can be established. Its genesis certificate was signed with
a [genesis signing key held by a trusted authority][mithril-genesis-key], with clients
trusting the corresponding verification key. A similar mechanism, using
PQ signatures, could establish a trusted checkpoint for the Cardano blockchain.

Checkpoint preparation should accompany the component migrations. The
authentic chain and its PQ replacement-key records need to be anchored while
classical authorization remains trustworthy. A concrete design must
define checkpoint selection and distribution, and the changes needed in synchronization and chain selection.
These mechanisms remain open work.

## Rationale: How does this CIP achieve its goals?

Quantum computing poses a credible threat to Cardano's public-key
cryptography, even though the timing remains uncertain. Preparing for it
requires changes across consensus, the ledger and governance, together
with wallets, custody services and applications. The scale of this work
and the time needed for migration make early preparation necessary.
Recent advances in AI-assisted cryptanalysis add urgency to this preparation.

This CIP brings the main components together to provide an initial
assessment of where Cardano stands and how migration could proceed. It
combines cryptographic assessments and performance measurements with
concrete migration directions, showing which approaches appear viable,
how they depend on each other and where further research is needed.
Considering these components together helps identify gaps that separate
proposals could otherwise overlook.

Changes of this scale are particularly difficult to coordinate in a
decentralized system. Researchers, node developers, operators and the wider
ecosystem need a common basis for discussing choices that affect one
another. This CIP provides a first step towards that agreement by making
the main technical directions and their assumptions explicit and open to
review.

The proposal therefore starts with a strategic baseline from which
focused component CIPs can develop detailed specifications. Producing a
complete implementation specification for the entire migration at once
would be extremely difficult given the scale of the changes and the
engineering and coordination effort involved.
The baseline allows that discussion and practical work to begin, while
further component CIPs define the precise rules and interfaces needed for
implementation. Findings from their development and review can refine
both the component designs and this overall migration strategy.

### Open questions and research priorities

Efficient PQ slot leader election and randomness generation remain an open
research problem for the Praos migration.
Other components have candidate migration designs, although primitive
selection, integration details and migration rules remain to be finalized.
The following list outlines the further technical research and decisions needed to turn this baseline into concrete specifications.

1. **Efficient PQ VRF.** A practical construction must
   satisfy Praos's security requirements with acceptable proof sizes and
   verification costs. If suitable VRFs remain unavailable, alternative
   leader-election and randomness mechanisms need investigation. Their
   security and integration consequences would determine whether the
   migration requires a broader consensus redesign.

2. **Protocol security against quantum adversaries.** Further analysis
   needs to specify the quantum adversary model and establish
   that the consensus and ledger security arguments hold in this setting,
   adapting existing proofs where needed.
   It must show that replacement constructions provide the properties
   those arguments require, and address changes introduced by migration
   rules.

3. **Primitive selection and migration design.** Schemes and parameters
   remain to be selected for each role, together with credential formats,
   hybrid policies and key-replacement mechanisms. Experimental KES
   constructions need further security analysis.

4. **Network capacity and operational costs.** The preliminary
   [benchmarks][benchmarks] are encouraging about accommodating larger
   consensus artifacts for the tested candidates. Transaction witnesses
   remain a greater capacity concern. Further tests should assess PQ
   components together under realistic workloads and network conditions.
   The results would help determine whether
   block limits or other protocol parameters need to change.

5. **Wallets and wider ecosystem coverage.** Key derivation, wallets,
   hardware signers and other external infrastructure need further
   assessment for PQ migration. Networking also needs a separate
   assessment. Related protocols, including [Leios][leios], [Peras][peras],
   [Hydra][hydra] and [Mithril][mithril], need their own migration designs
   coordinated with the base layer.

6. **Historical verification.** The checkpoint mechanism needs a concrete
   trust model and synchronization rules.

7. **Recovery and classical retirement.** A concrete recovery mechanism should be prototyped and evaluated for security and practical use. Treatment of unmigrated funds, rewards
   and deposits also requires policy decisions.

8. **Timelines and readiness conditions.** Component priorities and
   migration windows need to be agreed with implementation teams and
   affected participants. Enforcement timing should account for emerging
   threats as well as technical and participant
   readiness, with enough notice and without disrupting governance or block production.

## Path to Active

### Acceptance Criteria

For this strategic CIP, acceptance would mean agreement to use the
document as a shared baseline for component specifications and migration
planning. The proposed criteria are:

- [ ] The migration approaches and their assumptions have been reviewed by
  relevant cryptography, consensus and ledger researchers and engineers,
  with input from ecosystem participants.
- [x] Major concerns raised during initial CIP review have been addressed.
  Those that remain open are documented, with an explanation of how they
  affect the migration plan and what further work or decisions are needed
  to resolve them.
- [x] There is broad agreement among reviewers that the CIP provides a sound
  technical basis for further research, component specifications and
  migration planning.

Acceptance leaves final primitive selection, deployment dates and protocol
changes to subsequent proposals. Open research questions can remain,
provided their implications are explicit. 

### Implementation Plan

Implementing the PQ migration is a major undertaking spanning protocol
changes, external infrastructure and adoption across the Cardano ecosystem.
It requires sustained research and engineering, together with coordination
among independent teams and participants over several years, while initial
protections may be needed much sooner. The
[strategic roadmap][roadmap-paper] provides a framework for planning this
broader effort, organizing work into phases and work packages with
indicative timelines and readiness reviews. Here we outline the main steps
at a high level:

- [ ] 1. Gather technical and community feedback and refine this baseline.
- [ ] 2. Resolve the open research questions needed for each component's
  migration.
- [ ] 3. Develop focused component CIPs with detailed specifications and security
  arguments against quantum adversaries for the proposed changes.
- [ ] 4. Implement, integrate and test the specified solutions, including security
  and readiness reviews.
- [ ] 5. Agree transition timelines based on emerging threats, technical readiness and migration needs, with activation and retirement approved through governance.
- [ ] 6. Deploy approved changes in mainnet software and coordinate adoption across the ecosystem.
- [ ] 7. Communicate and support the PQ transition among affected participants,
  and monitor adoption to inform classical retirement.

These activities can overlap. Component specifications and prototypes can advance while research continues, with ecosystem participants involved from the start. Timelines can be refined as implementation and testing provide
better evidence. Each component CIP would define its own implementation
and activation criteria. Findings from this work should feed back into
the baseline and the strategic roadmap.

## References

- [Cardano post-quantum explorations](https://github.com/input-output-hk/cardano-pq-explorations):
  repository containing the research reports, experimental implementations,
  benchmark results and tools underlying this proposal.
- [PQ chain growth calculator][growth-calculator]: interactive tool for
  exploring how different PQ signature sizes, transaction patterns and block
  limits affect transaction capacity and blockchain storage growth.

**Technical reports**

- [Post-quantum primitives for Cardano][primitives]: signature candidates and
  cryptographic trade-offs.
- [Assessing the performance impact of post-quantum cryptography on Cardano][benchmarks]:
  benchmarks, capacity estimates and diffusion measurements.
- [A Post-Quantum Migration Roadmap for Cardano][roadmap-paper]: broader
  migration planning and dependencies.

## Copyright

This CIP is licensed under [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/legalcode).

[nist-transition]: https://csrc.nist.gov/pubs/ir/8547/final
[cryptanalysis-announcement]: https://openai.com/index/joint-statement-recent-advances-cryptography/
[nist-acceleration]: https://www.nist.gov/pqc/nist-statement-implications-recent-research-cryptographic-security
[nsa-acceleration]: https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/
[nist-security-categories]: https://csrc.nist.gov/projects/post-quantum-cryptography/post-quantum-cryptography-standardization/evaluation-criteria/security-%28evaluation-criteria%29
[quantum-outlook]: https://www.nist.gov/cybersecurity-and-privacy/what-post-quantum-cryptography
[roadmap-paper]: https://github.com/input-output-hk/cardano-pq-explorations/blob/main/reports/pdf/D3.1-cardano-pq-roadmap.pdf
[cps30]: https://github.com/cardano-foundation/CIPs/tree/master/CPS-0030
[zkposp]: https://eprint.iacr.org/2026/1508
[cip197-draft]: https://github.com/cardano-foundation/CIPs/pull/1242
[kes-leaf]: https://github.com/cardano-foundation/CIPs/pull/1341
[credential-migration]: https://github.com/cardano-foundation/CIPs/pull/1346
[pool-pq-readiness]: https://github.com/cardano-foundation/CIPs/pull/1373
[cip206]: https://github.com/cardano-foundation/CIPs/tree/master/CIP-0206
[cip206-pr]: https://github.com/cardano-foundation/CIPs/pull/1300
[legacy-retirement]: https://github.com/cardano-foundation/CIPs/pull/1347
[unclaimed-property]: https://github.com/cardano-foundation/CIPs/pull/1348
[primitives]: https://github.com/input-output-hk/cardano-pq-explorations/blob/main/reports/pdf/D1.1-cardano-pq-primitives.pdf
[sum6kes]: https://github.com/IntersectMBO/cardano-base/blob/master/cardano-crypto-class/src/Cardano/Crypto/KES/Sum.hs
[mainnet-kes-parameters]: https://github.com/IntersectMBO/cardano-node/blob/master/configuration/cardano/mainnet-shelley-genesis.json
[compactsum6kes]: https://github.com/IntersectMBO/cardano-base/blob/master/cardano-crypto-class/src/Cardano/Crypto/KES/CompactSum.hs
[standard-crypto]: https://github.com/IntersectMBO/cardano-ledger/blob/master/libs/cardano-protocol/src/Cardano/Protocol/Crypto.hs
[conway-header-cddl]: https://github.com/IntersectMBO/cardano-ledger/blob/master/eras/conway/impl/cddl/data/conway.cddl#L56-L94
[pool-registration-cddl]: https://github.com/IntersectMBO/cardano-ledger/blob/bb125d517ea41fe54232db93891622b4ac842e00/eras/conway/impl/cddl/data/conway.cddl#L447-L460
[fips204]: https://csrc.nist.gov/pubs/fips/204/final
[falcon-spec]: https://falcon-sign.info/falcon.pdf#page=31
[fips205]: https://csrc.nist.gov/pubs/fips/205/final
[fd24]: https://eprint.iacr.org/2024/018
[rfc8032]: https://www.rfc-editor.org/rfc/rfc8032
[rfc8391]: https://www.rfc-editor.org/rfc/rfc8391
[sp800208]: https://csrc.nist.gov/pubs/sp/800/208/final
[benchmarks]: https://github.com/input-output-hk/cardano-pq-explorations/blob/main/reports/pdf/D2.2-cardano-pq-performance-assessment.pdf
[growth-calculator]: https://input-output-hk.github.io/cardano-pq-explorations/
[block-relaying]: https://github.com/IntersectMBO/ouroboros-consensus/blob/main/docs/website/contents/explanations/node_tasks.md#relaying-a-new-block
[cip19]: https://cips.cardano.org/cip/CIP-0019
[ledger-key-hash]: https://github.com/IntersectMBO/cardano-ledger/blob/master/libs/cardano-ledger-core/src/Cardano/Ledger/Keys/Internal.hs
[native-script-rules]: https://developers.cardano.org/docs/developers/curriculum/smart-contracts/write-a-validator/#native-scripts-multisig-and-time-locks-without-plutus
[native-minting-policy]: https://developers.cardano.org/docs/learn/core-concepts/assets/#how-tokens-are-identified
[cip1694]: https://cips.cardano.org/cip/CIP-1694
[governance-witnesses]: https://github.com/IntersectMBO/cardano-ledger/blob/1210d37fe6bdef32e85179ae08b7e1e8cfd75273/eras/conway/impl/src/Cardano/Ledger/Conway/UTxO.hs#L209-L221
[governance-certificates]: https://github.com/IntersectMBO/cardano-ledger/blob/1210d37fe6bdef32e85179ae08b7e1e8cfd75273/eras/conway/impl/src/Cardano/Ledger/Conway/Rules/GovCert.hs#L255-L274
[committee-state]: https://cardanoscan.io/gov/committee
[cip49]: https://cips.cardano.org/cip/CIP-0049
[leios]: https://cips.cardano.org/cip/CIP-0164
[peras]: https://cips.cardano.org/cip/CIP-0140
[hydra]: https://hydra.family/head-protocol/docs/protocol-overview
[lightweight-checkpointing]: https://github.com/IntersectMBO/ouroboros-consensus/blob/main/docs/website/contents/references/miscellaneous/genesis_design.md#the-lightweight-checkpointing-component
[mainnet-config]: https://book.world.dev.cardano.org/environments/mainnet/config.json
[mithril]: https://mithril.network/doc/mithril/advanced/mithril-protocol/security/
[mithril-certificates]: https://mithril.network/doc/mithril/advanced/mithril-protocol/certificates/
[mithril-genesis-key]: https://mithril.network/doc/mithril/advanced/threat-model/#mithril-genesis-signing-key
