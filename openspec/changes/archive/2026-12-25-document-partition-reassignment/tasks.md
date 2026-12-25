# Tasks

## 1. Spec

- [x] 1.1 Sync `topic-management/partition-reassignment` into `openspec/specs/`. Verify `openspec validate document-partition-reassignment --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 Set `Metadata Capability` of `topic-management/rebalance_topic/rebalance_topic.robot` to `topic-management/partition-reassignment` and tag `KAFKA-TC-0029` with `replication-factor-repair/topic-replication-factor-is-raised-to-the-cluster-default`.
- [ ] 2.2 Fix `KAFKA-TC-0029`: it expects the replication factor to equal the broker count, which is wrong for clusters of more than 3 brokers (the default is capped at 3). Compare with `min(broker count, 3)` instead.

## 3. Cover scenarios without tests

- [ ] 3.1 Automated test for `replication-factor-repair/all-under-replicated-topics-are-repaired`.
- [ ] 3.2 Automated test for `leader-rebalancing/leaders-concentrated-on-one-broker-are-spread-out` (create a topic with all replicas assigned leader-first to one broker).
- [ ] 3.3 Automated test for `broker-release/released-broker-holds-no-replicas` and `reassignment-exclusions/health-check-topics-are-not-moved` (cluster of 3 or more brokers; reassign back afterwards).
- [ ] 3.4 Manual test cases for `reassignment-exclusions/unavailable-partitions-are-skipped` and `reassignment-failure-reporting/timeout-fails-the-operation`.
- [ ] 3.5 Automated tests for `listing-under-replicated-topics/under-replicated-topics-are-listed` and `reassignment-failure-reporting/unknown-topic-fails-the-operation`.
