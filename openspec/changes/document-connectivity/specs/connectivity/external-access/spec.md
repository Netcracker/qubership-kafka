# Spec Delta

## Purpose

Kafka clients discover brokers from the addresses the brokers advertise, so a client outside Kubernetes can only
work if every broker advertises an address that is reachable from outside. Each broker therefore advertises one
externally reachable address on the external listener (container port 9094).

## ADDED Requirements

### Requirement: External listener addresses

When `kafka.externalHostNames` is set, broker N SHALL advertise the N-th host name with the N-th port of
`kafka.externalPorts`, or with port 9094 when `externalPorts` is empty.

#### Scenario: Client connects through external addresses

- **WHEN** Kafka is deployed with one external host name and port per broker, routed to the brokers
- **THEN** a client outside the cluster bootstraps from those addresses and can produce and consume

#### Scenario: Default external port is used

- **WHEN** Kafka is deployed with one external host name per broker and `kafka.externalPorts` empty
- **THEN** each broker advertises its host name with port 9094

### Requirement: External access configuration validation

The operator SHALL reject the configuration, without applying it, when the number of entries in
`kafka.externalHostNames` differs from the broker count, or when `kafka.externalPorts` is not empty and its number
of entries differs from the broker count.

#### Scenario: Host name count must match brokers

- **WHEN** `kafka.externalHostNames` has fewer entries than there are brokers
- **THEN** the operator does not apply the configuration and reports that the counts must be equal

#### Scenario: Port count must match brokers

- **WHEN** `kafka.externalPorts` is set with fewer entries than there are brokers
- **THEN** the operator does not apply the configuration and reports that the counts must be equal

### Requirement: Generated NodePort services

With `kafka.createExternalServices: true` (default `false`) and `kafka.externalPorts` set, the `kafka` chart SHALL
create a NodePort service `external-<name>-<N>` for each broker N, with node port the N-th external port, routing
to that broker's port 9094 and publishing not-ready addresses. `kafka.externalTrafficPolicy` (default `Cluster`)
SHALL set the services' traffic policy. No service SHALL be created for an external Kafka (see
`connectivity/external-kafka`).

#### Scenario: One NodePort service per broker

- **WHEN** the chart is rendered with `createExternalServices: true` and three external ports
- **THEN** three NodePort services are rendered, each selecting one broker with its own node port

#### Scenario: No services without external ports

- **WHEN** the chart is rendered with `createExternalServices: true` and `kafka.externalPorts` empty
- **THEN** no NodePort service is rendered
