# Proposal

## Why

`configuration/native-config` covers native property names, but the other ways of configuring brokers (environment
variables, built-in defaults, heap, racks) and how changes are rolled out have no spec. TC-0027, which checks that
CR properties reach the brokers, is not linked to any scenario. This change records the existing behaviour; it
changes no code, CRD or chart parameter.

## What Changes

- Add `configuration/broker-settings`, back-filled from:
  - tests: `configuration/native_config/native_config_tests.robot`
  - docs: `docs/public/installation.md` (`kafka` parameters)
  - code: `docker-kafka/4/docker-entrypoint.sh` (`CONF_KAFKA_*` handling, defaults),
    `operator/controllers/provider/kafka_provider.go` (`HEAP_OPTS`, `CONF_KAFKA_BROKER_RACK`),
    `operator/controllers/kafka/kafka_reconciler.go` (`checkRacksConfig`, `getRack`, `rolloutBrokers`)
- Link `KAFKA-TC-0027` to the existing `native-config` scenarios it verifies and to
  `broker-settings/properties-from-environment-variables`. The suite's capability stays
  `configuration/native-config`.
- `native-config` itself is not changed.

### Differences between docs and code found while back-filling

None found. Topic-related defaults set by the entrypoint (replication factor, minimum in-sync replicas,
`delete.topic.enable`, automatic topic creation) are already specified in `topic-management/topic-lifecycle` and
are not repeated.

## Capabilities

### New Capabilities

- `configuration/broker-settings`: Environment variable properties, built-in defaults, heap size, rack awareness,
  configuration rollout.

### Modified Capabilities

## Impact

- Components: Kafka image, Kafka operator, `kafka` chart. Behaviour only described.
- Integration tests: `KAFKA-TC-0027` gets `spec:` tags.
