# Spec

## Purpose

Keeps Kafka and the backup daemon from rolling out while a resize job has already changed a PVC
(recorded by the `pvc-changed-by-job-from` annotation) and the deploy size is still the previous
size, and clears that annotation once the deploy size has caught up. For Kafka the operator
enforces this during reconcile; for the backup daemon the `kafka-service` Helm chart enforces it
at render time.

## Requirements

### Requirement: Stale resize annotation fails Kafka reconcile

Before creating or updating any other Kafka resource, the operator MUST reject the reconcile when a managed PVC carries the annotation `pvc-changed-by-job-from` and that PVC's requested storage is not equal to the deploy size. The rejection MUST be recorded as a failed status and MUST NOT be retried by the controller work queue.

#### Scenario: Broker PVC is larger than the CR size

- **WHEN** broker PVC `pvc-<kafka-name>-<id>` has annotation `pvc-changed-by-job-from` and its storage request is `2Gi` while `spec.storage.size` is `1Gi`
- **THEN** reconcile fails before services, secrets, or deployments are changed, and the annotation remains on the PVC

#### Scenario: Deploy with the size left by the resize job succeeds

- **WHEN** a managed PVC has `pvc-changed-by-job-from`, its storage request is `2Gi`, and the deploy size is `2Gi`
- **THEN** the check passes and the reconcile continues

#### Scenario: Missing PVC or missing annotation

- **WHEN** the managed PVC does not exist, or it exists without `pvc-changed-by-job-from`
- **THEN** this check does not fail the reconcile

#### Scenario: PVC without annotation is reconciled as before

- **WHEN** a managed PVC has no `pvc-changed-by-job-from` annotation, even if its storage request differs from the deploy size
- **THEN** this check does not fail the reconcile and regular reconcile and volume expansion are unaffected

### Requirement: Kafka PVCs covered by the check

The check MUST cover each broker PVC `pvc-<kafka-name>-<broker-id>` for broker ids `1` through `spec.replicas`, using `spec.storage.size`, and the migration-controller PVC `pvc-<kafka-name>-kraft-controller`, using `spec.migrationController.storage.size`.

#### Scenario: Kraft controller PVC is checked separately

- **WHEN** `pvc-<kafka-name>-kraft-controller` has `pvc-changed-by-job-from` and its storage request differs from `spec.migrationController.storage.size`
- **THEN** reconcile fails the same way as for a broker PVC

### Requirement: Annotation is removed when a Kafka PVC is updated

After the size check has passed, an update of an existing managed Kafka PVC MUST remove `pvc-changed-by-job-from`. A PVC that does not have the annotation MUST still be updated.

#### Scenario: Matching size clears the annotation

- **WHEN** the deploy size equals the PVC storage request and the operator updates that PVC
- **THEN** `pvc-changed-by-job-from` is no longer present on the PVC

### Requirement: Helm upgrade fails on a stale backup-daemon resize annotation

When backup daemon is installed, rendering the kafka-service chart MUST fail if PVC `data-<kafka-name>-backup-daemon` has annotation `pvc-changed-by-job-from` and its storage request is not equal to `backupDaemon.storage` (default `1Gi`). The failure MUST abort the release before resources are applied.

#### Scenario: Storage parameter still differs from the PVC

- **WHEN** the backup-daemon PVC request is `2Gi`, the annotation is present, and `backupDaemon.storage` is `1Gi`
- **THEN** Helm upgrade fails and does not apply the release

#### Scenario: Storage parameter matches the PVC

- **WHEN** the annotation is present and `backupDaemon.storage` equals the PVC storage request
- **THEN** this check does not fail the release

#### Scenario: No annotation or no PVC

- **WHEN** the PVC does not exist, or it exists without `pvc-changed-by-job-from`
- **THEN** this check does not fail the release

### Requirement: Backup daemon reconciler removes the annotation only when it is present

The backup-daemon reconciler MUST remove `pvc-changed-by-job-from` from PVC `data-<kafka-service-name>-backup-daemon` when that annotation is present. It MUST NOT update the PVC when the annotation is absent, and a missing PVC MUST NOT fail the reconciler. This removal MUST NOT require a new CRD field.

#### Scenario: Annotation is deleted

- **WHEN** the backup-daemon PVC has annotation `pvc-changed-by-job-from`
- **THEN** the reconciler deletes that annotation and updates the PVC

#### Scenario: Annotation is absent

- **WHEN** the backup-daemon PVC has no `pvc-changed-by-job-from` annotation
- **THEN** the reconciler does not update the PVC for this reason
