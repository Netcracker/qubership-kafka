# Proposal

## Why

Installation, upgrade, ZooKeeper-to-KRaft migration and the released-image check are covered by pipeline, manual
and image tests, but no spec describes the behaviour they check. This change records the existing behaviour; it
changes no code, CRD or chart parameter.

## What Changes

- Add four specs to the `lifecycle` domain, back-filled from:
  - tests: `lifecycle/installation_tests.robot`, `lifecycle/upgrade_tests.robot`, `lifecycle/migration_tests.robot`,
    `lifecycle/image_tests/image_tests.robot`
  - docs: `docs/public/installation.md`, `docs/public/kraft-migration.md`
  - code: `kafka` chart `templates/cr.yaml` and `_helpers.tpl` (render checks), `kafka-service` chart
    (`restrictedEnvironment`, `customLabels`, `kafka.monitoredImages`),
    `operator/controllers/kafka/kafka_reconciler.go` (migration steps and status)
- Link the lifecycle tests with `spec:` tags and set each suite's capability metadata.

### Differences between docs and code found while back-filling

1. `KAFKA-TC-0055` "Upgrade From Previous Sprint To Latest Sprint Restricted" has clean-install steps (its own
   documentation says so). It is tagged with the restricted installation scenario until its steps are fixed.
2. `image_tests.robot` `Get Image Tag` returns `parts[2]` whenever the image splits into more than one part. For an
   image without a registry port (`name:tag`) there is no `parts[2]`, so the keyword fails. The test passes only
   with images such as `host:port/name:tag`.
3. The migration status value "Migration finished succesfully" is misspelled. It is visible in the `Kafka` status
   and the operator compares against it to resume, so it cannot be corrected without a compatible transition.
4. In `kafka_reconciler.go`, when the previous status cannot be read, the code writes to the returned status
   pointer, which can be nil.
5. `docs/public/kraft-migration.md` does not say that the chart refuses to render a migration without
   `kafka.zookeeperConnect`, or that `kafka.kraft.migrationTimeout` (default 600 seconds) limits each step.
6. Several pipeline tests (`KAFKA-TC-0030`, `KAFKA-TC-0048`, `KAFKA-TC-0049`, `KAFKA-TC-0056`) have "TODO: missing"
   preconditions, steps or expected results.

## Capabilities

### New Capabilities

- `lifecycle/installation`: Chart installation, coordination mode, custom labels, restricted installation, fixed
  cluster name.
- `lifecycle/upgrade`: Rolling upgrade and upgrade guards.
- `lifecycle/kraft-migration`: Automatic migration, progress and resumption, ZooKeeper requirement.
- `lifecycle/released-images`: Deployed images match the release.

### Modified Capabilities

## Impact

- Components: both charts and the Kafka operator. Behaviour only described.
- Integration tests: `lifecycle/*` suites get `spec:` tags and capability metadata. No test moves.
