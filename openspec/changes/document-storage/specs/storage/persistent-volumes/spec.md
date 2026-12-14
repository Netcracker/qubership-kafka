# Spec Delta

## Purpose

A broker's log directory is the only copy of the partitions it leads, so it has to survive pod restarts, and it
has to be able to grow when retention or throughput increases without recreating the cluster. Each Kafka broker
therefore keeps its data on its own persistent volume claim, or on an `emptyDir` volume when no persistent storage
is configured. The operator creates the claims from the `kafka.storage` parameters and grows them when the size is
increased.

The guard that stops a rollout while an external resize job has already changed a claim is specified separately in
`storage/pvc-resize`.

## ADDED Requirements

### Requirement: Broker volume claims

For each broker N, the operator SHALL create a `ReadWriteOnce` claim `pvc-<name>-<N>` requesting
`kafka.storage.size` (default `1Gi`) and carrying the annotations in `kafka.pvc.annotations`. The claim's volume
SHALL be selected by the first of these rules that applies:

1. when `kafka.storage.volumes` lists volumes, the claim binds to the N-th listed volume;
2. otherwise, when `kafka.storage.labels` lists labels, the claim selects a volume by the N-th `key=value`;
3. otherwise the claim is provisioned dynamically from `kafka.storage.className`.

A single class name in `kafka.storage.className` SHALL apply to every broker; a list of class names SHALL give one
per broker and its length SHALL equal the number of volumes.

#### Scenario: Dynamic claims from a storage class

- **WHEN** Kafka with three brokers is installed with one class name and no volumes
- **THEN** claims `pvc-<name>-1` to `pvc-<name>-3` are created with that class and the requested size, and each
  broker mounts its own claim

#### Scenario: Claims bound to listed volumes

- **WHEN** `kafka.storage.volumes` lists one pre-created volume per broker
- **THEN** each broker's claim is bound to the volume at its position

### Requirement: Ephemeral broker storage

When no volumes are listed and no class name is set, or the class name is `emptyDir`, brokers SHALL store data on an
`emptyDir` volume, and data SHALL be lost when a broker pod is recreated.

#### Scenario: No storage settings gives emptyDir

- **WHEN** Kafka is installed without volumes and without a class name
- **THEN** no claim is created and each broker's data volume is an `emptyDir`

#### Scenario: Class name emptyDir gives emptyDir

- **WHEN** Kafka is installed with `kafka.storage.className: emptyDir`
- **THEN** no claim is created and each broker's data volume is an `emptyDir`

### Requirement: Broker placement by node

When `kafka.storage.nodes` is set, broker N SHALL be scheduled only on the node with host name equal to the N-th
entry, so that it stays with node-local volumes.

#### Scenario: Broker pinned to its node

- **WHEN** `kafka.storage.nodes` lists one node per broker
- **THEN** each broker pod runs on the node at its position

### Requirement: Volume expansion

When `kafka.storage.size` is raised above a claim's current capacity, the operator SHALL update the claim request
during the broker rollout. When the storage reports that the file system resize waits for the pod, the operator
SHALL scale the broker deployment to zero and back, retrying with growing delays for up to 10 minutes, and SHALL
wait for the broker to be ready before continuing with the next broker.

#### Scenario: Size increase grows broker volumes

- **WHEN** `kafka.storage.size` is increased on a storage class that allows expansion
- **THEN** each broker claim reaches the new capacity and every broker is ready again, one at a time

#### Scenario: Storage class without expansion leaves the broker unchanged

- **WHEN** `kafka.storage.size` is increased on a storage class that does not allow expansion
- **THEN** the claim keeps its capacity and the broker keeps running on its existing volume

### Requirement: Volume shrinking has no effect

Kubernetes claims cannot be shrunk, so lowering `kafka.storage.size` below a claim's current capacity SHALL leave
the claim's capacity and the broker's data unchanged.

#### Scenario: Smaller size does not shrink the claim

- **WHEN** `kafka.storage.size` is lowered below the current capacity of the broker claims
- **THEN** the claims keep their capacity and the brokers keep their data

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- With only `kafka.storage.labels` set (no volumes and no class name), the operator creates claims selected by
  label, but the broker deployment mounts an `emptyDir` because the data-volume check looks only at volumes and
  class names. Brokers then keep data on ephemeral storage while the claims stay unused. Rule 2 of
  `broker-volume-claims` describes the claim that is created, not a mounted volume, until this is fixed.
- The class name value `emptyDir` is treated as "no persistent storage" but is not documented in
  `docs/public/installation.md`.
