# Tasks

## 1. Spec

- [x] 1.1 Sync `topic-management/topic-lifecycle` into `openspec/specs/`. Verify `openspec validate document-topic-lifecycle --strict` and `python3 .github/scripts/check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 In `integration-tests/robot/tests/topic-management/crud/topic_tests.robot` set `Metadata Capability` to `topic-management/topic-lifecycle`.
- [x] 2.2 Tag `KAFKA-TC-0020` with `spec:topic-management/topic-lifecycle/topic-creation/topic-is-created-with-requested-partitions`.
- [x] 2.3 Tag `KAFKA-TC-0021` with `spec:topic-management/topic-lifecycle/partition-increase/partition-count-is-increased`.
- [x] 2.4 Tag `KAFKA-TC-0022` with `spec:topic-management/topic-lifecycle/topic-deletion/deleted-topic-disappears-from-topic-list`.
- [x] 2.5 Verify `python3 .github/scripts/check_test_tags.py` reports no errors.

## 3. Cover scenarios without tests

Each new test follows `integration-tests/CONVENTIONS.md` and gets the next free `KAFKA-TC-NNNN` ID.

- [ ] 3.1 Automated test for `automatic-topic-creation-disabled-by-default/producing-to-a-missing-topic-does-not-create-it`: produce to a random missing topic and check it is absent from the topic list.
- [ ] 3.2 Automated test for `default-replication-factor/cluster-of-three-or-more-brokers` and `cluster-of-fewer-than-three-brokers`: create a topic without a replication factor and compare with `min(broker count, 3)`.
- [ ] 3.3 Automated test for `default-minimum-in-sync-replicas`: read `min.insync.replicas` from the broker config and compare with the rule for the cluster default replication factor (covers whichever of the two default scenarios matches the test cluster).
- [ ] 3.4 Automated tests for the rejection scenarios, which need no redeploy: `topic-creation/replication-factor-above-the-broker-count-is-rejected`, `topic-creation/creating-an-existing-topic-is-rejected`, `partition-increase/partition-decrease-is-rejected` and `topic-deletion/deleting-a-missing-topic-is-rejected`.
- [ ] 3.5 Extend the `default-minimum-in-sync-replicas` test to cover `default-replication-factor-1-gives-min-isr-1` on a single-broker cluster.
- [ ] 3.6 Manual or pipeline test cases for scenarios that need a redeploy with changed parameters: `topic-deletion/deletion-cannot-be-disabled-through-deployment-parameters`, `automatic-topic-creation-disabled-by-default/automatic-creation-is-enabled-by-a-deployment-parameter`, `default-replication-factor/explicit-default-replication-factor-is-used`, `default-minimum-in-sync-replicas/explicit-min-isr-is-used`.
