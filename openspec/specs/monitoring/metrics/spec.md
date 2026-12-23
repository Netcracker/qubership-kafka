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

### Requirement: Backup daemon health metrics

When the backup daemon and monitoring are both installed (`backupDaemon.install: true` and `monitoring.install: true`),
the chart SHALL create a service monitor that scrapes the backup daemon's `/health/prometheus` endpoint every `30s`,
over HTTPS when both `global.tls.enabled` and `backupDaemon.tls.enabled` are `true`. The endpoint SHALL report the
backup daemon's health, so that Prometheus and the Backup Daemon dashboard show it as down while the backup daemon
has no running pod and as up again once a pod runs. This service monitor does not depend on
`monitoring.serviceMonitorEnabled`.

#### Scenario: Backup daemon health follows its pod

- **WHEN** the backup daemon is scaled to 0 replicas and then scaled back up
- **THEN** its health is reported as down while it has no running pod and as up once a pod runs again

#### Scenario: No backup daemon service monitor without monitoring

- **WHEN** the chart is rendered with `backupDaemon.install: true` and `monitoring.install: false`
- **THEN** no backup daemon `ServiceMonitor` is rendered

### Requirement: Service monitors

When monitoring is installed and `monitoring.serviceMonitorEnabled` is `true`, the chart SHALL create service
monitors for the monitoring agent (cluster state scraped every `60s` by default), the broker JMX metrics, the lag
exporter when enabled, and Mirror Maker monitoring when installed. With `monitoring.serviceMonitorEnabled: false`,
none of these service monitors SHALL be created. The backup daemon service monitor is described under
Backup daemon health metrics.

#### Scenario: Service monitors can be disabled

- **WHEN** the chart is rendered with `monitoring.serviceMonitorEnabled: false`
- **THEN** no `ServiceMonitor` resource is rendered
