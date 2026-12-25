# Tasks

## 1. Specs

- [x] 1.1 Sync the three `monitoring` specs into `openspec/specs/`. Verify `openspec validate document-monitoring --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `monitoring/metrics.robot` → capability `monitoring/metrics`: `KAFKA-TC-0007` `broker-jmx-metrics/broker-jmx-metrics-reach-prometheus`; `KAFKA-TC-0008` `monitoring-agent/topic-with-unclean-leader-election-is-reported`.
- [x] 2.2 `monitoring/alerts.robot` → capability `monitoring/alerts`: `KAFKA-TC-0005` `cluster-availability-alerts/one-broker-down-raises-the-degraded-alert`; `KAFKA-TC-0006` `cluster-availability-alerts/all-brokers-down-raise-the-down-alert`.
- [x] 2.3 `monitoring/dashboards_tests.robot` → capability `monitoring/dashboards`: `KAFKA-TC-0061` `kafka-monitoring-dashboard/dashboard-shows-broker-failures`; `KAFKA-TC-0032` `backup-daemon-dashboard-link/link-points-to-the-backup-daemon-dashboard`, and `monitoring/metrics` `backup-daemon-health-metrics/backup-daemon-health-follows-its-pod`.

## 3. Resolve differences

- [ ] 3.1 Remove `KafkaCPULoadAlert` from `docs/public/alerts.md`, or add the rule to the chart if it is wanted.
- [ ] 3.2 Use the rule names `Kafka_Mirror_Maker_Is_Degraded_Alarm` and `Kafka_Mirror_Maker_Is_Down_Alarm` in `docs/public/alerts.md`.
- [ ] 3.3 Fix the threshold parameter of `KafkaBrokerLeaderSkewAlert` and the lag exporter note of `KafkaLagAlert` in `docs/public/alerts.md`; state that alert rules need `global.installDashboard`.
- [x] 3.4 The backup daemon dashboard that `KAFKA-TC-0032` checks is not shipped by the `kafka-service` chart: the
  chart's Kafka Monitoring dashboard only carries a "Backup Daemon Dashboard" link to it. Specced as
  `dashboards/backup-daemon-dashboard-link`; tag the test with that scenario (the linked dashboard's own content is
  delivered with monitoring and out of scope here).

## 4. Cover scenarios without tests

- [ ] 4.1 `helm template` checks for `metrics/service-monitors/service-monitors-can-be-disabled`, `alerts/alert-rules-installation` (both scenarios), `alerts/garbage-collection-alert/gc-threshold-is-taken-from-parameters`, `alerts/resource-alerts/resource-alerts-use-the-95-percent-threshold`, `alerts/partition-distribution-alerts` (both scenarios), `alerts/mirror-maker-alerts/no-mirror-maker-rules-without-mirror-maker-monitoring`, `alerts/consumer-lag-alert/lag-alert-omitted-when-disabled`, `alerts/estimated-lag-alert/estimated-lag-alert-needs-the-lag-exporter`, all three `alerts/custom-lag-alerts` scenarios, `dashboards/dashboard-installation/lag-dashboard-only-with-the-lag-exporter`, `mirror-maker-dashboard-only-with-mirror-maker-monitoring` and `no-dashboards-when-disabled`.
- [ ] 4.2 Robot tests for `metrics/consumer-group-lag-metrics` (both scenarios), `alerts/consumer-lag-alert/lag-above-the-threshold-fires-the-alert` and `dashboards/kafka-exporter-dashboard/dashboard-shows-consumer-group-lag`, run only when the lag exporter is enabled.
- [ ] 4.3 Robot tests for `alerts/version-compatibility-alert/supported-version-raises-no-alert`, `alerts/missing-metrics-alert/stopped-monitoring-agent-raises-the-alert`, `metrics/monitoring-agent/cluster-status-is-published` and `alerts/mirror-maker-alerts/mirror-maker-down-raises-the-alarm` (the last only when Mirror Maker monitoring is installed).
- [ ] 4.4 Decide whether alert rules should depend on `global.installDashboard`; if not, give them their own parameter (backward compatible, defaulting to the current behaviour) and remove the known issue from `monitoring/alerts`.
- [ ] 4.5 `helm template` check for `metrics/backup-daemon-health-metrics/no-backup-daemon-service-monitor-without-monitoring`.
