# Spec Delta

## Purpose

An installation has to be reproducible from parameters alone, and parameter combinations that cannot work have to
be rejected before anything is applied rather than leaving a half-installed cluster. Kafka is installed with two
Helm charts: `kafka` installs the operator in `kafka` mode and the `Kafka` resource; `kafka-service` installs the
operator in `kafkaservice` mode and the `KafkaService` resource with the supplementary services.

## ADDED Requirements

### Requirement: Chart installation

The `kafka` chart SHALL create the `Kafka` resource when `kafka.install` is `true` and Kafka is not external, and the
operator SHALL create one Deployment per broker. The `kafka-service` chart SHALL create the `KafkaService` resource,
and the operator SHALL create the enabled supplementary services. After a clean installation all pods SHALL become
ready.

#### Scenario: Clean install brings all pods to ready

- **WHEN** both charts are installed in an empty namespace with valid parameters
- **THEN** the installation succeeds and every pod is running and ready

#### Scenario: No Kafka resource for an external Kafka

- **WHEN** the `kafka` chart is installed with `global.externalKafka.enabled: true`
- **THEN** no `Kafka` resource and no broker Deployment are created

### Requirement: Coordination mode

Kafka 4.x images SHALL always run in KRaft mode. For Kafka 3.x, `kafka.kraft.enabled: true` SHALL select KRaft mode;
otherwise brokers SHALL use ZooKeeper at `kafka.zookeeperConnect`, and rendering SHALL fail with "You must set
kafka.zookeeperConnect" when it is empty.

#### Scenario: KRaft install without ZooKeeper

- **WHEN** Kafka is installed in KRaft mode without ZooKeeper parameters
- **THEN** brokers form a cluster and are ready

#### Scenario: ZooKeeper install with a connection string

- **WHEN** Kafka 3.x is installed with KRaft disabled and `kafka.zookeeperConnect` set
- **THEN** brokers register in ZooKeeper and are ready

#### Scenario: ZooKeeper mode without a connection string is rejected

- **WHEN** the `kafka` chart is rendered for Kafka 3.x with KRaft disabled and no `kafka.zookeeperConnect`
- **THEN** rendering fails asking for `kafka.zookeeperConnect`

### Requirement: Custom labels

Labels in `global.customLabels` SHALL be added to all pods, and labels in a component's `customLabels` SHALL be added
to that component's pods.

#### Scenario: Custom labels appear on pods

- **WHEN** Kafka is installed with global and component custom labels
- **THEN** the pods carry the global labels and their component's labels

### Requirement: Restricted installation

With `global.restrictedEnvironment: true`, the `kafka-service` chart SHALL NOT create cluster roles or cluster role
bindings, so that it can be installed by a user without cluster-scoped rights, with pre-created roles and with CRDs
created beforehand (`--skip-crds`).

#### Scenario: Install with pre-created roles and CRDs

- **WHEN** CRDs and restricted roles are created by an administrator and the charts are installed with
  `--skip-crds` and `global.restrictedEnvironment: true`
- **THEN** the installation succeeds without cluster-scoped resources and all pods are ready

### Requirement: Fixed cluster name

`global.name` SHALL NOT change after installation: rendering the `kafka` chart SHALL fail with "global.name cannot
be changed after installation" when a `Kafka` resource with another name exists in the namespace, because the
existing brokers' data and services are named after it.

#### Scenario: Changed name is rejected

- **WHEN** the `kafka` chart is upgraded with a different `global.name`
- **THEN** rendering fails and nothing is changed
