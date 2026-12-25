# ci/chart-validation Specification

## Purpose
Defines how both Helm charts are linted, rendered with their values profiles and validated against Kubernetes
schemas, so that rendering defects are caught before review or deployment.

## Requirements

### Requirement: Values Profiles

Each of `operator/charts/helm/kafka` and `operator/charts/helm/kafka-service` SHALL provide values profiles in
its `value-profiles/` folder: `values-minimal.yaml`, `values-max.yaml` and `values-saas.yaml`. Each profile
SHALL render with `helm template` without errors.

`values-minimal.yaml` SHALL render the minimum set of chart resources: only the components the chart needs to
run, with every optional component disabled. `values-max.yaml` SHALL render the maximum set of chart resources:
every optional component the chart supports, enabled together. The minimal render SHALL be a subset of the max
render in resource kinds.

#### Scenario: Minimal profile renders the minimum

- **WHEN** `helm template` is run with either chart's `values-minimal.yaml`
- **THEN** the output contains only the required resources and none of the optional components

#### Scenario: Max profile renders the maximum

- **WHEN** `helm template` is run with either chart's `values-max.yaml`
- **THEN** the output contains the resources of every optional component, including those absent from the
  minimal render

#### Scenario: Every profile renders

- **WHEN** `helm template` is run for each file in either chart's `value-profiles/`
- **THEN** each run exits with status 0

### Requirement: Pre-check on Build

The build workflow SHALL run a Helm pre-check on every chart for branch pushes, pull requests and manual
dispatches. Releases, tag pushes and ref deletions SHALL skip it. The pre-check SHALL run `helm lint`, render each
chart with every profile in its `value-profiles/`, and validate the rendered manifests with `kubeconform`. A
failure of any step, in either chart, SHALL fail the build.

#### Scenario: Invalid manifest fails the build

- **WHEN** a template in either chart renders a manifest that does not match its Kubernetes schema
- **THEN** the pre-check fails and the build is reported as failed

#### Scenario: Gateway and Ingress templates render

- **WHEN** the pre-check renders either chart
- **THEN** the API versions `gateway.networking.k8s.io/v1` and `networking.k8s.io/v1/Ingress` are available, so
  HTTPRoute and Ingress templates are rendered and validated

#### Scenario: PodDisruptionBudget renders as policy/v1

- **WHEN** the pre-check renders a profile that enables the PodDisruptionBudget
- **THEN** it renders with `apiVersion: policy/v1` and is validated

### Requirement: Local Chart Checks

`AGENTS.md` SHALL require running `act` from the repository root before a chart change is reported as done. The
local run SHALL execute the `prechecks` job of `build.yml`, which the image build depends on, so charts are
checked locally the same way as in CI.

#### Scenario: Local check matches CI

- **WHEN** a contributor runs `act` from the repository root with Docker available
- **THEN** the Helm pre-check lints, renders and validates both charts before any image is built, and a failed
  check makes `act` exit with a non-zero status

### Requirement: No Duplicate Keys in Rendered Output

The operator CR rendered by `kafka` and by `kafka-service` SHALL contain each label key at most once. The pod
`securityContext` rendered for the `kafka-service` backup-daemon deployment SHALL contain each key at most once.
Where a template sets `app.kubernetes.io/managed-by` in addition to the chart's default labels, or merges a
component `securityContext` value into the global pod security context, the more specific value SHALL win.

#### Scenario: CR managed-by label

- **WHEN** either chart's `cr.yaml` is rendered
- **THEN** `app.kubernetes.io/managed-by` appears once, with value `operator`

#### Scenario: Backup-daemon security context

- **WHEN** the `kafka-service` backup-daemon deployment is rendered with a component `securityContext` value
  that overlaps the global pod security context
- **THEN** the overlapping key appears once, with the component's value

#### Scenario: Backup-daemon fsGroup from the platform

- **WHEN** `INFRA_KAFKA_FS_GROUP` is set, `global.cloudIntegrationEnabled` is true and the component
  `securityContext` also sets `fsGroup`
- **THEN** `fsGroup` appears once, with the value of `INFRA_KAFKA_FS_GROUP`

#### Scenario: Output is unchanged apart from duplicates

- **WHEN** either chart is rendered with any profile before and after the change
- **THEN** every resolved label and security-context value is the same, and only repeated keys are removed
