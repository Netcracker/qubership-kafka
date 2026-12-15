# Spec Delta

## Purpose

Diagnosing a Kafka problem means correlating broker, JVM, disk and network metrics, which is impractical from raw
Prometheus queries. The `kafka-service` chart therefore ships Grafana dashboards for Kafka, its topics, consumer
lag and Mirror Maker.

## ADDED Requirements

### Requirement: Dashboard installation

When monitoring is installed, `global.installDashboard` is `true` and `monitoring.installGrafanaDashboard` is not
`false`, the chart SHALL install the Kafka Monitoring and Kafka Topics dashboards. It SHALL install the Kafka
Exporter dashboard when the lag exporter is enabled, and the Kafka Mirror Maker dashboard when Mirror Maker
monitoring is installed and `mirrorMakerMonitoring.installDashboard` is not `false`.

#### Scenario: Lag dashboard only with the lag exporter

- **WHEN** the chart is rendered with dashboards on and `monitoring.lagExporter.enabled: false`
- **THEN** the Kafka Monitoring and Kafka Topics dashboards are rendered and the Kafka Exporter dashboard is not

#### Scenario: Mirror Maker dashboard only with Mirror Maker monitoring

- **WHEN** the chart is rendered with dashboards on and without Mirror Maker monitoring
- **THEN** the Kafka Mirror Maker dashboard is not rendered

#### Scenario: No dashboards when disabled

- **WHEN** the chart is rendered with `global.installDashboard: false`
- **THEN** no Grafana dashboard is rendered

### Requirement: Kafka Monitoring dashboard

The Kafka Monitoring dashboard SHALL show, for a selected namespace, the cluster health, broker JVM, memory, CPU,
disk and network usage, in-sync replica metrics, message rates and threads. Its cluster health panel SHALL show the
cluster as degraded while some brokers are down and as down while all are down.

#### Scenario: Dashboard shows broker failures

- **WHEN** one broker is stopped, then all brokers, then all are started again
- **THEN** the dashboard shows the cluster as degraded, then down, then up, and every panel renders without a
  datasource or query error

### Requirement: Kafka Exporter dashboard

The Kafka Exporter dashboard SHALL show, for a selected namespace, consumer group lag in offsets and estimated lag
in seconds, produce and consume rates, and the same throughput and lag broken down by partition, from the consumer
group lag metrics of `monitoring/metrics`.

#### Scenario: Dashboard shows consumer group lag

- **WHEN** the lag exporter is enabled and a consumer group lags behind on a topic
- **THEN** the dashboard shows that group's offset lag and estimated lag seconds, and every panel renders without a
  datasource or query error
