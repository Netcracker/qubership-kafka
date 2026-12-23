# Proposal

## Why

Broker failover, scaling, Cruise Control rebalancing and disaster recovery already exist and are partly covered by
`ha_tests.robot` and the manual `disaster_recovery_tests.robot`, but no spec describes them. This change records
the existing behaviour; it changes no code, CRD or chart parameter.

## What Changes

- Add four specs to the `availability` domain, back-filled from:
  - tests: `availability/ha_tests.robot`, `availability/disaster_recovery_tests.robot`
  - docs: `docs/public/scaling.md`, `docs/public/cruise-control.md`, `docs/public/disaster-recovery.md`
  - code: `operator/controllers/kafka/kafka_reconciler.go` (scale out, scale in, reassignment),
    `operator/controllers/kafka_client.go` (skew check), `operator/controllers/provider/kafka_provider.go`
    (probes, scaling defaults), `operator/controllers/kafkaservice/kafkaservice_controller.go` and
    `backup_daemon_reconciler.go` (switchover), `operator/controllers/provider/mirror_maker_provider.go`
    (DR replication settings), `docker-kafka/docker/kafka-health.sh`, `docker-cruise-control/docker/docker-entrypoint.sh`,
    `kafka` and `kafka-service` chart values and templates
- Link existing tests with `spec:` tags.

### Differences between docs and code found while back-filling

The specs follow the code, except where noted. Each difference is a task below.

1. `docs/public/scaling.md` says partitions are reassigned among all brokers after scale-out. The `kafka` chart
   always renders `kafka.scaling.reassignPartitions`, and an explicit `false` disables the
   reassignment, so with chart defaults nothing is reassigned. The spec follows the code.
2. Mirror Maker replication is no longer a supported disaster recovery option: only the topic configuration backup
   mode is. `availability/disaster-recovery` therefore describes only that mode, while the chart parameters
   (`global.disasterRecovery.mirrorMakerReplication`, `serviceExport`), the operator code paths (Mirror Maker
   scaling per site mode, the 300-second replication check before a side becomes `active`) and
   `docs/public/disaster-recovery.md` still carry it.
3. The DR mode is compared with `disable` in the Mirror Maker and backup daemon code but with `disabled` in the
   Mirror Maker monitoring code and in the docs. A `disabled` request therefore does not scale Mirror Maker or the
   backup daemon down. The spec leaves the `disabled` mode's effect on those components unstated until this is
   fixed.
4. `docs/public/disaster-recovery.md` describes `standby` as "does not accept external requests" in the REST API
   section and as "continues to accept requests" in Detected Problems. The code does not restrict client access;
   the spec follows the code.
5. Cruise Control against a managed Kafka samples metrics from the `__CruiseControlMetrics` topic, which the
   brokers fill only with `kafka.ccMetricReporterEnabled: true` (`kafka` chart, default `false`). Enabling
   `cruiseControl.install` in the `kafka-service` chart does not enable the reporter, and neither chart validates
   the pair, so Cruise Control collects no metric window and refuses every rebalance. Neither
   `docs/public/cruise-control.md` nor the installation parameter table states the dependency.

## Capabilities

### New Capabilities

- `availability/broker-failover`: Leader failover, messaging during a ZooKeeper outage, broker health probes.
- `availability/broker-scaling`: Scale out, automatic partition reassignment, scale in.
- `availability/cluster-rebalancing`: Cruise Control deployment, authenticated API and UI, broker metrics
  reporter, rebalancing, self-healing, Prometheus metrics for external Kafka.
- `availability/disaster-recovery`: Active-standby modes, topic configuration backup replication, switchover,
  DR REST API. Mirror Maker replication is not specified: it is not a supported disaster recovery option.

### Modified Capabilities

## Impact

- Components: operator in both modes, Kafka image, Cruise Control image, backup daemon, Mirror Maker, both charts.
  Behaviour only described.
- Integration tests: `ha_tests.robot` and `disaster_recovery_tests.robot` get `spec:` tags. `KAFKA-TC-0025`
  (container hardening) moves to the `security` domain with `document-security`. `KAFKA-TC-0034` checks message
  replication through Mirror Maker between the two sides; it is marked `deprecated` and kept for history without a
  `spec:` tag, and the supported Mirror Maker replication between two independent clusters becomes the new
  `KAFKA-TC-0062` in the `replication` suite. `KAFKA-TC-0036` is renamed and rewritten as a pure switchover case
  against the topic configuration backup mode, keeping its ID and Jira link.
