# Spec

## Purpose

Allows Kafka broker and MirrorMaker 2 (MM2) properties to be specified using their native names
(e.g. `num.io.threads`, `refresh.topics.interval.seconds`) rather than the encoded `CONF_*`
environment variable form. Kafka properties are written to `server.properties`; MirrorMaker
properties are written to `mm2.properties`.

## Requirements

### Requirement: Native config map field

The Kafka CRD and the `kafka` Helm chart SHALL expose `kafka.config`, and the KafkaService CRD and the
`kafka-service` Helm chart SHALL expose `mirrorMaker.config`. Each field SHALL accept a map of native
property names to string values. Keys SHALL be preserved exactly as specified, with no case
conversion, no prefix, and no underscore/dot substitution.

#### Scenario: Kafka properties appear in server.properties under original names

- **WHEN** `kafka.config` is set with entries such as `num.io.threads: "16"` and
  `group.initial.rebalance.delay.ms: "3000"`
- **THEN** `server.properties` inside the running Kafka container SHALL contain
  `num.io.threads=16` and `group.initial.rebalance.delay.ms=3000` under those exact property names

#### Scenario: MirrorMaker properties appear in mm2.properties under original names

- **WHEN** `mirrorMaker.config` is set with entries such as
  `refresh.topics.interval.seconds: "30"` and `sync.group.offsets.enabled: "true"`
- **THEN** `mm2.properties` inside the running MirrorMaker container SHALL contain
  `refresh.topics.interval.seconds = 30` and `sync.group.offsets.enabled = true` under
  those exact property names

#### Scenario: MirrorMaker property names containing arrows or special characters are preserved

- **WHEN** `mirrorMaker.config` contains a key such as `"source->target.sync.group.offsets.enabled": "false"`
- **THEN** `mm2.properties` SHALL contain `source->target.sync.group.offsets.enabled = false`
  exactly as specified

#### Scenario: Empty or absent config map has no effect

- **WHEN** `kafka.config` or `mirrorMaker.config` is absent or set to an empty map
- **THEN** the generated `server.properties` or `mm2.properties` SHALL be identical to what would
  have been produced using only the existing `environmentVariables` mechanism

### Requirement: Precedence of environmentVariables over config

When the same property is set through both `config` and `environmentVariables` of the same
component (`kafka` or `mirrorMaker`), the value from `environmentVariables` SHALL take effect and
the value from `config` SHALL be ignored.

#### Scenario: environmentVariables wins over config for the same Kafka property

- **WHEN** `kafka.config` contains `num.io.threads: "8"` and `kafka.environmentVariables` contains
  `CONF_KAFKA_NUM_IO_THREADS=32`
- **THEN** `server.properties` SHALL contain `num.io.threads=32`

#### Scenario: environmentVariables wins over config for the same MirrorMaker property

- **WHEN** `mirrorMaker.config` contains `refresh.topics.interval.seconds: "30"` and
  `mirrorMaker.environmentVariables` contains `CONF_REFRESH_TOPICS_INTERVAL_SECONDS=60`
- **THEN** `mm2.properties` SHALL contain `refresh.topics.interval.seconds = 60`

#### Scenario: Non-conflicting Kafka entries from both mechanisms are both applied

- **WHEN** `kafka.config` contains `group.initial.rebalance.delay.ms: "3000"` and
  `kafka.environmentVariables` contains `CONF_KAFKA_NUM_IO_THREADS=16`
- **THEN** `server.properties` SHALL contain both `group.initial.rebalance.delay.ms=3000` and
  `num.io.threads=16`

#### Scenario: Non-conflicting MirrorMaker entries from both mechanisms are both applied

- **WHEN** `mirrorMaker.config` contains `refresh.topics.interval.seconds: "30"` and
  `mirrorMaker.environmentVariables` contains `CONF_TASKS_MAX_PER_DATA_PLANE=10`
- **THEN** `mm2.properties` SHALL contain both entries

### Requirement: Invalid entries do not corrupt the properties file

The system SHALL not corrupt `server.properties` or `mm2.properties`, or block other configuration
entries, when a `kafka.config` or `mirrorMaker.config` entry is invalid (e.g. an empty key or a key
that cannot be used as a valid property name). The invalid entry SHALL be logged and skipped.

#### Scenario: Invalid Kafka entry is skipped; valid entries still applied

- **WHEN** `kafka.config` contains one invalid key and one valid key such as `num.io.threads: "16"`
- **THEN** `server.properties` SHALL contain `num.io.threads=16` and the invalid entry SHALL be
  reported in the operator or container logs without stopping the deployment

#### Scenario: Invalid MirrorMaker entry is skipped; valid entries still applied

- **WHEN** `mirrorMaker.config` contains one invalid key and one valid key such as
  `refresh.topics.interval.seconds: "30"`
- **THEN** `mm2.properties` SHALL contain the valid entry and the invalid entry SHALL be reported
  in the operator or container logs without stopping the deployment

### Requirement: Backward compatibility

Deployments that do not set `kafka.config` or `mirrorMaker.config` SHALL continue to operate exactly
as before, with no change to the generated properties files or to pod specifications.

#### Scenario: Existing Kafka deployment without kafka.config is unaffected

- **WHEN** a Kafka deployment is upgraded via Helm and `kafka.config` is not set in values
- **THEN** the operator SHALL not modify the pod template in any way related to native config, and
  `server.properties` SHALL be identical to what the previous release produced

#### Scenario: Existing deployment without mirrorMaker.config is unaffected

- **WHEN** a KafkaService deployment is upgraded via Helm and `mirrorMaker.config` is not set
- **THEN** the operator SHALL not modify the MirrorMaker pod template in any way related to native
  config, and `mm2.properties` SHALL be identical to what the previous release produced

### Requirement: No manual steps beyond Helm upgrade

Adding, changing, or removing entries in `kafka.config` or `mirrorMaker.config` SHALL take effect
through the normal Helm upgrade of the `kafka` or `kafka-service` chart and the resulting pod
rollout, without any additional operator action.

#### Scenario: Kafka config change triggers pod rollout

- **WHEN** `kafka.config` is updated in the Helm values and the chart is upgraded
- **THEN** the Kafka pods SHALL be rolled out with the updated `server.properties` reflecting the
  new config entries

#### Scenario: MirrorMaker config change triggers pod rollout

- **WHEN** `mirrorMaker.config` is updated in the Helm values and the chart is upgraded
- **THEN** the MirrorMaker pods SHALL be rolled out with the updated `mm2.properties` reflecting
  the new config entries
