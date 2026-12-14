# Spec Delta

## Purpose

Kafka 4.x removes ZooKeeper, so every existing ZooKeeper-based installation has to reach KRaft mode before it can
be upgraded. Doing that by hand means recreating the cluster and losing its data, so the operator migrates a
ZooKeeper-based Kafka cluster to KRaft mode during an upgrade, keeping topics and data.

## ADDED Requirements

### Requirement: Automatic migration

When the `kafka` chart is upgraded with `kafka.kraft.enabled: true`, `kafka.kraft.migration: true`, the ZooKeeper
parameters kept and the `kafka.migrationController` section set, the operator SHALL migrate the cluster: create a
temporary KRaft controller connected to ZooKeeper, restart brokers to copy metadata to it, remove the ZooKeeper
connection, form the KRaft cluster from the brokers, and remove the temporary controller. It SHALL wait up to
`kafka.kraft.migrationTimeout` seconds (default 600) for each step, and SHALL report the migration as failed when
a step does not finish in that time.

#### Scenario: Topics survive migration

- **WHEN** a ZooKeeper-based cluster with topics and data is upgraded with migration enabled
- **THEN** the cluster runs in KRaft mode without ZooKeeper and the topics and their data are still there

#### Scenario: Step that exceeds the timeout fails the migration

- **WHEN** a migration step does not finish within `kafka.kraft.migrationTimeout` seconds
- **THEN** the migration is reported as failed and `status.kraftMigrationStatus` keeps the last completed step

### Requirement: Migration progress

The operator SHALL record the progress in `status.kraftMigrationStatus.status` with the values "Created Kraft
controller with connection to ZooKeeper", "Migrated metadata from ZooKeeper to Kraft in controller", "Removed
ZooKeeper connection and created Kraft cluster" and "Migration finished succesfully". A reconcile after an
interruption SHALL continue from the step after the recorded one.

#### Scenario: Interrupted migration resumes

- **WHEN** the operator restarts after the metadata migration step was recorded
- **THEN** the next reconcile continues by removing the ZooKeeper connection, without creating the controller again

### Requirement: Migration needs ZooKeeper

Rendering the `kafka` chart SHALL fail when migration is requested without `kafka.zookeeperConnect`, because
there is no source cluster to migrate from.

#### Scenario: Migration without ZooKeeper connection is rejected

- **WHEN** the chart is rendered with `kafka.kraft.migration: true` and no `kafka.zookeeperConnect`
- **THEN** rendering fails asking for `kafka.zookeeperConnect`

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The final status value "Migration finished succesfully" is misspelled. It is part of the `Kafka` status that
  users see, and the operator compares against it to decide where to resume, so it cannot be corrected without a
  compatible transition that accepts both spellings.
- When the previous migration status cannot be read, the operator writes to a status pointer that can be nil.
