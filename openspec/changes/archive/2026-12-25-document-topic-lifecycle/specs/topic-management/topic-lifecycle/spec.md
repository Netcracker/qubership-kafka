# Spec Delta

## Purpose

Applications create and change their own topics, and the defaults the cluster applies when they do not state a
replication factor or a minimum in-sync replica count decide whether those topics survive a broker loss. Clients
create topics, add partitions to them and delete them through the Kafka Admin API. When a topic or the cluster
does not set them explicitly, the deployed Kafka applies defaults for automatic topic creation, replication factor
and `min.insync.replicas`.

## ADDED Requirements

### Requirement: Topic creation

The cluster SHALL create a topic requested through the Kafka Admin API with the requested name, number of
partitions and replication factor, and the topic SHALL then appear in the topic list. A requested replication
factor greater than the number of brokers SHALL be rejected and SHALL NOT create the topic.

#### Scenario: Topic is created with requested partitions

- **WHEN** a client with permission to create topics requests a topic with N partitions and a replication
  factor no greater than the number of brokers
- **THEN** the topic appears in the topic list with N partitions

#### Scenario: Replication factor above the broker count is rejected

- **WHEN** a client requests a topic with a replication factor greater than the number of brokers
- **THEN** the request fails and the topic does not appear in the topic list

#### Scenario: Creating an existing topic is rejected

- **WHEN** a client requests a topic whose name already exists
- **THEN** the request fails with a topic-exists error and the existing topic is unchanged

### Requirement: Partition increase

The cluster SHALL increase the number of partitions of an existing topic when requested through the Kafka
Admin API. A request for fewer partitions than the topic has SHALL be rejected and SHALL leave the topic
unchanged, because Kafka cannot remove partitions.

#### Scenario: Partition count is increased

- **WHEN** a client requests more partitions for an existing topic than it has
- **THEN** the topic has the requested number of partitions

#### Scenario: Partition decrease is rejected

- **WHEN** a client requests fewer partitions for an existing topic than it has
- **THEN** the request fails and the topic keeps its partition count

### Requirement: Topic deletion

Topic deletion SHALL be enabled on every broker. A topic deleted through the Kafka Admin API SHALL disappear
from the topic list. Deletion SHALL stay enabled even when `delete.topic.enable` is set to `false` in
`kafka.environmentVariables` or `kafka.config`; this is the one property that deployment parameters cannot
override (see `configuration/broker-settings` and `configuration/native-config`).

#### Scenario: Deleted topic disappears from topic list

- **WHEN** a client deletes an existing topic
- **THEN** the topic no longer appears in the topic list

#### Scenario: Deletion cannot be disabled through deployment parameters

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_DELETE_TOPIC_ENABLE=false`
- **THEN** `server.properties` contains `delete.topic.enable=true` and topics can still be deleted

#### Scenario: Deleting a missing topic is rejected

- **WHEN** a client deletes a topic that does not exist
- **THEN** the request fails with an unknown topic error

### Requirement: Automatic topic creation disabled by default

The `kafka` chart SHALL disable automatic topic creation by default through the entry
`CONF_KAFKA_AUTO_CREATE_TOPICS_ENABLE=false` in `kafka.environmentVariables`, so that a typo in a client's topic
name does not silently create a topic. Automatic topic creation SHALL be enabled only when the deployment sets
`auto.create.topics.enable` to `true`. Because Helm replaces lists, overriding `kafka.environmentVariables`
without this entry also removes the default.

#### Scenario: Producing to a missing topic does not create it

- **WHEN** Kafka is installed with the default `kafka.environmentVariables` and a client produces to a topic
  that does not exist
- **THEN** the topic is not created and the produce request fails with an unknown topic error

#### Scenario: Automatic creation is enabled by a deployment parameter

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_AUTO_CREATE_TOPICS_ENABLE=true`
- **THEN** producing to a topic that does not exist creates it with the cluster default partitions and
  replication factor

### Requirement: Default replication factor

When `CONF_KAFKA_DEFAULT_REPLICATION_FACTOR` is not set, each broker SHALL use as its default replication
factor the number of brokers in the cluster (`spec.replicas` of the Kafka CR), capped at 3. The same value
SHALL be used as the replication factor of the internal `__consumer_offsets` and `__transaction_state`
topics. When `CONF_KAFKA_DEFAULT_REPLICATION_FACTOR` is set, its value SHALL be used for all three.

#### Scenario: Cluster of three or more brokers

- **WHEN** Kafka is deployed with 3 or more brokers and no `CONF_KAFKA_DEFAULT_REPLICATION_FACTOR`
- **THEN** a topic created without a replication factor gets replication factor 3

#### Scenario: Cluster of fewer than three brokers

- **WHEN** Kafka is deployed with 1 or 2 brokers and no `CONF_KAFKA_DEFAULT_REPLICATION_FACTOR`
- **THEN** a topic created without a replication factor gets a replication factor equal to the number of
  brokers

#### Scenario: Explicit default replication factor is used

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_DEFAULT_REPLICATION_FACTOR=2` in a cluster of 3
  brokers
- **THEN** `server.properties` contains `default.replication.factor=2`,
  `offsets.topic.replication.factor=2` and `transaction.state.log.replication.factor=2`

### Requirement: Default minimum in-sync replicas

When `CONF_KAFKA_MIN_INSYNC_REPLICAS` is not set, each broker SHALL use as `min.insync.replicas` a majority of the
default replication factor, computed as `floor(RF / 2) + 1`, except that a default replication factor of 2 SHALL
give 1 so that a two-broker cluster can still accept writes while one broker is down.
`transaction.state.log.min.isr` SHALL follow the same rule unless `CONF_KAFKA_TRANSACTION_STATE_LOG_MIN_ISR` is
set. Explicitly set values SHALL be used as given.

#### Scenario: Default replication factor 3 gives min ISR 2

- **WHEN** the default replication factor is 3 and `CONF_KAFKA_MIN_INSYNC_REPLICAS` is not set
- **THEN** `server.properties` contains `min.insync.replicas=2` and `transaction.state.log.min.isr=2`

#### Scenario: Default replication factor 2 gives min ISR 1

- **WHEN** the default replication factor is 2 and `CONF_KAFKA_MIN_INSYNC_REPLICAS` is not set
- **THEN** `server.properties` contains `min.insync.replicas=1`

#### Scenario: Default replication factor 1 gives min ISR 1

- **WHEN** the default replication factor is 1 and `CONF_KAFKA_MIN_INSYNC_REPLICAS` is not set
- **THEN** `server.properties` contains `min.insync.replicas=1`

#### Scenario: Explicit min ISR is used

- **WHEN** `kafka.environmentVariables` contains `CONF_KAFKA_MIN_INSYNC_REPLICAS=1` and the default
  replication factor is 3
- **THEN** `server.properties` contains `min.insync.replicas=1`
