# Spec Delta

## Purpose

A Kafka cluster in a single Kubernetes cluster cannot survive the loss of its site, so two Kafka clusters in
separate Kubernetes clusters form an active-standby pair. The `kafka-service` chart deploys a disaster-recovery
REST server (service `kafka-site-manager`) through which Site Manager or an operator switches each side between
`active`, `standby` and `disabled`. Data reaches the standby side either through Mirror Maker replication or
through backup and restore of topic configurations.

## ADDED Requirements

### Requirement: Site mode

Each side SHALL be deployed in the mode given by `global.disasterRecovery.mode`. In `standby` mode with
`global.disasterRecovery.mirrorMakerReplication.enabled`, Mirror Maker SHALL run on the standby side and
replicate messages and consumer group offsets from the active side; in `active` mode Mirror Maker SHALL be scaled
to 0. Client access to Kafka is not restricted in any mode: clients have to switch to the active side themselves.

#### Scenario: Active-standby pair replicates

- **WHEN** one side is deployed `active` and the other `standby` with Mirror Maker replication enabled
- **THEN** messages produced to a replicated topic on the active side appear under the same topic name on the
  standby side

#### Scenario: Mirror Maker is stopped on the active side

- **WHEN** a side with Mirror Maker replication enabled is in `active` mode
- **THEN** its Mirror Maker deployment has 0 replicas

### Requirement: Mirror Maker replication settings

With Mirror Maker replication enabled for disaster recovery, Mirror Maker SHALL keep topic names unchanged
(`IdentityReplicationPolicy`) and SHALL synchronize consumer group offsets every 5 seconds
(`emit.checkpoints.interval.seconds = 5`, `sync.group.offsets.interval.seconds = 5`), unless these are overridden
in the Mirror Maker configuration.

#### Scenario: Consumer offsets follow to the standby side

- **WHEN** a consumer group commits offsets on the active side
- **THEN** the same group has the corresponding offsets on the standby side within 30 seconds

### Requirement: Topic configuration backup mode

With `global.disasterRecovery.topicsBackup.enabled`, switching a side to `standby` SHALL take a backup of the
topic configurations and then scale the backup daemon to 0; switching a side to `active` SHALL scale the backup
daemon up and restore the latest full backup, which creates missing topics without changing or deleting existing
ones. Messages are not part of this backup. Because the backup daemon is scaled to 0 on a standby side, the
scheduled backups of `backup/backup-management` do not run there.

#### Scenario: Topics created on the old active side exist after switchover

- **WHEN** a topic is created on the active side and a switchover makes the other side active
- **THEN** the topic exists on the new active side with the same configuration

#### Scenario: Backup daemon is stopped on the standby side

- **WHEN** a side with topic backup enabled is switched to `standby`
- **THEN** a backup is taken and the backup daemon deployment then has 0 replicas

### Requirement: Switchover

A mode change SHALL set the KafkaService `status.disasterRecoveryStatus` to `running`, then to `done` or `failed`
with a comment. When the side becomes `active` with Mirror Maker replication enabled, the operator SHALL first
wait up to 300 seconds until all data from the previous active side is replicated, unless the request sets
`no-wait: true`. A failed switchover SHALL be retried when the same mode is requested again.

#### Scenario: Switchover waits for replication

- **WHEN** the standby side is switched to `active` without `no-wait`
- **THEN** the status becomes `done` only after the replication check passes, or `failed` with
  `timeout occurred during replication check` after 300 seconds

#### Scenario: Switchover without replication check

- **WHEN** the standby side is switched to `active` with `no-wait: true`
- **THEN** the mode changes without waiting and the status becomes `done`

#### Scenario: Failed switchover is retried

- **WHEN** the same mode is requested again after a switchover left `status.disasterRecoveryStatus` at `failed`
- **THEN** the switchover runs again and the status becomes `running`

### Requirement: Disaster-recovery REST API

The REST server SHALL serve on port 8080, or 8443 with HTTPS when `global.tls.enabled` and
`global.disasterRecovery.tls.enabled` are `true` (see `security/tls`):
- `GET /healthz` returning `status` `up`, `degraded`, `down` or `disabled`; on a `standby` side the Mirror Maker
  state is included;
- `GET /sitemanager` returning the current `mode` and switchover `status`;
- `POST /sitemanager` with `{"mode": "<mode>"}` changing the mode.
When `global.disasterRecovery.httpAuth.enabled` is `true`, every endpoint SHALL require a Kubernetes service
account token of the Site Manager service account.

#### Scenario: Health reports degraded when a broker is down

- **WHEN** one of several Kafka deployments is not ready
- **THEN** `GET /healthz` returns `{"status":"degraded"}`

#### Scenario: Request without token is rejected when auth is enabled

- **WHEN** `global.disasterRecovery.httpAuth.enabled` is `true` and a request has no bearer token
- **THEN** the request is rejected as unauthorized

#### Scenario: Unknown mode is rejected

- **WHEN** `POST /sitemanager` is called with a `mode` that is not `active`, `standby` or `disabled`
- **THEN** the request is rejected and the current mode does not change

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The `disabled` mode is compared with the string `disable` in the Mirror Maker and backup daemon code, but with
  `disabled` in the Mirror Maker monitoring code and in the documentation. A `disabled` request therefore does
  not scale Mirror Maker or the backup daemon down. This spec states no requirement for what `disabled` does
  until the value is made consistent.
- `docs/public/disaster-recovery.md` describes `standby` as "does not accept external requests" in its REST API
  section and as "continues to accept requests" under Detected Problems. Client access is not restricted in any
  mode.
