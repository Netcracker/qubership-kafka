# Proposal

## Why

`kafka-partitions.sh` is the documented way to repair replication factors and spread partition leaders
(`docs/public/troubleshooting.md`, `docs/public/scaling.md`), and `rebalance_topic.robot` tests it, but no spec
describes it. This change records the existing behaviour; it changes no code, CRD or chart parameter.

## What Changes

- Add the spec `topic-management/partition-reassignment`, back-filled from:
  - tests: `integration-tests/robot/tests/topic-management/rebalance_topic/rebalance_topic.robot`
  - docs: `docs/public/troubleshooting.md` (replication factor and leader distribution sections),
    `docs/public/scaling.md`
  - code: `docker-kafka/docker/kafka-partitions.sh`
- Link the existing test to its scenario with a `spec:` tag.

## Capabilities

### New Capabilities

- `topic-management/partition-reassignment`: Replication factor repair, leader rebalancing and broker release
  with `kafka-partitions.sh`.

### Modified Capabilities

## Impact

- Components: Kafka image (`docker-kafka`). Behaviour only described.
- Integration tests: `topic-management/rebalance_topic/rebalance_topic.robot` gets a `spec:` tag and its
  `Metadata Capability` becomes `topic-management/partition-reassignment`.
- Out of scope: automatic reassignment by the operator after scale-out (`availability/broker-scaling`) and
  Cruise Control rebalancing (`availability/cluster-rebalancing`).
