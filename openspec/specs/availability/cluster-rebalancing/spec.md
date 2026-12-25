# Spec

## Purpose

Brokers drift apart in disk, network and CPU load as topics are added and removed, and rebalancing a cluster by
hand with `kafka-partitions.sh` does not take load into account. When `cruiseControl.install` is `true`, the
`kafka-service` chart deploys Cruise Control to balance the cluster against load goals, add and remove brokers,
and optionally heal broker failures.

## Requirements

### Requirement: Cruise Control deployment

With `cruiseControl.install: true`, the `kafka-service` chart SHALL deploy Cruise Control connected to the Kafka
cluster with the same client authentication and TLS settings as the other services. Entries of
`cruiseControl.config` SHALL be added to the Cruise Control properties under their given names. Installing
without `global.secrets.cruiseControl.adminUsername` and `adminPassword` SHALL fail at render time.

#### Scenario: Cruise Control is not installed by default

- **WHEN** the `kafka-service` chart is installed with default values
- **THEN** no Cruise Control deployment exists

#### Scenario: Missing admin credentials fail the install

- **WHEN** `cruiseControl.install` is `true` and the Cruise Control admin credentials are empty
- **THEN** Helm rendering fails with `Admin credentials for Cruise Control UI must be specified`

### Requirement: Authenticated REST API and UI

The Cruise Control REST API on port 9090 SHALL require basic authentication with the configured admin
credentials, and the Cruise Control UI SHALL be served when `cruiseControl.ui.enabled` is `true` (default).

#### Scenario: Request without credentials is rejected

- **WHEN** a client calls a Cruise Control REST endpoint without credentials
- **THEN** the request is rejected with HTTP 401

#### Scenario: Request with wrong credentials is rejected

- **WHEN** a client calls a Cruise Control REST endpoint with a username or password that does not match the
  configured admin credentials
- **THEN** the request is rejected with HTTP 401

### Requirement: Broker metrics reporter

For a managed Kafka cluster, Cruise Control SHALL take its broker and partition metric samples from the metrics
reporter topic named by `cruiseControl.config` `metric.reporter.topic` (default `__CruiseControlMetrics`), which it
creates on start. The brokers SHALL publish into that topic only while `kafka.ccMetricReporterEnabled` is `true`;
the parameter is `false` by default and belongs to the `kafka` chart, while Cruise Control is installed by the
`kafka-service` chart. With the reporter disabled the topic stays empty, so Cruise Control collects no valid metric
window and can neither rebalance (see `Rebalancing through the REST API`) nor self-heal, however long it runs.

#### Scenario: Enabled reporter lets Cruise Control collect metric windows

- **WHEN** Cruise Control is installed against a managed Kafka whose brokers run with
  `kafka.ccMetricReporterEnabled: true`
- **THEN** the brokers publish to the metrics reporter topic and `GET /kafkacruisecontrol/state` reports valid
  metric windows once enough have been collected

#### Scenario: Rebalancing stays impossible without the reporter

- **WHEN** Cruise Control is installed against a managed Kafka whose brokers run with
  `kafka.ccMetricReporterEnabled: false`
- **THEN** the metrics reporter topic stays empty, `GET /kafkacruisecontrol/state` keeps reporting no valid metric
  window, and every rebalance request is refused

### Requirement: Rebalancing through the REST API

Cruise Control SHALL execute a rebalance requested through `POST /kafkacruisecontrol/rebalance?dryrun=false`
once it has collected enough metric windows to build a proposal, and SHALL refuse the request with an error
response while it has not. Whether enough windows have been collected SHALL be readable from
`GET /kafkacruisecontrol/state`. For a managed Kafka the windows depend on the broker metrics reporter, so
`kafka.ccMetricReporterEnabled` must be `true` (see `Broker metrics reporter`).

#### Scenario: Rebalance before enough metrics are collected is refused

- **WHEN** an authenticated client requests a rebalance while `GET /kafkacruisecontrol/state` reports that no
  valid metric window has been collected
- **THEN** the request is refused with an error response and no partition is moved

#### Scenario: Rebalance moves partitions

- **WHEN** an authenticated client calls `POST /kafkacruisecontrol/rebalance?dryrun=false` while
  `GET /kafkacruisecontrol/state` reports at least one valid metric window
- **THEN** Cruise Control accepts the request, and when the execution has finished
  `GET /kafkacruisecontrol/state` reports no goal violation

### Requirement: Self-healing

Self-healing SHALL be disabled by default (`self.healing.enabled: false`). When `cruiseControl.config` sets
`self.healing.enabled: "true"`, Cruise Control SHALL move all partitions off a broker that has been failed for
longer than `broker.failure.self.healing.threshold.ms`.

#### Scenario: Failed broker is drained with self-healing enabled

- **WHEN** self-healing is enabled and a broker stays unavailable past the self-healing threshold
- **THEN** its partitions are reassigned to the remaining brokers and their replication factor is restored

#### Scenario: Failed broker is not drained by default

- **WHEN** Cruise Control is installed without `self.healing.enabled` in `cruiseControl.config` and a broker
  stays unavailable past the self-healing threshold
- **THEN** its partitions are not reassigned

### Requirement: Metrics from Prometheus for external Kafka

When `global.externalKafka.enabled` is `true`, Cruise Control SHALL collect broker metrics from the Prometheus
endpoint in `cruiseControl.prometheusServerEndpoint` instead of the metrics reporter topic, because an external
Kafka does not run the reporter (see `connectivity/external-kafka`) and `kafka.ccMetricReporterEnabled` does not
apply to it.

#### Scenario: External Kafka uses the Prometheus sampler

- **WHEN** `global.externalKafka.enabled` is `true` and `cruiseControl.prometheusServerEndpoint` is set
- **THEN** the Cruise Control properties contain the Prometheus metric sampler and `prometheus.server.endpoint`
  with that value

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- Cruise Control is useless against a managed Kafka unless `kafka.ccMetricReporterEnabled` is `true`, yet it is
  `false` by default, lives in the other chart, and nothing enables it, validates it or warns about it when
  `cruiseControl.install` is `true`. The symptom is only visible as permanently missing metric windows in
  `GET /kafkacruisecontrol/state`, and `docs/public/cruise-control.md` does not mention the dependency.
- The Cruise Control container does not meet one of the container-level controls of `security/hardening`
  (reported as `CH4` by the platform hardening check) and is excluded from that check.
