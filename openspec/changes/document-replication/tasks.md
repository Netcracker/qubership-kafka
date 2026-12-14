# Tasks

## 1. Specs

- [x] 1.1 Sync the two `replication` specs into `openspec/specs/`. Verify `openspec validate document-replication --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 No integration test covers this domain. Operator unit tests (`kmmconfig_controller_test.go`, `transformation_configurator_test.go`) cover config generation but are not Robot tests and get no tags.

## 3. Resolve differences

- [ ] 3.1 Correct the header filter class in `docs/public/replication.md` and `docs/public/kmmConfigurator.md` to a class the extension ships.
- [ ] 3.2 Document in `docs/public/replication.md` that internal topics and `__` topics are excluded when repeated replication is off.
- [ ] 3.3 Add `repeatedReplication`, `refreshTopicsIntervalSeconds` and `refreshGroupsIntervalSeconds` to the `mirrorMaker` section of `kafka-service` `values.yaml`, commented out so rendering does not change; check with `helm template`.
- [ ] 3.4 Document in `docs/public/kmmConfigurator.md` that deleting a `KmmConfig` does not remove its topics.

## 4. Cover scenarios without tests

- [ ] 4.1 `helm template` plus operator unit-test checks for `replication-flows/flows-are-disabled-by-default`, `replicated-topic-names` (both scenarios), `replicated-topic-settings` (both scenarios) and `repeated-replication` (both scenarios).
- [ ] 4.2 Robot suite `replication/mirror_maker_tests.robot` for two clusters, run only when a second Kafka is configured: `region-receives-topics-from-other-clusters`, `message-transformations/records-with-an-excluded-header-are-not-replicated` and `include-filter-keeps-only-matching-records`.
- [ ] 4.3 Robot tests for `kmm-configurator` (topics added, duplicates ignored, targets default to `target.dc`, unknown source reported, unresolvable target reported, status update does not trigger processing, topics stay after deletion), run only when the configurator is enabled.
- [ ] 4.4 Pipeline or manual test cases for `mirror-maker-deployment`, `cluster-connections` (both scenarios) and `mirror-maker-properties-from-environment-variables`.
