# Spec Delta

## Purpose

Clients must keep producing and consuming while a single broker, or in ZooKeeper mode the ZooKeeper ensemble, is
unavailable, because a Kafka outage stops every application that depends on it. Kubernetes probes have to detect a
broker that is running but cannot serve, so that traffic is taken away from it instead of failing silently.

## ADDED Requirements

### Requirement: Leader broker failure

When the broker that leads a partition becomes unavailable, the cluster SHALL elect a new leader among the
in-sync replicas, and data already written to a topic replicated to all brokers SHALL stay readable.

#### Scenario: Data is consumed after the partition leader is stopped

- **WHEN** a message is produced to a topic replicated to every broker and the broker leading its partition is
  scaled down to 0
- **THEN** another broker becomes the leader and a consumer reads the message

### Requirement: Messaging without ZooKeeper

In ZooKeeper mode, brokers SHALL keep accepting produce and fetch requests for existing topics while the
ZooKeeper ensemble is unavailable. Topic management (creating, changing and deleting topics) SHALL fail while
ZooKeeper is unavailable and SHALL work again once ZooKeeper is reachable. This requirement does not apply in
KRaft mode, where there is no ZooKeeper ensemble.

#### Scenario: Produce and consume continue while ZooKeeper is down

- **WHEN** ZooKeeper is scaled down to 0 while a topic exists
- **THEN** messages produced before and during the outage are consumed from that topic

#### Scenario: Topic management fails while ZooKeeper is down

- **WHEN** a topic creation is requested while ZooKeeper is scaled down to 0
- **THEN** the request fails and no topic is created

#### Scenario: Topic management resumes after ZooKeeper returns

- **WHEN** ZooKeeper is scaled up again after an outage
- **THEN** topics can again be created and deleted

### Requirement: Broker liveness probe

Each broker container SHALL have a liveness probe that fails when nothing listens on the client port 9092, or
when the broker error log reports the fatal JVM error `a fault occurred in a recent unsafe memory access
operation`. Its timings SHALL be configurable through `kafka.livenessProbe`, with defaults: initial delay 60 s,
timeout 5 s, period 15 s, failure threshold 20.

#### Scenario: Closed client port fails liveness

- **WHEN** nothing listens on port 9092 in the broker container
- **THEN** the liveness probe fails and Kubernetes restarts the container after the failure threshold

#### Scenario: Liveness timings follow the parameters

- **WHEN** Kafka is deployed without `kafka.livenessProbe` overrides
- **THEN** the broker container's liveness probe has initial delay 60 s, timeout 5 s, period 15 s and failure
  threshold 20

### Requirement: Broker readiness probe

Each broker container SHALL have a readiness probe that fails when the broker is not registered in the cluster
metadata, so that the Kafka services stop routing to it. Its timings SHALL be configurable through
`kafka.readinessProbe`, with defaults: initial delay 60 s, timeout 30 s, period 30 s, failure threshold 5.

#### Scenario: Broker missing from cluster metadata is not ready

- **WHEN** a broker process is running but the broker is not listed in the cluster metadata
- **THEN** its pod is reported not ready

#### Scenario: Readiness timings follow the parameters

- **WHEN** Kafka is deployed without `kafka.readinessProbe` overrides
- **THEN** the broker container's readiness probe has initial delay 60 s, timeout 30 s, period 30 s and failure
  threshold 5
