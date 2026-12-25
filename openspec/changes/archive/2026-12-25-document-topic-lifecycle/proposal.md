# Proposal

## Why

Topic creation, change and deletion already work and are covered by the `kafka_crud` suite, but no spec
describes them, so the tests cannot link to requirements. The broker defaults that decide what a topic
gets when a client does not set them (automatic creation, replication factor, `min.insync.replicas`) are
spread over the Kafka image entrypoint, the operator and the `kafka` chart values, and are documented only
in parts of `docs/public/installation.md` and `docs/public/performance.md`.

This change records the existing behaviour. It changes no code, CRD or chart parameter.

## What Changes

- Add the spec `topic-management/topic-lifecycle`, back-filled from:
  - tests: `integration-tests/robot/tests/topic-management/crud/topic_tests.robot`
  - docs: `docs/public/installation.md` (Automatic Topic Creation, Configure Kafka and Mirror Maker),
    `docs/public/performance.md`
  - code: `docker-kafka/{3,4}/docker-entrypoint.sh` (delete, replication factor and min ISR defaults),
    `operator/controllers/provider/kafka_provider.go` (`REPLICATION_FACTOR` env),
    `operator/charts/helm/kafka/values.yaml` (`kafka.environmentVariables` default)
- Link the existing topic CRUD tests to the new scenarios with `spec:` tags.
- List the scenarios that have no test yet as tasks.

## Capabilities

### New Capabilities

- `topic-management/topic-lifecycle`: Clients create topics, add partitions and delete topics through the
  Kafka Admin API; the cluster applies replication-factor, `min.insync.replicas` and auto-creation defaults
  to topics that do not set them.

### Modified Capabilities

## Impact

- Components: Kafka image (`docker-kafka`), operator in `kafka` mode, `kafka` Helm chart. Behaviour only
  described, not changed.
- Integration tests: `topic-management/crud/topic_tests.robot` gets `spec:` tags and its
  `Metadata Capability` becomes `topic-management/topic-lifecycle`.
- Out of scope: partition reassignment (`kafka-partitions.sh`), which gets its own capability
  `topic-management/partition-reassignment`; topic ACLs (`security`); topic backup (`backup`).
