# Spec Delta

## Purpose

Clusters that enforce the Kubernetes restricted Pod Security Standard reject workloads that ask for more privilege
than they need, so every pod this product installs has to run inside those limits or it cannot be deployed at all.

## ADDED Requirements

### Requirement: Restricted security context

Every pod installed by the `kafka` and `kafka-service` charts SHALL run with `runAsNonRoot: true` and seccomp
profile `RuntimeDefault`, and every container of those pods SHALL run with `allowPrivilegeEscalation: false`,
`readOnlyRootFilesystem: true` and all Linux capabilities dropped.

#### Scenario: Deployed containers pass the hardening check

- **WHEN** the container hardening check is run against all pods labelled as part of `kafka` or `kafka-services`
- **THEN** every container passes, except the Cruise Control container recorded under Known Issues

#### Scenario: Containers work with a read-only root file system

- **WHEN** Kafka and the supplementary services are running
- **THEN** each pod is ready and writes only to mounted volumes

### Requirement: Platform user and group

On plain Kubernetes (`PAAS_PLATFORM: KUBERNETES`) pods SHALL run as user and group 1000. On OpenShift the user and
group SHALL be left to the platform's assigned range.

#### Scenario: Kubernetes pods run as 1000

- **WHEN** the charts are rendered with `PAAS_PLATFORM: KUBERNETES`
- **THEN** every pod security context has `runAsUser: 1000` and `fsGroup: 1000`

### Requirement: Additional security context values

Values in `global.securityContext` and in a component's own `securityContext` SHALL be added to that component's
pod security context, so that a platform can require extra settings without a chart change.

#### Scenario: Extra values reach the pod security context

- **WHEN** the charts are rendered with a value in `global.securityContext` and another in a component's
  `securityContext`
- **THEN** that component's pod security context contains both

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The Cruise Control container does not satisfy one of the container-level controls of `Restricted security
  context` (reported as `CH4` by the platform hardening check) and is excluded from that check. Until it is fixed,
  an installation with `cruiseControl.install: true` does not fully meet the restricted Pod Security Standard.
