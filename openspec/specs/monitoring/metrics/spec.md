# Spec

## Purpose

Kafka's own JMX metrics describe single brokers but say nothing about the state of the cluster as a whole, nor about
consumers falling behind, which is what alerts and dashboards need. Kafka therefore exposes broker JMX metrics, the
Kafka monitoring agent collects cluster-level metrics and the lag exporter publishes consumer group lag. Prometheus
scrapes all of them through service monitors.

## Requirements

### Requirement: Monitoring agent

With `monitoring.install: true` (default), the chart SHALL deploy `<global.name>-monitoring`, which collects cluster
metrics every `monitoring.dataCollectionInterval` (default `10s`) and publishes them to Prometheus, including
`kafka_cluster_status` for the state of the cluster and `kafka_cluster_unclean_election_topics` for topics with
unclean leader election enabled.

#### Scenario: Topic with unclean leader election is reported

- **WHEN** a topic is created with `unclean.leader.election.enable=true`
- **THEN** `kafka_cluster_unclean_election_topics` for the namespace lists that topic

#### Scenario: Cluster status is published

- **WHEN** Kafka and monitoring are deployed and all brokers are ready
- **THEN** Prometheus has `kafka_cluster_status` for the namespace reporting the cluster as up

### Requirement: Broker JMX metrics

Each Kafka broker SHALL expose its JMX metrics in Prometheus format. When monitoring is installed,
`monitoring.serviceMonitorEnabled` is `true` (default) and Kafka is not external, the chart SHALL create a service
monitor that scrapes them every `monitoring.serviceMonitor.jmxScrapeInterval` (default `60s`).

#### Scenario: Broker JMX metrics reach Prometheus

- **WHEN** Kafka and monitoring are deployed
- **THEN** Prometheus has broker metrics such as `kafka_server_ReplicaManager_Count_total` labelled with the Kafka
  namespace

### Requirement: Consumer group lag metrics

With `monitoring.lagExporter.enabled: true` (default `false`), the chart SHALL run the lag exporter in the monitoring
deployment and publish consumer group lag and partition offsets for the topics and consumer groups matching the
configured white and black lists, so that a consumer falling behind is visible even though broker metrics alone do
not show it.

#### Scenario: Consumer lag is published

- **WHEN** the lag exporter is enabled and a consumer group lags behind on a topic
- **THEN** Prometheus has `kafka_consumergroup_lag` for that group and topic

#### Scenario: Group outside the white list is not published

- **WHEN** the lag exporter is enabled with a white list that does not match a lagging consumer group
- **THEN** Prometheus has no `kafka_consumergroup_lag` for that group

### Requirement: Service monitors

When monitoring is installed and `monitoring.serviceMonitorEnabled` is `true`, the chart SHALL create service
monitors for the monitoring agent (cluster state scraped every `60s` by default), the broker JMX metrics, the lag
exporter when enabled, and Mirror Maker monitoring when installed. With `monitoring.serviceMonitorEnabled: false`,
no service monitor SHALL be created.

#### Scenario: Service monitors can be disabled

- **WHEN** the chart is rendered with `monitoring.serviceMonitorEnabled: false`
- **THEN** no `ServiceMonitor` resource is rendered
