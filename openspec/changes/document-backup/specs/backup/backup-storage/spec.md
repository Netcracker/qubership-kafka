# Spec Delta

## Purpose

Backups kept only inside the Kafka installation are lost with it, so they have to be able to leave the cluster.
Backups are kept on a volume of the backup daemon pod or in S3-compatible object storage. S3 storage can be
addressed through named aliases used by the version 2 backup API, so that one daemon can write to several buckets.

## ADDED Requirements

### Requirement: Local backup storage

The backup daemon SHALL store backups under `/opt/kafka/backup-storage` on a persistent volume of size
`backupDaemon.storage` (default `1Gi`), using `backupDaemon.storageClass` or the pre-created
`backupDaemon.persistentVolume`. When neither a storage class nor a persistent volume is set, it SHALL use an
`emptyDir` volume, and backups SHALL be lost when the pod is recreated.

#### Scenario: Daemon without volume settings uses emptyDir

- **WHEN** the backup daemon is installed with `storageClass` and `persistentVolume` left unset
- **THEN** the backup storage volume of the pod is an `emptyDir`

### Requirement: S3 backup storage

With `backupDaemon.s3.enabled: true`, backups SHALL be uploaded to the bucket `backupDaemon.s3.bucket` at
`backupDaemon.s3.url`, using the key from `global.secrets.backupDaemon.s3.keyId` and `keySecret`. The local volume
SHALL serve only as a temporary area: an uploaded backup is removed from it, a restore downloads the backup first,
and eviction deletes backups from S3. With `backupDaemon.s3.sslVerify: true` (default), the S3 certificate SHALL be
verified against the CA from `backupDaemon.s3.sslSecretName` or `backupDaemon.s3.sslCert`, or against the default
CAs when neither is set.

#### Scenario: Backup is stored in S3

- **WHEN** S3 storage is enabled and a backup completes
- **THEN** the backup is in the S3 bucket and can be restored

#### Scenario: Unreachable S3 endpoint fails the backup

- **WHEN** S3 storage is enabled with an endpoint that cannot be reached and a backup is requested
- **THEN** the backup is reported as failed and is not listed as a valid backup

### Requirement: S3 alias secret

When `backupDaemon.s3Aliases` is not empty, the chart SHALL render the aliases into the secret
`<global.name>-backup-daemon-s3-aliases` (key `s3_aliases.json`) and mount it in the daemon; when it is empty, the
secret SHALL NOT be rendered and SHALL NOT be mounted.

#### Scenario: No aliases secret without aliases

- **WHEN** the chart is rendered with `backupDaemon.s3Aliases` empty
- **THEN** no aliases secret is rendered and none is mounted

#### Scenario: Aliases secret is rendered and mounted

- **WHEN** the chart is rendered with one entry in `backupDaemon.s3Aliases`
- **THEN** the secret `<global.name>-backup-daemon-s3-aliases` contains `s3_aliases.json` with that alias and the
  daemon mounts it

### Requirement: S3 aliases and the version 2 API

The version 2 API SHALL accept `POST /api/v1/backup` with `storageName` (an alias name from
`backupDaemon.s3Aliases`), `blobPath` and `databases`, store the backup in the alias bucket under `blobPath`, and
support `POST /api/v1/restore/<backup_id>`, `GET /api/v1/backup/<id>`, `GET /api/v1/restore/<id>` and
`DELETE /api/v1/backup/<id>?blobPath=<path>`. A request naming a `storageName` that is not a configured alias
SHALL be rejected and SHALL NOT create a backup.

#### Scenario: Version 2 backup goes to the default alias bucket

- **WHEN** a version 2 backup is requested with the default alias as storage name and a blob path
- **THEN** the backup is in that alias bucket under that path only, and restoring it recreates the topic

#### Scenario: Unknown storage name is rejected

- **WHEN** a version 2 backup is requested with a `storageName` that is not in `backupDaemon.s3Aliases`
- **THEN** the request is rejected and no backup is created
