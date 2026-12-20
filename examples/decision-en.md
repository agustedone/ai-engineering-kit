# ADR 001 — Keep the last complete inventory when imports are incomplete

**Status** Proposed for a synthetic pilot · **Owner** Inventory maintainer · **Review trigger** More than one writer or a five-minute freshness requirement

## Decision required

Can the team trust a daily change report when one source is late? The consumer needs accurate additions and removals. A missing input must never turn into evidence of removal. This example uses invented records only.

## Evidence and assumptions

Given a complete snapshot containing records A and B, the next batch contains only A and reports a missing source. A direct set difference would remove B. The following complete replay would incorrectly mark B as new. This is a constructed counterexample. No production rate is known.

## Options

| Option | Incomplete batch | Operating cost | Recovery |
|---|---|---|---|
| Replace on every import | Deletes valid state | One snapshot | Restore from backup |
| Versioned complete snapshots | Last valid state with explicit age | Two snapshots plus metadata at minimum | Repoint to prior version |
| Event stream and projections | Requires a completeness watermark | Durable log, replay and projection ownership | Replay from checkpoint |

Choose versioned complete snapshots for a single writer. At an illustrative 100,000 records × 300 bytes, two uncompressed snapshots need about 60 MB excluding indexes, replicas and scratch space. One daily batch gives no justification for an always-on stream. Revisit if source volume, concurrent writers or freshness targets change.

## Contract

Use a stable source identifier and a source-local key. Persist the source revision, observation time and content digest separately. Require an explicit completeness signal per expected source and reject duplicate identities with conflicting values. Atomically move a pointer from the expected previous revision only after validation. Treat an outdated writer as a conflict. Record an outbox entry identified by previous and next revisions in the same transaction. A consumer deduplicates retries by that pair. Suppress new change reports while incomplete and expose snapshot age.

## Pilot and reversal

| Requirement | Fixture | Expected result |
|---|---|---|
| Idempotence | Replay the same complete snapshot in reverse order | No change event |
| Completeness | Omit source B, then restore | No deletion or false addition |
| Correctness | Replace B with C in a complete snapshot | Exactly one removal and one addition |
| Consistency | Two writers use the same previous revision | At most one pointer update |
| Recovery | Acknowledgement lost after publish | One logical delivery at the consumer |

Run in shadow mode with a synthetic sink. Stop on any false removal. The maintainer restores the previous pointer and reconciles deliveries before resuming. Open questions include source identity across renames and how an operator distinguishes intentionally empty data from partial ingestion. All tests above are planned.
