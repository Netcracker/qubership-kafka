# Spec

## Purpose

Operators cannot watch dashboards continuously, so the conditions that need a human — brokers down, resources
exhausted, partitions badly distributed, consumers falling behind — have to raise alerts by themselves. The
`kafka-service` chart ships Prometheus alert rules for the Kafka cluster, consumer lag and Mirror Maker. Alerts carry
the namespace and release so that several installations can share one Prometheus.

## Requirements

### Requirement: Alert rules installation

When monitoring is installed, `global.installDashboard` is `true` and `monitoring.installGrafanaDashboard` is not
`false`, the chart SHALL create the `PrometheusRule` `prometheus-kafka-service-rules`. Each rule SHALL wait 3 minutes
before firing (5 minutes for the compatibility alert) and SHALL have labels `severity`, `namespace` and `service`.

#### Scenario: Rules are not rendered without dashboards

- **WHEN** the chart is rendered with `global.installDashboard: false`
- **THEN** no `PrometheusRule` is rendered

#### Scenario: Rules carry the namespace and release labels

- **WHEN** the chart is rendered with dashboards enabled
- **THEN** every rule of `prometheus-kafka-service-rules` has `severity`, `namespace` and `service` labels

### Requirement: Cluster availability alerts

`KafkaIsDegradedAlert` (severity `high`) SHALL fire when some brokers are down and the cluster still works.
`KafkaIsDownAlert` (severity `critical`) SHALL fire when all brokers are down. An alert SHALL return to inactive
after the brokers recover.

#### Scenario: One broker down raises the degraded alert

- **WHEN** one broker of a cluster with three or more brokers is stopped
- **THEN** `KafkaIsDegradedAlert` becomes pending, and inactive again after the broker is back

#### Scenario: All brokers down raise the down alert

- **WHEN** all brokers are stopped
- **THEN** `KafkaIsDownAlert` becomes pending, and inactive again after the brokers are back

### Requirement: Missing metrics alert

`KafkaMetricsAreAbsent` SHALL fire when `kafka_cluster_status` is absent for the namespace, so that a monitoring
agent that has stopped reporting is not mistaken for a healthy cluster.

#### Scenario: Stopped monitoring agent raises the alert

- **WHEN** the monitoring deployment is scaled to 0 so that `kafka_cluster_status` is no longer published
- **THEN** `KafkaMetricsAreAbsent` becomes pending, and inactive again after the agent is back

### Requirement: Resource alerts

The rules SHALL include `KafkaCPUUsageAlert`, `KafkaMemoryUsageAlert` and `KafkaHeapMemoryUsageAlert`, firing when a
broker uses more than 95 percent of its CPU limit, memory limit or maximum heap.

#### Scenario: Resource alerts use the 95 percent threshold

- **WHEN** the chart is rendered with dashboards enabled
- **THEN** the expressions of `KafkaCPUUsageAlert`, `KafkaMemoryUsageAlert` and `KafkaHeapMemoryUsageAlert` compare
  against 95 percent of the broker's CPU limit, memory limit and maximum heap

### Requirement: Garbage collection alert

`KafkaGCCountAlert` SHALL fire when a broker's garbage collection rate exceeds
`monitoring.thresholds.gcCountAlert` (default 10).

#### Scenario: GC threshold is taken from parameters

- **WHEN** the chart is rendered with a custom `monitoring.thresholds.gcCountAlert`
- **THEN** the `KafkaGCCountAlert` expression uses that threshold

### Requirement: Partition distribution alerts

`KafkaPartitionCountAlert` SHALL fire when a broker holds more partitions than
`monitoring.thresholds.partitionCountAlert` (default 4000). `KafkaBrokerSkewAlert` and `KafkaBrokerLeaderSkewAlert`
SHALL fire when a broker's partition or leader skew exceeds `monitoring.thresholds.brokerSkewAlert` or
`monitoring.thresholds.brokerLeaderSkewAlert` percent (default 50) and the broker holds more partitions than the
broker count. Skew is defined as in `availability/broker-scaling`. Each of these three alerts SHALL be omitted when
its own threshold parameter is set to an empty value.

#### Scenario: Skew alert omitted without threshold

- **WHEN** the chart is rendered with `monitoring.thresholds.brokerSkewAlert` empty
- **THEN** the rules contain no `KafkaBrokerSkewAlert`

#### Scenario: Partition count alert omitted without threshold

- **WHEN** the chart is rendered with `monitoring.thresholds.partitionCountAlert` empty
- **THEN** the rules contain no `KafkaPartitionCountAlert`

### Requirement: Consumer lag alert

