# Spec Delta

## Purpose

Topics created when the cluster was smaller stay under-replicated, and topics created while brokers were down pile
their leaders onto the brokers that were up, which leaves the cluster unbalanced and a single broker loss able to
cause data loss. Operators repair replication factors and redistribute partition replicas and leaders among
brokers with the `kafka-partitions.sh` script shipped in every Kafka broker container. The script plans a
reassignment with Kafka's reassignment tool, starts it and waits until it completes.

In this spec, replicas or leaders are **spread evenly** when the counts held by any two brokers differ by at most
one.

## ADDED Requirements

### Requirement: Replication factor repair

`./bin/kafka-partitions.sh rebalance_topic <topic>` SHALL raise the replication factor of the given topic to the
broker's default replication factor and then rebalance its replicas across all brokers.
`./bin/kafka-partitions.sh rebalance` SHALL do the same for every topic whose replication factor is lower than
the default replication factor.

#### Scenario: Topic replication factor is raised to the cluster default

- **WHEN** a topic has a replication factor lower than the cluster default replication factor and
  `kafka-partitions.sh rebalance_topic <topic>` is run in a broker container
- **THEN** after the command completes, the topic's replication factor equals the cluster default replication
  factor

#### Scenario: All under-replicated topics are repaired

- **WHEN** several topics have a replication factor lower than the cluster default and
  `kafka-partitions.sh rebalance` is run
- **THEN** each of those topics has the cluster default replication factor and topics that already had it are
  unchanged

### Requirement: Listing under-replicated topics

`./bin/kafka-partitions.sh get_topics` SHALL list the topics whose replication factor is lower than the default
replication factor, without changing any of them.

#### Scenario: Under-replicated topics are listed

- **WHEN** a topic has a replication factor lower than the cluster default and
  `kafka-partitions.sh get_topics` is run
- **THEN** the output names that topic and its replication factor is unchanged afterwards

### Requirement: Leader rebalancing

`./bin/kafka-partitions.sh rebalance_leaders_topic <topic>` SHALL redistribute the replicas and leaders of the
given topic evenly across all brokers without changing its replication factor.
`./bin/kafka-partitions.sh rebalance_leaders` SHALL do the same for all topics.

#### Scenario: Leaders concentrated on one broker are spread out

- **WHEN** all partition leaders of a topic are on one broker and `kafka-partitions.sh rebalance_leaders_topic
  <topic>` is run
- **THEN** the topic's partition leaders are spread evenly across the brokers and the replication factor is
  unchanged

### Requirement: Broker release

`./bin/kafka-partitions.sh release_broker <broker-id>` SHALL reassign the replicas of all topics away from the
given broker to the remaining brokers, so that the broker can be stopped without losing partitions (see
`availability/broker-scaling`).

#### Scenario: Released broker holds no replicas

- **WHEN** `kafka-partitions.sh release_broker <broker-id>` completes
- **THEN** no topic partition has a replica on that broker, except the broker's own health-check topic

### Requirement: Reassignment exclusions

All `kafka-partitions.sh` operations SHALL leave out the broker health-check topics `kafka-health-broker-*`, which
must stay on their own broker, and any partition that is currently unavailable.

#### Scenario: Health-check topics are not moved

- **WHEN** any `kafka-partitions.sh` operation is run
- **THEN** each `kafka-health-broker-<id>` topic keeps its single replica on broker `<id>`

#### Scenario: Unavailable partitions are skipped

- **WHEN** a partition has no available leader while a reassignment is planned
- **THEN** that partition is left out of the plan and the remaining partitions are reassigned

### Requirement: Reassignment failure reporting

All `kafka-partitions.sh` operations SHALL exit with a non-zero code and print the reassignment plan when the
reassignment fails or does not complete within the optional timeout argument, so that the plan can be applied or
reverted by hand.

#### Scenario: Timeout fails the operation

- **WHEN** a timeout in seconds is passed and the reassignment is still in progress after it
- **THEN** the command exits with a non-zero code and prints the reassignment plan

#### Scenario: Unknown topic fails the operation

- **WHEN** `kafka-partitions.sh rebalance_topic <topic>` is run for a topic that does not exist
- **THEN** the command exits with a non-zero code and reassigns nothing
