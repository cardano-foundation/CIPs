# CIP-0212 node overhead over ten years

At Cardano’s observed full-governance rate, a full node would retain **about 666 outcomes
ten years after activation**. That adds **24.1 KiB to one uncompressed ledger snapshot**
using the reference ledger’s map encoding. A Haskell map built with the ledger’s actual key
type used **72.8 KiB of live heap** at that size. Every validating node pays the state cost
even if nobody uses the transaction field. Applications determine a second cost by choosing
how many times to reference those outcomes. [CIP-0212 baseline](./README.md#specification)

## What mainnet governance history shows

The observation ends at the start of epoch 672, **5 December 2026 at 21:44:51 UTC**. A Koios
mainnet query retrieved on 8 December returned 166 distinct
`(transaction hash, action index)` pairs submitted before the cutoff. Of these, 36 were
information actions, four were still live, and 126 had a covered outcome. Of the 126, 81
enacted and 45 concluded without enactment. CIP-0212 initializes the map empty, so these
historical outcomes supply the rate estimate. The alternatives of seeding existing roots or
supplying original proposal contents would require separate estimates. A covered action
submitted before activation still enters the map if the new rules process its removal.
[Mainnet proposal rows][proposals] · [Epoch 672][cutoff] ·
[Initialization](./README.md#initialization)

The central estimate uses **135 five-day epochs**, from the start of epoch 537 on 29 January
2025, when Plomin enabled full governance, to the start of epoch 672. Counting removal
boundaries 538 through 672 gives **123 entries in 675 days**. This excludes the fork action
that enacted at the opening boundary. [Plomin activation][plomin] ·
[Mainnet proposal rows][proposals]

| Action type | Enacted (`true`) | Concluded without enactment (`false`) | Total |
| --- | ---: | ---: | ---: |
| Treasury withdrawal | 70 | 37 | 107 |
| Protocol parameter change | 3 | 4 | 7 |
| Committee update | 3 | 1 | 4 |
| New constitution | 2 | 2 | 4 |
| Hard fork initiation | 1 | 0 | 1 |
| Motion of no confidence | 0 | 0 | 0 |
| **Total** | **79** | **44** | **123** |

Conclusions clustered at epoch boundaries. **91 of 135** boundaries added zero entries. The
busiest boundary, epoch 576, added 27 enacted treasury withdrawals, including 25 from one
transaction. Counting the distinct action indices matters both for the growth rate and for
estimating the largest burst of insertions. [Mainnet proposal rows][proposals]

## Ten-year projection per node

The central rate is `123 / 675 × 365.25 = 66.56` outcomes per year. At a constant rate the
map grows to approximately 67 entries after one year, 333 after five years and 666 after
ten. The table uses rounded entry counts, the observed index-size mix, and the single-map
heap measurement described below. One KiB is 1,024 bytes.

| Rate assumed after activation | Ten-year entries | One snapshot, KiB | One live map, KiB |
| --- | ---: | ---: | ---: |
| Whole Conway period, including bootstrap (126 in 825 days) | 558 | 20.2 | 61.0 |
| **Full governance since Plomin (123 in 675 days)** | **666** | **24.1** | **72.8** |
| Most recent 73 epochs (74 in 365 days) | 741 | 26.9 | 81.0 |
| Ten times the full-governance rate | 6,656 | 241.2 | 728.0 |

Across all 63 overlapping 365-day windows in the full-governance sample, the minimum, median
and maximum counts were **53, 72 and 106**. Repeating the slowest or busiest observed annual
pace for a decade gives roughly **530–1,061 entries**, or **19.2–38.4 KiB per snapshot**.
The range describes the variation within 675 days of governance history. The overlapping
windows do not support a ten-year confidence interval. Future governance policy, treasury
cycles and use of proposals by applications could move activity outside it. A covered
proposal that collects zero votes and expires still adds one permanent entry.
[Mainnet proposal rows][proposals] ·
[CIP-0212 storage rationale](./README.md#lookup-and-storage-costs)

## Where the state cost falls

**Snapshot and recovery.** The baseline stores just the action ID and Boolean. With the
existing ledger codecs a pair uses one byte for the two-element ID array, two bytes for the
byte-string header, 32 hash bytes, one to three bytes for the unsigned index, and one byte
for either Boolean. This gives **37 bytes** for indices 0–23, **38** for 24–255 and **39**
for 256–65,535. Of the 123 observed entries, 110 fell in the first band and 13 in the
second, for a mean of **37.106 bytes per entry**. The empty map occupies one byte at
activation. Map framing costs one byte through 23 entries and two bytes for larger maps. At
year ten the calculation is `666 × (37 + 13/123) + 2 ≈ 24,714 bytes`. The CIP leaves room
for a different state codec. [CIP field definition](./governance-outcomes.cddl) ·
[Ledger action-ID encoder][id-codec] · [Ledger map encoder][map-codec] ·
[CBOR encoding][cbor]

The published mainnet configuration keeps two snapshots and schedules one per day. With two
recent full snapshots at year ten, the map contributes about **48.3 KiB of retained disk
space**. If every daily snapshot rewrites the full map and growth is linear, the total extra
payload written over the decade is about **43 MiB** (`24,714 × 3,652.5 / 2` bytes).
Restoring one year-ten snapshot reads and decodes about 24.1 KiB of outcome data. A local
codec probe at that size used **67 µs to encode and 105 µs to decode** the map in memory.
Snapshot wall time also depends on storage and the rest of the ledger state. Compression,
filesystem allocation and operator policy affect disk use.
[Mainnet node configuration][node-config] · [Consensus snapshot policy][snapshot-policy]

**RAM and epoch processing.** A local experiment with a fully evaluated
`Data.Map.Strict.Map GovActionId Bool` measured **112 live bytes per entry**. At 666 entries
the heap difference from the empty run was 74,592 bytes. This measures one live map with
independently allocated transaction hashes. Hash sharing, other ledger states held for
rollback, allocations during insertion or decoding, and garbage collection affect peak
process memory (RSS). Persistent maps can share unchanged branches across ledger states.

At an epoch boundary the reference ledger already identifies enacted, expired and
competitively pruned actions, including descendants. Recording `m` covered removals takes
`m` insertions, or `O(m log(N+m+1))` for a balanced map with `N` prior entries. Rollback
restores the map at the selected chain point. Replay from activation rebuilds the same
entries from epoch transitions. [Ledger removal sets][removals] · [Epoch transition][epoch]
· [CIP state rules](./README.md#ledger-state)

## Transaction validation and block space

A body omitting the field consumes zero extra transaction bytes and requires zero outcome
lookups. A body declaring one small-index ID adds **40 bytes** using the proposed two-byte
field key, a one-byte map header and a 37-byte pair, assuming the enclosing body-map header
stays the same size. Each subsequent small-index entry adds about 37 bytes. Nodes derive
governance outcomes from existing chain data. The declaration bytes occupy space in each
block that carries them. [Body encoding](./README.md#transaction-body-field) ·
[Ledger map encoder][map-codec]

The same 675 days contained **22,497,612 transactions**. No historical usage rate exists for
the proposed field. Holding transaction volume constant and giving each adopting transaction
one matching ID yields the following ten-year scenarios. Each included declaration is
counted once for validation and once in the block payload.
[Mainnet transaction counts][transactions]

| Share of transactions declaring one outcome | Lookups per day | Lookups over ten years | Extra block payload over ten years |
| --- | ---: | ---: | ---: |
| 0% | 0 | 0 | 0 |
| 0.1% (one in 1,000) | 33 | 121,737 | 4.64 MiB |
| 1% (one in 100) | 333 | 1,217,371 | 46.44 MiB |

A batch declaring `k` entries across its top-level and child bodies requires up to `k`
balanced-map lookups, `O(k log(N+1))`. At `N = 666`, an isolated warm-map probe took a
median **40 ns per matching lookup, 40 ns per mismatch and 44 ns per absent ID** on one
machine. These times cover map traversal and comparison. Actual validation also decodes
declarations, detects duplicates, reports missing or mismatched outcomes, and may translate
declared entries into Plutus Data for the new language. Its context carries an empty map for
an omitted field. Rechecking mempool transactions, replaying blocks, and forwarding bytes to
multiple peers add work beyond the one-pass figures in the table.
[Phase-1 rules](./README.md#phase-1-validation) ·
[Plutus context](./README.md#plutus-script-context)

At epoch 672 the 90,112-byte block-body limit gives a loose ceiling of 2,435 declarations
per block before accounting for other transaction data and block framing. Submitters can
recover a proposal deposit after conclusion. The map continues to grow for as long as
covered governance actions conclude. End-to-end validation latency, peak RSS and snapshot
read/write times still require a node implementation benchmark. [Epoch 672 parameters][params] ·
[CIP acceptance criteria](./README.md#acceptance-criteria)

### One full 16 KiB transaction at year ten

**441 distinct requirements fit in a compact transaction and take about 17 µs of lookup
CPU per validating node.** This assumes a 16,384-byte limit, the proposed field key 30,
the reference ledger’s encoding, and at least 441 recorded IDs with action indices below
24. The observed index mix projects about 596 such IDs among the 666 outcomes. At 37 bytes
each, 442 pairs alone would leave only 30 bytes. The mandatory spending input needs at
least 36 bytes even before its enclosing set, so 442 cannot fit. [CIP field definition](./governance-outcomes.cddl) ·
[Spending-input rule][spend-input] · [Transaction size calculation][tx-size]

| Transaction shape | Bytes outside the 37-byte pairs | Distinct outcomes | Total bytes |
| --- | ---: | ---: | ---: |
| One native-script input paying its full value as the fee, empty output list | 65 | 441 | 16,382 |
| One key input, one ADA-only enterprise-address output, one key witness | 200 | 437 | 16,369 |

The 65-byte example uses 41 bytes for the tagged input field, two for the empty output
field, six for the fee field, four for the outcome key and map framing, nine for a witness
set containing a three-byte native script, and three for the outer array, body-map header
and null auxiliary data. The payment example uses 39 bytes for its output field and 107
for its witness set. Both assume a small input index and a fee encoded in five bytes.
[Dijkstra transaction format][tx-format] · [Witness format][witness-format] · [Native-script evaluation][native-eval]

On AArch64 Linux, nine trials each checked 256 prebuilt requirement maps. Each
held a different selection of 441 distinct, matching IDs drawn from the same 666-entry
history. Traversing each requirement map in key order and checking every ID took a median
**16.5 µs per transaction** across the nine trial means (16.2–18.6 µs). Counting the tree
comparisons separately gave about **3,900 key comparisons per transaction**. The timing
covers one pass over in-memory maps. Decoding, duplicate detection, witness validation,
error reporting and Plutus context construction fall outside it. Checking the transaction
again during block validation or replay incurs another pass. [Phase-1 rules](./README.md#phase-1-validation)

[proposals]: https://api.koios.rest/api/v1/proposal_list?select=proposal_tx_hash,proposal_index,proposed_epoch,proposal_type,ratified_epoch,enacted_epoch,expired_epoch,dropped_epoch&proposed_epoch=lt.672&order=proposal_tx_hash.asc,proposal_index.asc&limit=1000
[transactions]: https://api.koios.rest/api/v1/epoch_info?select=epoch_no,tx_count,blk_count&epoch_no=gte.537&epoch_no=lt.672&order=epoch_no.asc&limit=1000
[cutoff]: https://api.koios.rest/api/v1/epoch_info?_epoch_no=672&select=epoch_no,start_time,end_time
[plomin]: https://docs.cardano.org/about-cardano/evolution/upgrades/plomin
[params]: https://api.koios.rest/api/v1/epoch_params?_epoch_no=672&select=epoch_no,max_tx_size,max_block_size,gov_action_deposit,gov_action_lifetime
[spend-input]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Utxo.hs#L342-L370
[tx-size]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Tx.hs#L293-L310
[tx-format]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/cddl/data/dijkstra.cddl#L115-L189
[witness-format]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/cddl/data/dijkstra.cddl#L847-L858
[native-eval]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Scripts.hs#L578-L600
[id-codec]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Governance/Procedures.hs#L160-L196
[map-codec]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/libs/cardano-ledger-binary/src/Cardano/Ledger/Binary/Encoding/Encoder.hs#L391-L443
[removals]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/conway/impl/src/Cardano/Ledger/Conway/Governance/Proposals.hs#L485-L556
[epoch]: https://github.com/IntersectMBO/cardano-ledger/blob/d2e02427567ae650677ebf2e9c17f2a5e69c0dd4/eras/dijkstra/impl/src/Cardano/Ledger/Dijkstra/Rules/Epoch.hs#L179-L199
[cbor]: https://www.rfc-editor.org/rfc/rfc8949.html#section-3
[node-config]: https://github.com/IntersectMBO/cardano-node/blob/628ed6af5c67805bc6ec992aad8d894a15940285/configuration/cardano/mainnet-config.yaml#L137-L156
[snapshot-policy]: https://updates.cardano.intersectmbo.org/2026-10-06-consensus/
