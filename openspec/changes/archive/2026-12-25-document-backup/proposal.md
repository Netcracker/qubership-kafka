# Proposal

## Why

The Kafka backup daemon backs up and restores topic configuration and ACLs, evicts old backups and can store them
in S3. The `backup` suites test most of this, but no spec describes it. This change records the existing behaviour;
it changes no code, CRD or chart parameter.

## What Changes

- Add three specs to the `backup` domain, back-filled from:
  - tests: `backup/topics/backup.robot`, `backup/topics/backup_v2.robot`, `backup/acl/acl_backup.robot`
  - docs: `docs/public/backup-daemon.md`, `docs/public/installation.md` (Backup Daemon parameters)
  - code: `backup-daemon/scripts/backup.py`, `backup-daemon/scripts/restore.py`, `backup-daemon/backup-daemon.conf`,
    `kafka-service` chart values and `templates/backup-daemon/`
- Link existing tests with `spec:` tags and set each suite's capability metadata.

### Differences between docs and code found while back-filling

1. `docs/public/backup-daemon.md` says a restore cannot run without `dbs`. The code and `KAFKA-TC-0009` restore
   with only `vault`: every topic that does not exist yet is created. The spec follows the code.
2. `docs/public/backup-daemon.md` calls the regex parameter `topic-regex` in the text; the API and examples use
   `topic_regex`.
3. `docs/public/installation.md` lists `backupDaemon.username`, `backupDaemon.password`, `backupDaemon.s3.keyId`
   and `backupDaemon.s3.keySecret`. The chart reads `global.secrets.backupDaemon.username`, `password`,
   `s3.keyId` and `s3.keySecret`. The spec uses the chart parameters.
4. `docs/public/backup-daemon.md` gives the incremental find endpoint as `/icremental/find`. The Kafka scripts do not
   make incremental backups; the spec leaves incremental backups out.
5. `backup.py` does not store the ACL pattern type, and `restore.py` recreates every ACL as `LITERAL`. A `PREFIXED`
   ACL comes back as a literal ACL for the prefix string. The spec does not state the pattern type; the task list
   asks for a fix.

## Capabilities

### New Capabilities

- `backup/topic-backup`: Full, listed and regex backups of topic configuration; restore by ID or timestamp; ACL
  backup and restore.
- `backup/backup-management`: REST API and authentication, status and listing, find by timestamp, schedule,
  eviction, health.
- `backup/backup-storage`: Local volume, S3 storage, S3 aliases and the version 2 API.

### Modified Capabilities

## Impact

- Components: backup daemon and the `kafka-service` chart. Behaviour only described.
- Integration tests: `backup/*` suites get `spec:` tags and capability metadata. No test moves.
