# Tasks

## 1. Specs

- [x] 1.1 Sync the four `lifecycle` specs into `openspec/specs/`. Verify `openspec validate document-lifecycle --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `lifecycle/installation_tests.robot` → capability `lifecycle/installation`: `KAFKA-TC-0030` `custom-labels/custom-labels-appear-on-pods`; `KAFKA-TC-0037`, `0038`, `0040`, `0041`, `0043`, `0044`, `0045`, `0048`, `0049` `chart-installation/clean-install-brings-all-pods-to-ready`; `KAFKA-TC-0039` that scenario and `coordination-mode/zookeeper-install-with-a-connection-string`; `KAFKA-TC-0042` that scenario and `coordination-mode/kraft-install-without-zookeeper`; `KAFKA-TC-0046`, `0047` `restricted-installation/install-with-pre-created-roles-and-crds`.
- [x] 2.2 `lifecycle/upgrade_tests.robot` → capability `lifecycle/upgrade`: `KAFKA-TC-0050`, `0051`, `0052`, `0054` `rolling-upgrade/upgrade-from-an-earlier-release`; `KAFKA-TC-0053` `rolling-upgrade/upgrade-with-changed-parameters`; `KAFKA-TC-0055` `installation/restricted-installation/install-with-pre-created-roles-and-crds` (see proposal, difference 1).
- [x] 2.3 `lifecycle/migration_tests.robot` → capability `lifecycle/kraft-migration`: `KAFKA-TC-0056` `automatic-migration/topics-survive-migration`.
- [x] 2.4 `lifecycle/image_tests/image_tests.robot` → capability `lifecycle/released-images`: `KAFKA-TC-0026` `deployed-images-match-the-release/deployed-images-match-the-release`.

## 3. Resolve differences

- [ ] 3.1 Rewrite the steps of `KAFKA-TC-0055` as an upgrade of a restricted installation, then tag it with `rolling-upgrade/upgrade-from-an-earlier-release`.
- [ ] 3.2 Fix `Get Image Tag` in `image_tests.robot` to take the part after the last `:` of the last path segment; run the `kafka_images` test.
- [ ] 3.3 Guard the nil status in the migration start of `kafka_reconciler.go`, with a unit test.
- [ ] 3.4 Add the migration rendering check and `kafka.kraft.migrationTimeout` to `docs/public/kraft-migration.md`.
- [ ] 3.5 Fill in the "TODO: missing" parts of `KAFKA-TC-0030`, `0048`, `0049` and `0056` from the Jira cases.

## 4. Cover scenarios without tests

- [ ] 4.1 `helm template` checks (with `lookup` stubs where needed) for `installation/coordination-mode/zookeeper-mode-without-a-connection-string-is-rejected`, `installation/chart-installation/no-kafka-resource-for-an-external-kafka`, `kraft-migration/migration-needs-zookeeper/migration-without-zookeeper-connection-is-rejected`, `installation/fixed-cluster-name/changed-name-is-rejected`, `upgrade/kraft-downgrade-guard/return-from-kraft-to-zookeeper-is-rejected`, `upgrade/kafka-4-upgrade-guard/kafka-4-upgrade-from-zookeeper-mode-is-rejected` and `upgrade/kafka-4-upgrade-guard/guard-can-be-skipped`.
- [ ] 4.2 Operator unit tests for `kraft-migration/migration-progress/interrupted-migration-resumes` and `kraft-migration/automatic-migration/step-that-exceeds-the-timeout-fails-the-migration`.
- [ ] 4.3 Extend `KAFKA-TC-0026` to cover `released-images/deployed-images-match-the-release/changed-image-tag-is-reported-as-a-mismatch` (a unit-level check of the comparison is enough; no real tag change is needed).
