# Tasks

## 1. Specs

- [x] 1.1 Sync the four `availability` specs into `openspec/specs/`. Verify `openspec validate document-availability --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `KAFKA-TC-0023`: `broker-failover/messaging-without-zookeeper/produce-and-consume-continue-while-zookeeper-is-down` and `topic-management-resumes-after-zookeeper-returns`.
- [x] 2.2 `KAFKA-TC-0024`: `broker-failover/leader-broker-failure/data-is-consumed-after-the-partition-leader-is-stopped`.
- [x] 2.3 `KAFKA-TC-0033`: `disaster-recovery/site-mode/deployed-mode-is-reported`. `KAFKA-TC-0034` is `deprecated` and untagged (see proposal, difference 2).
- [x] 2.4 `KAFKA-TC-0035`: `disaster-recovery/topic-configuration-backup-mode/topics-created-on-the-old-active-side-exist-after-switchover`.
- [x] 2.5 `KAFKA-TC-0036`, renamed to `Switchover Changes The Active And Standby Side` and rewritten around the topic configuration backup mode (no Mirror Maker steps or expectations): `disaster-recovery/switchover/switchover-waits-for-a-backup-to-restore`.

## 3. Resolve differences

- [ ] 3.1 Retire Mirror Maker replication as a disaster recovery option, in a separate `remove-` change: deprecate or remove `global.disasterRecovery.mirrorMakerReplication` and `serviceExport` (backward compatible), drop the Mirror Maker scaling per site mode, the replication check before a side becomes `active` and the Mirror Maker health check on a standby side, and rewrite `docs/public/disaster-recovery.md` around the topic configuration backup mode. Then remove the first known issue from `availability/disaster-recovery`.
- [x] 3.2 `KAFKA-TC-0034` (Mirror Maker replication between the disaster recovery sides) is marked `deprecated` and kept for history, without a `spec:` tag; the supported Mirror Maker replication between two independent clusters is covered by the new `KAFKA-TC-0062` in `replication/mirror_maker_tests.robot`. The `deprecated` convention is written down in `integration-tests/CONVENTIONS.md`.
- [ ] 3.3 Decide whether the DR mode value is `disable` or `disabled`, make the Mirror Maker, Mirror Maker monitoring and backup daemon code and the docs agree, and then add the `disabled` mode behaviour to `disaster-recovery/site-mode`.
- [ ] 3.4 Correct `docs/public/scaling.md`: partitions are reassigned only with `kafka.scaling.reassignPartitions: true`.
- [ ] 3.5 Correct `docs/public/disaster-recovery.md` REST API section: `standby` and `disabled` do not block client requests.
- [ ] 3.6 Make the Cruise Control metrics reporter dependency explicit: document in `docs/public/cruise-control.md` and the `kafka.ccMetricReporterEnabled` row of `docs/public/installation.md` that rebalancing a managed Kafka needs the reporter, and decide whether `cruiseControl.install: true` should enable, validate or warn about it (backward compatible). 

## 4. Cover scenarios without tests

- [ ] 4.1 Automated tests for `broker-failover/broker-liveness-probe` and `broker-failover/broker-readiness-probe` (read the probe definition of a broker deployment and check commands and default timings).
- [ ] 4.2 Automated test for `broker-failover/messaging-without-zookeeper/topic-management-fails-while-zookeeper-is-down` (extend `KAFKA-TC-0023`).
- [ ] 4.3 Pipeline or manual test cases for `broker-scaling` (scale out with and without `reassignPartitions`, scale in with and without `brokerDeploymentScaleInEnabled`) and for `broker-scaling/default-replication-factor-after-scale-out`.
- [ ] 4.4 Operator unit test for `broker-scaling/reassignment-failure-is-reported/failed-reassignment-is-visible-in-the-cr-status`.
- [ ] 4.5 Automated tests for `cluster-rebalancing/authenticated-rest-api-and-ui` (both rejection scenarios) and the chart-render scenarios via `helm template`; manual test cases for `cluster-rebalancing/rebalancing-through-the-rest-api`, `self-healing` (both scenarios) and `broker-metrics-reporter` (both scenarios, the second checking that `GET /kafkacruisecontrol/state` reports no valid window with the reporter off).
- [ ] 4.6 Manual test cases for `disaster-recovery/site-mode/clients-are-not-blocked-on-a-standby-side`, `topic-configuration-backup-mode/backup-daemon-is-stopped-on-the-standby-side`, `switchover/switchover-without-waiting-for-a-backup` and `switchover/failed-switchover-is-retried` and the `disaster-recovery-rest-api` scenarios including `unknown-mode-is-rejected`.
