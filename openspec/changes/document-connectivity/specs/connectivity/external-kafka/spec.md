# Spec Delta

## Purpose

Teams that buy Kafka as a managed service (Amazon MSK, Aiven) still need the tooling around it — UI, monitoring,
backup, replication, rebalancing. The `kafka-service` chart can therefore deploy the supplementary services (AKHQ,
monitoring, backup daemon, Mirror Maker, Cruise Control) for a Kafka it does not manage. Streaming data from a
Kafka that is managed here to a Kafka outside the installation is a different case, specified in
`replication/mirror-maker`.

## ADDED Requirements

### Requirement: External Kafka connection

With `global.externalKafka.enabled: true`, the supplementary services SHALL connect to
`global.externalKafka.bootstrapServers` instead of the operator-managed Kafka, and the `kafka` chart SHALL NOT
create a `Kafka` resource (see `lifecycle/installation`). When `username` and `password` are set, the services
SHALL authenticate with `saslMechanism`; when `enableSsl` is `true`, they SHALL use TLS and trust the certificates
in `sslSecretName`.

#### Scenario: Supplementary services work with an external Kafka

- **WHEN** `kafka-service` is deployed with `global.externalKafka` pointing to a reachable Kafka with SASL
  credentials
- **THEN** AKHQ lists the external cluster's topics and the monitoring agent publishes `kafka_cluster_status` for
  that cluster

#### Scenario: Wrong credentials leave the services not ready

- **WHEN** `global.externalKafka` names a reachable Kafka with a wrong password
- **THEN** the monitoring agent does not publish `kafka_cluster_status` as up and the failure is visible in its
  container log

### Requirement: Features limited for external Kafka

For an external Kafka, the chart SHALL NOT create the broker JMX service monitor; broker metrics SHALL come from
scrape targets the user adds to Prometheus.

#### Scenario: No broker JMX service monitor for external Kafka

- **WHEN** the chart is rendered with `global.externalKafka.enabled: true`
- **THEN** no JMX exporter `ServiceMonitor` is rendered
