# Spec Delta

## Purpose

Producing and consuming messages is the reason the service exists; every other capability only supports it.
Clients produce messages to Kafka topics and consume them through the Kafka client protocol on the brokers' client
port, using the credentials and transport configured for the cluster.

Authentication and encryption of these connections are specified in `security/authentication` and `security/tls`;
access from outside Kubernetes is specified in `connectivity/external-access`.

## ADDED Requirements

### Requirement: Produce and consume

An authenticated client SHALL be able to produce a message to an existing topic and a consumer subscribed to that
topic SHALL receive the message unchanged, key and value alike.

#### Scenario: Produced message is consumed

- **WHEN** a client produces a message to an existing topic
- **THEN** a consumer of that topic receives the same message

#### Scenario: Messages produced before the consumer started are read

- **WHEN** messages are produced to a topic and a consumer then subscribes from the earliest offset
- **THEN** the consumer receives all messages still inside the topic's retention

#### Scenario: Produce to a missing topic fails

- **WHEN** a client produces to a topic that does not exist, with automatic topic creation disabled
- **THEN** the produce request fails with an unknown topic error (see `topic-management/topic-lifecycle`)

### Requirement: Client endpoint

Clients inside the Kubernetes cluster SHALL connect through the Kafka service (`<global.name>`, default `kafka`) on
port 9092, and each broker SHALL also be reachable through its own service `<global.name>-<broker-id>` on port 9092.

#### Scenario: Client bootstraps through the common service

- **WHEN** a client in the same Kubernetes cluster uses `<global.name>.<namespace>:9092` as bootstrap server
- **THEN** it receives the metadata of all brokers and can produce and consume

#### Scenario: Per-broker service reaches one broker

- **WHEN** a client uses `<global.name>-<broker-id>.<namespace>:9092` as bootstrap server
- **THEN** it reaches that broker and receives the metadata of all brokers