`KafkaLagAlert` SHALL fire when the highest consumer group lag in the namespace exceeds
`monitoring.thresholds.lagAlert` (default 100000). The rule SHALL be omitted when `monitoring.thresholds.lagAlert`
is `-1`. The rule is rendered whether or not the lag exporter is enabled, but its metric
(see `monitoring/metrics`) only exists when the exporter is enabled, so without the exporter the alert can never
fire.

#### Scenario: Lag alert omitted when disabled

- **WHEN** the chart is rendered with `monitoring.thresholds.lagAlert: -1`
- **THEN** the rules contain no `KafkaLagAlert`

#### Scenario: Lag above the threshold fires the alert

- **WHEN** the lag exporter is enabled and a consumer group's lag stays above `monitoring.thresholds.lagAlert`
- **THEN** `KafkaLagAlert` becomes pending, and inactive again after the group has caught up

### Requirement: Estimated lag alert

`KafkaEstimatedLagSecondsAlert` SHALL be rendered only when `monitoring.lagExporter.enabled` is `true`, and SHALL
fire when the lag divided by the recent produce rate exceeds `monitoring.thresholds.lagAlertSeconds`
(default 3600). The rule SHALL be omitted when `monitoring.thresholds.lagAlertSeconds` is `-1`.

#### Scenario: Estimated lag alert needs the lag exporter

- **WHEN** the chart is rendered with `monitoring.lagExporter.enabled: false`
- **THEN** the rules contain no `KafkaEstimatedLagSecondsAlert`

### Requirement: Custom lag alerts

Each entry of `monitoring.thresholds.lagAlertConfiguration` SHALL require `alertName` and SHALL create lag alerts
filtered by the `topics` and `groups` regexes (default `.*`) with its own `lagAlert` and `lagAlertSeconds`. An entry
that sets only `lagAlert` SHALL create one alert named `<alertName>`; when `lagAlertSeconds` is set as well, the
seconds alert SHALL be named `<alertName>Seconds`. Rendering SHALL fail when `alertName` is missing.

#### Scenario: Entry with both thresholds creates two alerts

- **WHEN** an entry `OrdersLag` sets `lagAlert` and `lagAlertSeconds` and the lag exporter is enabled
- **THEN** the rules contain `OrdersLag` and `OrdersLagSeconds`, filtered by the entry's topics and groups

#### Scenario: Entry with one threshold creates one alert

- **WHEN** an entry `OrdersLag` sets only `lagAlert`
- **THEN** the rules contain `OrdersLag` and no `OrdersLagSeconds`

#### Scenario: Entry without alert name fails rendering

- **WHEN** an entry of `lagAlertConfiguration` has no `alertName`
- **THEN** `helm template` fails with a message naming the entry

### Requirement: Version compatibility alert

`SupplementaryServicesCompatibilityAlert` SHALL fire when a broker reports a Kafka version outside 3.x.y and 4.x.y,
because the supplementary services are only supported against those versions.

#### Scenario: Supported version raises no alert

- **WHEN** the brokers run Kafka 4.x
- **THEN** `SupplementaryServicesCompatibilityAlert` is inactive

### Requirement: Mirror Maker alerts

When Mirror Maker monitoring is installed, the chart SHALL create `prometheus-kafka-mirror-maker-rules` with
`Kafka_Mirror_Maker_Is_Degraded_Alarm`, firing when some Mirror Maker pods are down, and
`Kafka_Mirror_Maker_Is_Down_Alarm`, firing when all are down.

#### Scenario: Mirror Maker down raises the alarm

- **WHEN** all Mirror Maker pods are stopped
- **THEN** `Kafka_Mirror_Maker_Is_Down_Alarm` becomes pending

#### Scenario: No Mirror Maker rules without Mirror Maker monitoring

- **WHEN** the chart is rendered without Mirror Maker monitoring
- **THEN** no `prometheus-kafka-mirror-maker-rules` is rendered

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The alert rules are rendered only when `global.installDashboard` is `true`, a Grafana dashboard parameter. An
  installation that uses Prometheus without Grafana therefore gets no alerts, and the documentation does not say so.
- `docs/public/alerts.md` documents a `KafkaCPULoadAlert` that the chart does not ship, names the Mirror Maker
  alerts `KafkaMirrorMakerIsDegradedAlarm` and `KafkaMirrorMakerIsDownAlarm` instead of the rendered rule names,
  and gives `KafkaBrokerLeaderSkewAlert` the parameter `thresholds.brokerSkewAlert`.
- `KafkaLagAlert` is rendered even when the lag exporter is disabled. Its metric does not exist then, so the rule
  is permanently inactive and gives no warning that lag is unmonitored. `docs/public/alerts.md` instead states
  that the alert requires the lag exporter.
- The two lag thresholds use `-1` to omit a rule, while the other thresholds use an empty value. The two
  conventions are not interchangeable.
