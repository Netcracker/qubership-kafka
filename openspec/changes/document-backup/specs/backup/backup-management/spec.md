# Spec Delta

## Purpose

Topic configuration can be lost by an accidental delete or a failed migration, and recreating it by hand is slow
and error-prone. The Kafka backup daemon, installed by the `kafka-service` chart with `backupDaemon.install: true`
(default `false`), creates backups on a schedule, evicts old ones and exposes a REST API to start, find, inspect
and delete backups.

## ADDED Requirements

### Requirement: Backup daemon REST API

The backup daemon SHALL be reachable through the service `<global.name>-backup-daemon` on port 8080, or on HTTPS port
8443 when `global.tls.enabled` and `backupDaemon.tls.enabled` (default `true`) are both `true`. When
`global.secrets.backupDaemon.username` and `password` are set, operations that change state (backup, restore,
eviction) SHALL require these credentials with basic authentication; when they are empty, authentication SHALL be
disabled.

#### Scenario: Request without credentials is rejected

- **WHEN** credentials are configured and a backup is requested without them
- **THEN** the daemon answers HTTP 401 and no backup is started

#### Scenario: Request with wrong credentials is rejected

- **WHEN** credentials are configured and a backup is requested with a wrong password
- **THEN** the daemon answers HTTP 401 and no backup is started

### Requirement: Backup status and listing

`GET /jobstatus/<id>` SHALL report the status of a backup or restore task as `Successful`, `Queued`, `Processing` or
`Failed`. `GET /listbackups` SHALL list backup IDs, and `GET /listbackups/<id>` SHALL describe one backup, including
its timestamp `ts`, `failed`, `evictable`, `locked`, `valid` and size, or answer HTTP 404 for an unknown ID.

#### Scenario: Completed backup is described

- **WHEN** a backup has finished
- **THEN** `GET /listbackups/<id>` returns its timestamp and `failed` is `false`

#### Scenario: Unknown backup ID is not found

- **WHEN** `GET /listbackups/<id>` is called with an ID that does not exist
- **THEN** the daemon answers HTTP 404

#### Scenario: Backup requested while another one runs is queued

- **WHEN** a backup is requested while another backup task is still processing
- **THEN** `GET /jobstatus/<id>` of the new task reports `Queued` until the running task finishes

### Requirement: Find backup by timestamp

`GET /find` with a body `{"ts": <unix millis>}` SHALL return the backup with that timestamp or, if none matches, the
first newer backup. When no backup is that recent, it SHALL answer HTTP 404 with
"backup with ts <ts> or newer not found".

#### Scenario: Exact timestamp finds the backup

- **WHEN** `/find` is called with the timestamp of an existing backup
- **THEN** that backup is returned

#### Scenario: Approximate timestamp finds the next newer backup

- **WHEN** `/find` is called with a time between two backups
- **THEN** the later of the two backups is returned

#### Scenario: Timestamp after the latest backup is not found

- **WHEN** `/find` is called with a time later than the newest backup
- **THEN** the daemon answers HTTP 404

### Requirement: Scheduled backups

The daemon SHALL create a full backup on the cron schedule `backupDaemon.backupSchedule` (default `0 0 * * *`, every
day at midnight).

#### Scenario: Scheduled backup is created

- **WHEN** the scheduled time passes
- **THEN** a new full backup appears in the backup list

### Requirement: Backup eviction

Full backups SHALL be evicted by the policy `backupDaemon.evictionPolicy` (default `0/1d,7d/delete`), a
comma-separated list of `<start>/<interval>` rules. A rule `<start>/<interval>` keeps, among the backups older than
`<start>`, only the newest backup within each `<interval>`-long window and deletes the rest; a rule
`<start>/delete` deletes every backup older than `<start>`. With the default policy, backups older than 0 days are
thinned to one per day, and backups older than 7 days are deleted. Granular backups SHALL be evicted by the policy
`7d/delete`. A backup requested with `"allow_eviction":"False"` SHALL be marked not evictable and SHALL NOT be
removed by the eviction policy. `POST /evict/<id>` SHALL delete the named backup immediately, whatever the
eviction policy says.

#### Scenario: Backup can be marked not evictable

- **WHEN** a backup is requested with `allow_eviction` `False`
- **THEN** the backup is listed with `evictable` `false` and can be restored

#### Scenario: Default policy keeps one backup per day

- **WHEN** several backups of the same day are older than the start of the first rule and eviction runs with the
  default policy
- **THEN** only the newest backup of that day is still listed

#### Scenario: Backup is deleted by ID

- **WHEN** `POST /evict/<id>` is called for an existing backup
- **THEN** the backup is no longer listed and `GET /listbackups/<id>` answers HTTP 404

### Requirement: Backup daemon health

`GET /health` SHALL report the daemon status, the backup queue size, storage usage and the last and last successful
backups. The pod liveness and readiness probes SHALL use `/health/live` and `/health/ready`.

#### Scenario: Health reports the last backup

- **WHEN** a backup has completed and `/health` is called
- **THEN** the response contains the storage usage and the ID of the last backup

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- This spec does not state whether the read-only endpoints (`/jobstatus`, `/listbackups`, `/find`, `/health`)
  require the configured credentials. That has to be confirmed against the daemon before it is specified.
- `docs/public/backup-daemon.md` documents an incremental find endpoint `/icremental/find`. The Kafka scripts make
  no incremental backups, so no incremental behaviour is specified.
