# Proposal

## Why

Kafka metrics, Prometheus alerts, consumer lag monitoring and Grafana dashboards exist and are partly covered by the
`monitoring` suites, but no spec describes them. This change records the existing behaviour; it changes no code,
CRD or chart parameter.

## What Changes

- Add three specs to the `monitoring` domain, back-filled from:
  - tests: `monitoring/metrics.robot`, `monitoring/alerts.robot`, `monitoring/dashboards_tests.robot`
  - docs: `docs/public/monitoring.md`, `docs/public/alerts.md`, `docs/public/installation.md` (Monitoring parameters)
  - code: `kafka-service` chart `values.yaml`, `templates/prometheus_rules.yaml`, `templates/kmm_prometheus_rules.yaml`,
    `templates/_helpers.tpl` (lag rules), dashboard, lag exporter and service monitor templates
- Link existing tests with `spec:` tags and set each suite's capability metadata.

### Differences between docs and code found while back-filling

1. `docs/public/alerts.md` describes `KafkaCPULoadAlert`; the chart has no such rule.
2. `docs/public/alerts.md` names the Mirror Maker alerts `KafkaMirrorMakerIsDegradedAlarm` and
   `KafkaMirrorMakerIsDownAlarm`; the rules are `Kafka_Mirror_Maker_Is_Degraded_Alarm` and
   `Kafka_Mirror_Maker_Is_Down_Alarm`. The spec uses the rule names.
3. `docs/public/alerts.md` says `KafkaLagAlert` requires the lag exporter, but the chart renders it whether or not
   the exporter is enabled; without the exporter its metric is absent and it never fires. Only the seconds alert is
   tied to `monitoring.lagExporter.enabled`.
4. `docs/public/alerts.md` refers to `KafkaBrokerLeaderSkewAlert` with parameter `thresholds.brokerSkewAlert`; the
   rule uses `monitoring.thresholds.brokerLeaderSkewAlert`.
5. Manual test `KAFKA-TC-0032` checks a backup daemon dashboard in Grafana, but the chart ships no backup daemon
   dashboard. The test is left without a spec tag until its source dashboard is identified.
6. The alert rules are installed only with `global.installDashboard: true`, a dashboard parameter. The docs do not
   say that rules depend on it.

## Capabilities

### New Capabilities

- `monitoring/metrics`: Monitoring agent, broker JMX metrics, consumer group lag metrics, service monitors.
- `monitoring/alerts`: Cluster availability, resource, partition distribution, consumer lag, version and Mirror
  Maker alerts.
- `monitoring/dashboards`: Dashboard installation, the Kafka Monitoring and Kafka Exporter dashboards.

Consumer lag is not a capability of its own: it is a function of the system that spans all three — the lag exporter
publishes the metrics, the chart renders lag alert rules from them, and the Kafka Exporter dashboard displays them.
Each part is specified in the capability it belongs to.

### Modified Capabilities

## Impact

- Components: monitoring agent, lag exporter, `kafka-service` chart. Behaviour only described.
- Integration tests: `monitoring/*` suites get `spec:` tags and capability metadata. No test moves.
