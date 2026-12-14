# Tasks

## 1. Specs

- [x] 1.1 Sync the three `backup` specs into `openspec/specs/`. Verify `openspec validate document-backup --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `backup/topics/backup.robot` keeps capability `backup` because it covers two capabilities. Tests for `backup/topic-backup`: `KAFKA-TC-0009` `topic-restore/deleted-topic-is-restored-with-its-configuration` and `topic-configuration-backup/full-backup-captures-all-topics`; `KAFKA-TC-0010` `topic-restore/restore-by-timestamp`; `KAFKA-TC-0012` `topic-restore/deleted-topic-is-restored-with-its-configuration`; `KAFKA-TC-0013` `topic-configuration-backup/granular-backup-of-listed-topics`; `KAFKA-TC-0017` `topic-configuration-backup/granular-backup-by-topic-regex` and `topic-restore/restore-by-topic-regex`.
- [x] 2.2 Tests in `backup/topics/backup.robot` for `backup/backup-management`: `KAFKA-TC-0011` `find-backup-by-timestamp/exact-timestamp-finds-the-backup`; `KAFKA-TC-0014` `backup-eviction/backup-is-deleted-by-id`; `KAFKA-TC-0015` `backup-daemon-rest-api/request-without-credentials-is-rejected`; `KAFKA-TC-0016` `backup-eviction/backup-can-be-marked-not-evictable`; `KAFKA-TC-0031` the three `find-backup-by-timestamp` scenarios.
- [x] 2.3 `backup/topics/backup_v2.robot` → capability `backup/backup-storage`: `KAFKA-TC-0018` `s3-aliases-and-the-version-2-api/version-2-backup-goes-to-the-default-alias-bucket`.
- [x] 2.4 `backup/acl/acl_backup.robot` → capability `backup/topic-backup`: `KAFKA-TC-0004` `acl-backup-and-restore/acls-are-restored-with-topics`.

## 3. Resolve differences

- [ ] 3.1 Correct `docs/public/backup-daemon.md`: a restore without `dbs` creates all missing topics; use `topic_regex` in the text; fix or drop the `/icremental/find` example.
- [ ] 3.2 Correct `docs/public/installation.md`: name `global.secrets.backupDaemon.username`, `password`, `s3.keyId` and `s3.keySecret`.
- [ ] 3.3 Store the ACL resource pattern type in `backup.py` and restore it in `restore.py` (old snapshots without it stay `LITERAL`), with unit tests; then add the pattern type to `acl-backup-and-restore` in the spec.

## 4. Cover scenarios without tests

- [ ] 4.1 Automated tests for `topic-configuration-backup/backup-of-a-missing-topic-fails`, `topic-configuration-backup/regex-matching-no-topic-produces-an-empty-backup`, `topic-restore/full-restore-skips-existing-topics`, `topic-restore/restore-of-an-unknown-backup-fails` and `granular-restore-is-all-or-nothing/granular-restore-with-an-existing-topic-creates-nothing`.
- [ ] 4.2 Automated tests for `backup-status-and-listing/completed-backup-is-described`, `backup-status-and-listing/unknown-backup-id-is-not-found`, `backup-daemon-rest-api/request-with-wrong-credentials-is-rejected` and `backup-daemon-health/health-reports-the-last-backup`.
- [ ] 4.3 `helm template` checks for `local-backup-storage/daemon-without-volume-settings-uses-emptydir`, `s3-alias-secret/no-aliases-secret-without-aliases` and `s3-alias-secret/aliases-secret-is-rendered-and-mounted`.
- [ ] 4.4 Pipeline or manual test cases for `scheduled-backups/scheduled-backup-is-created`, `backup-eviction/default-policy-keeps-one-backup-per-day`, `backup-status-and-listing/backup-requested-while-another-one-runs-is-queued`, `s3-backup-storage/backup-is-stored-in-s3`, `s3-backup-storage/unreachable-s3-endpoint-fails-the-backup` and `s3-aliases-and-the-version-2-api/unknown-storage-name-is-rejected`.
- [ ] 4.5 Confirm against the daemon whether the read-only endpoints require credentials, then state it in `backup-daemon-rest-api` and remove the known issue.
