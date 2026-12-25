# Spec Delta

## Purpose

Installations have to move to a new release without being recreated, and some parameter changes would leave the
cluster unable to read its own metadata. Kafka is therefore upgraded with `helm upgrade` of both charts, and the
`kafka` chart refuses upgrades that would break the cluster's coordination mode.

## ADDED Requirements

### Requirement: Rolling upgrade

An upgrade from an earlier supported release, with the same or changed parameters, SHALL succeed, apply the new
images and parameters, and leave all pods ready, restarting brokers as described in
`configuration/broker-settings`.

#### Scenario: Upgrade from an earlier release

- **WHEN** an installation of an earlier supported release is upgraded to the current release
- **THEN** the upgrade succeeds and every pod is running and ready with the new images

#### Scenario: Upgrade with changed parameters

- **WHEN** an installation is upgraded with changed deployment parameters
- **THEN** the upgrade succeeds and the changed parameters are in effect

### Requirement: KRaft downgrade guard

Rendering the `kafka` chart SHALL fail with "You cannot upgrade Kraft to Kafka with ZooKeeper" when the broker
volume claim is labelled `kraft` and KRaft is not enabled, because a KRaft cluster's metadata cannot be read in
ZooKeeper mode.

#### Scenario: Return from KRaft to ZooKeeper is rejected

- **WHEN** a KRaft installation is upgraded with KRaft disabled
- **THEN** rendering fails and nothing is changed

### Requirement: Kafka 4 upgrade guard

Upgrading a Kafka 3.x installation that does not run in KRaft mode to a Kafka 4.x image SHALL fail with a pointer
to the migration guide, because Kafka 4.x cannot run with ZooKeeper (see `lifecycle/kraft-migration`). The guard
SHALL be skipped when `kafka.kraft.skipUpgradeCheck` is `true`.

#### Scenario: Kafka 4 upgrade from ZooKeeper mode is rejected

- **WHEN** a Kafka 3.x installation in ZooKeeper mode is upgraded to a Kafka 4.x image
- **THEN** rendering fails and refers to the KRaft migration guide

#### Scenario: Guard can be skipped

- **WHEN** the same upgrade is rendered with `kafka.kraft.skipUpgradeCheck: true`
- **THEN** rendering succeeds
