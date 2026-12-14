# Spec Delta

## Purpose

A consumer that falls behind is invisible in broker metrics alone, yet it is the usual first sign that a
downstream application is failing. The Kafka lag exporter therefore publishes consumer group lag to Prometheus,
and alert rules warn when consumers fall behind.

## ADDED Requirements

### Requirement: Lag exporter

With `monitoring.lagExporter.enabled: true` (default `false`), the chart SHALL run the lag exporter in the monitoring
deployment, publish consumer group lag and partition offsets for topics and groups matching the configured white and
black lists, and create its service monitor and Grafana dashboard.

#### Scenario: Consumer lag is published

- **WHEN** the lag exporter is enabled and a consumer group lags behind on a topic
- **THEN** Prometheus has `kafka_consumergroup_lag` for that group and topic

#### Scenario: Group outside the white list is not published

- **WHEN** the lag exporter is enabled with a white list that does not match a lagging consumer group
- **THEN** Prometheus has no `kafka_consumergroup_lag` for that group

### Requirement: Lag alert

`KafkaLagAlert` SHALL fire when the highest consumer group lag in the namespace exceeds
`monitoring.thresholds.lagAlert` (default 100000). The rule SHALL be omitted when `monitoring.thresholds.lagAlert`
is `-1`. The rule is rendered whether or not the lag exporter is enabled, but its metric only exists when the
exporter is enabled, so without the exporter the alert can never fire.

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

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- `KafkaLagAlert` is rendered even when the lag exporter is disabled. Its metric does not exist then, so the rule
  is permanently inactive and gives no warning that lag is unmonitored. `docs/public/alerts.md` instead states
  that the alert requires the lag exporter.
- The two lag thresholds use `-1` to omit a rule, while the thresholds in `monitoring/alerts` use an empty value.
  The two conventions are not interchangeable.
