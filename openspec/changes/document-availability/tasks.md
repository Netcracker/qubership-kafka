# Tasks

## 1. Specs

- [x] 1.1 Sync the four `availability` specs into `openspec/specs/`. Verify `openspec validate document-availability --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `KAFKA-TC-0023`: `broker-failover/messaging-without-zookeeper/produce-and-consume-continue-while-zookeeper-is-down` and `topic-management-resumes-after-zookeeper-returns`.
- [x] 2.2 `KAFKA-TC-0024`: `broker-failover/leader-broker-failure/data-is-consumed-after-the-partition-leader-is-stopped`.
- [x] 2.3 `KAFKA-TC-0033`, `KAFKA-TC-0034`: `disaster-recovery/site-mode/active-standby-pair-replicates`.
- [x] 2.4 `KAFKA-TC-0035`: `disaster-recovery/topic-configuration-backup-mode/topics-created-on-the-old-active-side-exist-after-switchover`.
- [x] 2.5 `KAFKA-TC-0036`: `disaster-recovery/switchover/switchover-waits-for-replication` and `disaster-recovery/site-mode/mirror-maker-is-stopped-on-the-active-side`.

## 3. Resolve differences

- [ ] 3.1 Decide whether the DR mode value is `disable` or `disabled`, make the Mirror Maker, Mirror Maker monitoring and backup daemon code and the docs agree, and then add the `disabled` mode behaviour to `disaster-recovery/site-mode`.
- [ ] 3.2 Correct `docs/public/scaling.md`: partitions are reassigned only with `kafka.scaling.reassignPartitions: true`.
- [ ] 3.3 Correct `docs/public/disaster-recovery.md` REST API section: `standby` and `disabled` do not block client requests.
- [ ] 3.4 Fix the endpoint in manual test `KAFKA-TC-0036` to `kafka-site-manager.<namespace>:8080`.

## 4. Cover scenarios without tests

- [ ] 4.1 Automated tests for `broker-failover/broker-liveness-probe` and `broker-failover/broker-readiness-probe` (read the probe definition of a broker deployment and check commands and default timings).
- [ ] 4.2 Automated test for `broker-failover/messaging-without-zookeeper/topic-management-fails-while-zookeeper-is-down` (extend `KAFKA-TC-0023`).
- [ ] 4.3 Pipeline or manual test cases for `broker-scaling` (scale out with and without `reassignPartitions`, scale in with and without `brokerDeploymentScaleInEnabled`) and for `broker-scaling/default-replication-factor-after-scale-out`.
- [ ] 4.4 Operator unit test for `broker-scaling/reassignment-failure-is-reported/failed-reassignment-is-visible-in-the-cr-status`.
- [ ] 4.5 Automated tests for `cluster-rebalancing/authenticated-rest-api-and-ui` (both rejection scenarios) and the chart-render scenarios via `helm template`; manual test cases for `cluster-rebalancing/rebalancing-through-the-rest-api` and `self-healing` (both scenarios).
- [ ] 4.6 Manual test cases for `disaster-recovery/mirror-maker-replication-settings`, `topic-configuration-backup-mode/backup-daemon-is-stopped-on-the-standby-side`, `switchover-without-replication-check`, `switchover/failed-switchover-is-retried` and the `disaster-recovery-rest-api` scenarios including `unknown-mode-is-rejected`.
