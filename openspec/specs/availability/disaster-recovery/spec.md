# Spec

## Purpose

A Kafka cluster in a single Kubernetes cluster cannot survive the loss of its site, so two Kafka clusters in
separate Kubernetes clusters form an active-standby pair. The `kafka-service` chart deploys a disaster-recovery
REST server (service `kafka-site-manager`) through which Site Manager or an operator switches each side between
`active`, `standby` and `disabled`. The standby side is kept in step through backup and restore of topic
configurations, which is the only supported replication path for disaster recovery.

## Requirements

### Requirement: Site mode

Each side SHALL be deployed in the mode given by `global.disasterRecovery.mode` and SHALL report that mode through
its disaster-recovery REST server. Only the topic configuration backup mode SHALL be used to keep the standby side
in step; message replication between the sides is not part of disaster recovery. Client access to Kafka is not
restricted in any mode: clients have to switch to the active side themselves.

#### Scenario: Deployed mode is reported

- **WHEN** a side is deployed with `global.disasterRecovery.mode: standby`
- **THEN** `GET /sitemanager` on that side reports mode `standby`

#### Scenario: Clients are not blocked on a standby side

- **WHEN** a client produces to and consumes from a topic on a side that is in `standby` mode
- **THEN** the requests succeed; the mode does not reject them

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
with a comment. When a side becomes `active`, the operator SHALL wait for a full backup to restore from, unless the
request sets `no-wait: true`, in which case the switchover SHALL continue even though nothing is restored. A failed
switchover SHALL be retried when the same mode is requested again.

#### Scenario: Switchover waits for a backup to restore

- **WHEN** the standby side is switched to `active` without `no-wait` and no full backup is available yet
- **THEN** the status stays `running` until a backup can be restored, and becomes `failed` with a comment if none
  appears before the restore timeout

#### Scenario: Switchover without waiting for a backup

- **WHEN** the standby side is switched to `active` with `no-wait: true` and no full backup is available
- **THEN** the mode changes without restoring anything and the status becomes `done`

#### Scenario: Failed switchover is retried

- **WHEN** the same mode is requested again after a switchover left `status.disasterRecoveryStatus` at `failed`
- **THEN** the switchover runs again and the status becomes `running`

### Requirement: Disaster-recovery REST API

The REST server SHALL serve on port 8080, or 8443 with HTTPS when `global.tls.enabled` and
`global.disasterRecovery.tls.enabled` are `true` (see `security/tls`):
- `GET /healthz` returning `status` `up`, `degraded`, `down` or `disabled` for the Kafka cluster of this side;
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

- Mirror Maker replication for disaster recovery is no longer supported, but the parameters
  (`global.disasterRecovery.mirrorMakerReplication`, `serviceExport`) and the code paths behind them are still
  there: the operator still scales Mirror Maker per site mode, still runs the 300-second replication check before a
  side becomes `active`, and the disaster-recovery daemon still checks Mirror Maker health on a `standby` side.
  `docs/public/disaster-recovery.md` still presents it as one of two replication options.
- The `disabled` mode is compared with the string `disable` in the Mirror Maker and backup daemon code, but with
  `disabled` in the Mirror Maker monitoring code and in the documentation. A `disabled` request therefore does
  not scale Mirror Maker or the backup daemon down. This spec states no requirement for what `disabled` does
  until the value is made consistent.
- `docs/public/disaster-recovery.md` describes `standby` as "does not accept external requests" in its REST API
  section and as "continues to accept requests" under Detected Problems. Client access is not restricted in any
  mode.
