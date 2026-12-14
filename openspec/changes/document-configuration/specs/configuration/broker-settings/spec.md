# Spec Delta

## Purpose

Operators have to tune broker behaviour (threads, timeouts, heap, rack placement) without rebuilding images, and
a changed setting has to reach every broker without taking the cluster down. Broker properties, JVM heap and rack
placement are therefore set through the `kafka` chart parameters, and the operator applies configuration changes
by restarting brokers. Native property names in `kafka.config` are covered by `configuration/native-config`.

## ADDED Requirements

### Requirement: Properties from environment variables

Each entry `CONF_KAFKA_<NAME>=<value>` of `kafka.environmentVariables` SHALL set broker property `<name>`, lowercased
with `_` turned into `.`, on every broker. The only exception is `delete.topic.enable`, which the image forces to
`true` as required by `topic-management/topic-lifecycle`.

#### Scenario: Environment variable sets a broker property

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_NUM_IO_THREADS=16`
- **THEN** every broker reports `num.io.threads` as 16

#### Scenario: Forced property is not overridden

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_DELETE_TOPIC_ENABLE=false`
- **THEN** `server.properties` contains `delete.topic.enable=true`

### Requirement: Built-in broker defaults

Brokers SHALL start with `zookeeper.connection.timeout.ms` and `zookeeper.session.timeout.ms` 18000,
`replica.lag.time.max.ms` 30000 and `group.initial.rebalance.delay.ms` 3000 unless these properties are set
explicitly; an explicit value SHALL win.

#### Scenario: Default is used when nothing is set

- **WHEN** Kafka is deployed without `replica.lag.time.max.ms` in `kafka.environmentVariables` or `kafka.config`
- **THEN** brokers report `replica.lag.time.max.ms` as 30000

#### Scenario: Explicit value overrides a built-in default

- **WHEN** `CONF_KAFKA_REPLICA_LAG_TIME_MAX_MS=45000` is set
- **THEN** brokers report `replica.lag.time.max.ms` as 45000

### Requirement: Heap size

Each broker JVM SHALL start with initial and maximum heap equal to `kafka.heapSize` megabytes (default 256).

#### Scenario: Heap follows the parameter

- **WHEN** Kafka is deployed with `kafka.heapSize: 1024`
- **THEN** the broker JVM runs with `-Xms1024m -Xmx1024m`

### Requirement: Rack awareness

When `kafka.racks` is set, broker N SHALL get `broker.rack` equal to the N-th rack. When
`kafka.getRacksFromNodeLabels` is `true`, broker N SHALL get the value of node label `kafka.nodeLabelNameForRack` on
the N-th node of `kafka.storage.nodes`.

#### Scenario: Racks from an explicit list

- **WHEN** Kafka with three brokers is deployed with three racks
- **THEN** each broker reports the rack at its position as `broker.rack`

#### Scenario: Racks from node labels

- **WHEN** Kafka is deployed with `kafka.getRacksFromNodeLabels: true`, a `kafka.nodeLabelNameForRack` and one
  node per broker in `kafka.storage.nodes`
- **THEN** each broker reports the label value of its node as `broker.rack`

### Requirement: Rack configuration validation

The operator SHALL reject the configuration, without applying it, when the number of racks in `kafka.racks`
differs from the broker count, or when `kafka.getRacksFromNodeLabels` is `true` and either
`kafka.nodeLabelNameForRack` is empty or the number of entries in `kafka.storage.nodes` differs from the broker
count.

#### Scenario: Rack count must match brokers

- **WHEN** `kafka.racks` has fewer entries than there are brokers
- **THEN** the operator does not apply the configuration and reports that the counts must be equal

#### Scenario: Label-based racks need a label name

- **WHEN** `kafka.getRacksFromNodeLabels` is `true` and `kafka.nodeLabelNameForRack` is empty
- **THEN** the operator does not apply the configuration and reports that the label name is required

### Requirement: Configuration rollout

When broker settings change, the operator SHALL restart the brokers. With `kafka.rollingUpdate: true` (default), it
SHALL restart them one at a time and wait for each to be ready before the next. With rolling update disabled, it
SHALL restart them without waiting for each.

#### Scenario: Rolling restart keeps the cluster available

- **WHEN** a broker property is changed on a cluster of three brokers with rolling update enabled
- **THEN** brokers restart one after another and clients can produce and consume throughout

#### Scenario: Restart without rolling update

- **WHEN** a broker property is changed with `kafka.rollingUpdate: false`
- **THEN** the brokers are restarted without waiting for each to become ready
