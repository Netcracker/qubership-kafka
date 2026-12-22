# Issues to review

These are possible bugs found while back-filling the OpenSpec specs (`openspec/changes/document-*`). None of them has
been fixed or reproduced. Each one needs to be confirmed before it is fixed. Doc-only differences are not listed
here; they are in each change's `proposal.md`.

## Code

### 1. PREFIXED ACLs are restored as LITERAL

- **Where:** `backup-daemon`, ACL backup and restore.
- **What:** The ACL backup does not store the resource pattern type, so the restore recreates every ACL as LITERAL.
- **Effect:** After a restore, an ACL on prefix `orders-` matches only a topic named exactly `orders-`. Clients lose
  access to topics such as `orders-eu`.
- **Spec:** `backup/topic-backup`, "ACL backup and restore". Task in `document-backup/tasks.md`.

### 2. Brokers use `emptyDir` when only storage labels are set

- **Where:** `operator/controllers/provider/kafka_provider.go:378`.
- **What:** The broker mounts a PVC only when `storage.volumes` is set or `storage.className` is set to something
  other than `emptyDir`. When only `kafka.storage.labels` is set, PVCs are created, but the broker Deployment mounts
  `emptyDir` instead.
- **Effect:** Broker data is lost when the pod restarts, even though PVCs exist.
- **Spec:** `storage/persistent-volumes`, "Broker volume claims".

### 3. Possible nil dereference when the migration status cannot be read

- **Where:** `operator/controllers/kafka/kafka_reconciler.go:205-210`.
- **What:** If `StatusUpdater.GetStatus()` returns an error, the code writes to
  `status.KraftMigrationStatus.Status`, but `status` may be nil.
- **Effect:** The operator can panic instead of restarting the migration from the first step.
- **Spec:** `lifecycle/kraft-migration`, "Migration progress".

### 4. Typo in a migration status that the code also reads back

- **Where:** `operator/controllers/kafka/kafka_reconciler.go:219,300,306`.
- **What:** The status is written as `Migration finished succesfully`. The resume logic compares against the same
  string, so a plain spelling fix would break resuming for clusters that already hold the old value.
- **Effect:** Users and tools see the typo in the CR status.
- **Fix:** Accept both spellings when reading the status.

## Monitoring

### 5. `KafkaCPULoadAlert` is documented but has no rule

- **Where:** `docs/public/alerts.md:115` and the alert rules in the `kafka-service` chart.
- **What:** No Prometheus rule with this name exists.
- **Fix:** Add the rule, or remove the section from the docs.
- **Spec:** `monitoring/alerts`.

## Integration tests

### 6. `Get Image Tag` reads the wrong part of the image name

- **Where:** `integration-tests/robot/tests/lifecycle/image_tests/image_tests.robot:13`.
- **What:** After splitting on `:`, the keyword returns `${parts[2]}` whenever there are at least 2 parts.
  - For `repo/image:tag` (2 parts), this index does not exist and the keyword fails.
  - For `host:port/image:tag` (3 parts), it returns the tag only by chance.
- **Fix:** Return the last part.
- **Test:** TC-0026.

### 7. TC-0055 runs clean-install steps instead of an upgrade

- **Where:** `integration-tests/robot/tests/lifecycle/upgrade_tests.robot`.
- **What:** The test is in the upgrade suite, but its steps are those of a clean install with pre-created roles and
  CRDs. It is tagged with the `lifecycle/installation` spec for now.

### 8. TC-0032 checks a dashboard the chart does not ship

- **Where:** `integration-tests/robot/tests/monitoring/dashboards_tests.robot`.
- **What:** The test expects a Backup Daemon dashboard. The `kafka-service` chart ships only a "Backup Daemon
  Dashboard" link from the Kafka Monitoring dashboard (`operator/charts/helm/kafka-service/monitoring/kafka-dashboard.json`);
  the linked dashboard is delivered with monitoring, not with this chart.
- **Fix:** Done. Specced as `monitoring/dashboards/backup-daemon-dashboard-link` and tagged the test to it.
