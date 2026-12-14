# Spec Delta

## Purpose

A Kafka cluster has to grow and shrink with its load without losing data, and operators need one parameter
(`kafka.replicas`) to do it. The operator adds or stops broker deployments and can reassign partitions so that
partition leaders are spread over the new set of brokers.

Throughout this spec, a broker's **partition-leader skew** is the difference between the number of partitions the
broker leads and the average number of partitions led per broker, expressed as a percentage of that average.

## ADDED Requirements

### Requirement: Scale out

When `kafka.replicas` is increased, the operator SHALL create a deployment, a service and, with persistent
storage, a PVC for each new broker id, and SHALL keep the existing brokers and their data.

#### Scenario: New brokers join the cluster

- **WHEN** `kafka.replicas` is raised from N to M
- **THEN** brokers N+1 to M are running and listed in the cluster metadata, and brokers 1 to N keep their data

### Requirement: Default replication factor after scale out

When a scale-out raises the default replication factor, because the cluster grows from fewer than 3 brokers to 3
or more, the existing brokers SHALL be restarted with the new default. The default itself is specified in
`topic-management/topic-lifecycle`.

#### Scenario: Default replication factor follows the new size

- **WHEN** the cluster grows from 1 or 2 brokers to 3 or more
- **THEN** all brokers restart with default replication factor 3

### Requirement: Automatic partition reassignment

When `kafka.scaling.reassignPartitions` is `true`, the operator SHALL, after each broker rollout, wait up to
`kafka.scaling.allBrokersStartTimeoutSeconds` (default 600) for all brokers to be available and then reassign
partitions topic by topic, waiting up to `kafka.scaling.topicReassignmentTimeoutSeconds` (default 300) per topic,
until no broker's partition-leader skew is above 5 percent. The `kafka` chart default is `false`, which disables
this reassignment.

#### Scenario: Chart default does not reassign partitions

- **WHEN** `kafka.replicas` is increased and `kafka.scaling.reassignPartitions` keeps its default `false`
- **THEN** existing partitions stay on the brokers they were on

#### Scenario: Enabled reassignment spreads leaders to new brokers

- **WHEN** `kafka.replicas` is increased with `kafka.scaling.reassignPartitions: true`
- **THEN** after reconcile completes, the new brokers lead partitions and no broker's partition-leader skew is
  above 5 percent

### Requirement: Reassignment failure is reported

A reassignment that fails or does not finish within its timeout SHALL set
`status.partitionsReassignmentStatus.status` of the Kafka CR to `Failed`.

#### Scenario: Failed reassignment is visible in the CR status

- **WHEN** a topic reassignment does not finish within `kafka.scaling.topicReassignmentTimeoutSeconds`
- **THEN** `status.partitionsReassignmentStatus.status` of the Kafka CR is `Failed`

### Requirement: Scale in

When `kafka.replicas` is decreased and `kafka.scaling.brokerDeploymentScaleInEnabled` is `true` (the `kafka`
chart default), the operator SHALL scale the deployments of brokers with ids above the new `kafka.replicas` to 0
replicas. It SHALL NOT delete those deployments or their PVCs and SHALL NOT move their partitions; partitions
have to be moved off beforehand with `kafka-partitions.sh release_broker` (see
`topic-management/partition-reassignment`) or Cruise Control.

#### Scenario: Excess brokers are stopped

- **WHEN** `kafka.replicas` is lowered from M to N with the chart default
- **THEN** deployments `<name>-<N+1>` to `<name>-<M>` have 0 replicas and their PVCs still exist

#### Scenario: Scale in disabled

- **WHEN** `kafka.replicas` is lowered with `kafka.scaling.brokerDeploymentScaleInEnabled: false`
- **THEN** the excess broker deployments keep running

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- Scale-in does not check whether the brokers being stopped still hold the only replica of a partition, and does
  not move partitions off them. Lowering `kafka.replicas` without draining the brokers first makes those
  partitions unavailable, and the operator reports no error.
- `docs/public/scaling.md` states that partitions are reassigned after every scale-out. With the `kafka` chart
  defaults (`kafka.scaling.reassignPartitions: false`) nothing is reassigned.
