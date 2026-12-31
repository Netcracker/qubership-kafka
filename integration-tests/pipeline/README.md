# Kafka Integration Test Pipeline

## Overview

This directory contains Kafka-specific deployment scenarios and Helm values
templates consumed by the reusable Kafka workflow in
[qubership-test-pipelines](https://github.com/Netcracker/qubership-test-pipelines).

The pipeline defines how, when, and under which deployment conditions
Kafka integration tests are executed.

It also provides deployment context for OpenSpec-based test coverage analysis,
allowing developers and AI agents to determine whether existing pipeline
scenarios support the verification of new or modified features.

## Repository responsibilities

| Repository | Responsibility |
| --- | --- |
| `qubership-kafka` | Test scenarios, Kafka-specific Helm values templates, ZooKeeper migration configuration, integration tests and OpenSpec specifications |
| `qubership-test-pipelines` | Reusable workflows, shared actions, deployment scripts and common test infrastructure |

Kafka-specific configurations are versioned together with the service.

Common infrastructure templates, including the VictoriaMetrics installation
template, remain in `qubership-test-pipelines`.

## Directory structure

```text
integration-tests/
├── README.md
├── CONVENTIONS.md
├── robot/tests/
└── pipeline/
    ├── README.md
    ├── workflow-config/
    │   └── kafka.yaml
    └── templates/
        ├── kafka-service/
        └── zookeeper-service/
```

- `workflow-config/kafka.yaml` — unified Kafka scenario configuration.
- `templates/kafka-service/` — Kafka Core and Kafka Services Helm values
  templates for installation, upgrade, TLS, S3, monitoring, hardening
  and migration.
- `templates/zookeeper-service/` — ZooKeeper dependency configuration
  required for the Kafka migration scenario.

The ZooKeeper template is part of the Kafka migration scenario,
not a standalone ZooKeeper test pipeline.

## Pipeline execution flow

The caller workflows in `qubership-kafka` invoke the reusable Kafka
workflow from `qubership-test-pipelines`.

```mermaid
flowchart TD
    A[Kafka caller workflow] --> B[Reusable Kafka workflow]
    B --> C[Prepare]
    C --> D[Checkout service configuration]
    D --> E[Resolve configuration SHA]
    E --> F[Read workflow-config/kafka.yaml]
    F --> G[resolve_matrix]
    G --> H[Filter scenarios by scope]
    H --> I[Generate test matrix]
    I --> J[Kafka-Test-Cases]
    E --> K[Kafka-Migration - nightly only]
    J --> L[Checkout configuration by SHA]
    K --> M[Checkout configuration by SHA]
    L --> N[Create Kubernetes cluster]
    M --> O[Create Kubernetes cluster]
    N --> P[Install or upgrade Kafka]
    O --> Q[Execute migration sequence]
    P --> R[Verify deployment and integration tests]
    Q --> R
    R --> S[Collect diagnostics]
```

The reusable workflow:

1. Checks out the service repository using the requested service reference.
2. Resolves the exact configuration commit SHA.
3. Reads the service-local workflow configuration.
4. Filters matrix scenarios by the requested scope.
5. Resolves release versions and generates the test matrix.
6. Creates an isolated Kubernetes environment for each scenario job.
7. Deploys the required dependencies.
8. Installs, upgrades or migrates Kafka Core and Kafka Services.
9. Verifies deployment results and integration test execution.
10. Collects diagnostic artifacts and performs cleanup.

Installation and upgrade are performed within the same matrix job
when the scenario requires both operations.

The Kafka migration scenario is executed as a separate nightly job.

## Runner workspace

Repositories are checked out into separate directories within
`GITHUB_WORKSPACE`.

```text
GITHUB_WORKSPACE/
├── service-test-config/
│   └── integration-tests/pipeline/
│       ├── workflow-config/
│       │   └── kafka.yaml
│       └── templates/
│           ├── kafka-service/
│           └── zookeeper-service/
└── qubership-test-pipelines/
    ├── actions/
    ├── scripts/
    └── templates/
        └── monitoring/
            └── vm_without_tests.yml
```

The service configuration root is:

```text
service-test-config/integration-tests/pipeline/
```

The reusable workflow uses the following parameters to access
service-local files:

| Parameter | Purpose |
| --- | --- |
| `config-file` | Path to the unified workflow configuration passed to `resolve_matrix` |
| `template_root` | Root directory containing service-local templates |
| `path_to_template` | Relative path to a specific Helm values template |

For example:

```yaml
template_root: service-test-config/integration-tests/pipeline
path_to_template: templates/kafka-service/kafka_clean_sc_kraft.yml
```

The `prepare` job resolves the configuration SHA and passes it
to downstream jobs.

This ensures that matrix generation and deployment use the same
configuration revision, even if the service branch changes
during pipeline execution.

Helm chart checkouts are independent of the configuration checkout.
Deploying an earlier release must not replace the current test
configuration with an older revision.

Shared monitoring infrastructure uses the default template root
in `qubership-test-pipelines`.

Each runner job performs its own required checkouts.

## Workflow configuration

[workflow-config/kafka.yaml](workflow-config/kafka.yaml) is the
source of truth for Kafka pipeline scenarios.

It contains two top-level sections:

- `jobs` — matrix-based installation and upgrade scenarios.
- `migration` — configuration of the dedicated Kafka migration job.

### Configuration fields

| Field | Description |
| --- | --- |
| `name` | Scenario name displayed in GitHub Actions |
| `scopes` | Pipeline scopes in which the scenario is executed |
| `purpose: automation` | Generates a scenario using the latest published GitHub release |
| `sequence` | Deployment sequence, such as `install` or `upgrade` |
| `install` | Initial deployment configuration |
| `upgrade` | Upgrade deployment configuration |
| `version` | Service reference used for deployment |
| `kafka_template` | Helm values template for Kafka Core |
| `kafka_service_template` | Helm values template for Kafka Services |
| `artifact_name` | Identifier used for diagnostic artifacts |
| `tls` | Enables TLS prerequisites |
| `monitoring` | Enables deployment of shared monitoring infrastructure |
| `allure` | Enables Allure-related configuration |
| `install.s3` | Enables S3 bucket preparation and cleanup |

Template paths are relative to `integration-tests/pipeline/`.

### Version variables

| Variable | Description |
| --- | --- |
| `${service_branch}` | Service reference under test, such as a feature branch or `main` |
| `${release_version}` | Latest published GitHub release resolved for automation scenarios |

The latest published GitHub release is not necessarily an LTS,
N1 or N2 release.

The reusable workflow version, service configuration SHA,
Helm chart versions and Kafka engine versions are resolved independently.

### Scopes

Each matrix scenario declares a valid, non-empty `scopes` array.

| Scope | Caller workflow | Purpose |
| --- | --- | --- |
| `pr` | `run_tests.yaml` | Pull request and on-commit validation |
| `nightly` | `run_nightly_tests.yaml` | Scheduled integration testing |
| `hardening` | `run_hardening_tests.yaml` | Kubernetes and container hardening validation |

The `integration-kafka-build.yml` workflow provides additional
integration validation for patched builds.

A scenario can belong to multiple scopes without duplicating
its configuration.

Example:

```yaml
- name: Clean [${service_branch}] in non-TLS
  scopes: [pr, nightly]
  sequence: install
  install:
    version: ${service_branch}
    kafka_template: templates/kafka-service/kafka_clean_sc_kraft.yml
    kafka_service_template: templates/kafka-service/kafka_clean_sc_kraft.yml
    artifact_name: Clean_CURRENT_non-TLS
```

## Test scenarios

The current configuration contains seven matrix scenarios
and one dedicated migration scenario.

### Execution matrix

| Scenario name | PR | Nightly | Hardening |
| --- | --- | --- | --- |
| Clean [${release_version}]. Upgrade to [${service_branch}] | Yes | Yes | No |
| Clean [${service_branch}]. Update [${service_branch}] Diff Params in Kraft | Yes | Yes | No |
| Clean [${service_branch}] in non-TLS | Yes | Yes | No |
| Clean [${service_branch}] with Monitoring and Allure | No | Yes | No |
| Clean [${service_branch}] in TLS | Yes | Yes | No |
| Clean [${service_branch}] on S3 storage | Yes | Yes | No |
| Clean [${service_branch}] - Hardening Check | No | No | Yes |
| Kafka-Migration | No | Yes | No |

Regular matrix scenarios are executed for the configured Kafka
engine versions, normally Kafka 3 and Kafka 4.

### Default number of test jobs

| Scope | Matrix scenarios | Kafka versions | Migration jobs | Total |
| --- | --- | --- | --- | --- |
| PR | 5 | 2 | 0 | 10 |
| Nightly | 6 | 2 | 1 | 13 |
| Hardening | 1 | 2 | 0 | 2 |

Infrastructure jobs such as `prepare` and final status checks
are not included.

These numbers assume the default engine version matrix
and that test execution is not skipped.

### Scenario descriptions

| Scenario | Deployment sequence | Purpose |
| --- | --- | --- |
| Release to Current Upgrade | Install, Upgrade | Install the latest published Kafka release and upgrade to the service reference under test |
| Current Update Diff Params | Install, Upgrade | Update the current deployment with modified Kafka and Backup Daemon resource parameters |
| Clean non-TLS | Install | Validate clean Kafka and Kafka Services installation in KRaft mode without TLS |
| Monitoring and Allure | Install | Deploy Kafka with monitoring infrastructure, extended integration test selection and Allure reporting |
| Clean TLS | Install | Validate Kafka installation and operation with TLS enabled |
| Clean S3 | Install | Validate Kafka deployment with S3 backup storage |
| Hardening Check | Install, Security Scan | Validate deployment and perform Kubernetes hardening checks |
| Kafka-Migration | Install, Migrate, Upgrade | Validate migration from Kafka 3 ZooKeeper to Kafka 3 KRaft, followed by an upgrade to Kafka 4 |

### Scenario templates

| Scenario | Helm values templates |
| --- | --- |
| Release to Current Upgrade | `kafka_clean_sc_kraft.yml` |
| Current Update Diff Params | `kafka_clean_sc_kraft.yml`, `kafka_update_sc_kraft.yml` |
| Clean non-TLS | `kafka_clean_sc_kraft.yml` |
| Monitoring and Allure | `kafka_clean_sc_kraft_monitoring_allure.yml` |
| Clean TLS | `kafka_clean_sc_kraft_tls.yml` |
| Clean S3 | `kafka_clean_sc_kraft_s3.yml` |
| Hardening Check | `kafka_clean_sc_hardening.yml` |
| Kafka-Migration | `kafka_clean_migration.yml`, `kafka_clean_migration_kraft.yml`, `kafka_clean_kraft.yml`, `zookeeper_install_APP_k8s.yml` |

These scenarios define deployment coverage.

Deployment of a component does not imply that all of its
functional behavior is verified by integration tests.

## Kafka migration

The `migration` section configures the separate nightly
`Kafka-Migration` job.

```yaml
migration:
  zookeeper_template: templates/zookeeper-service/zookeeper_install_APP_k8s.yml
  kafka_install_template: templates/kafka-service/kafka_clean_migration.yml
  kafka_migrate_template: templates/kafka-service/kafka_clean_migration_kraft.yml
  kafka_upgrade_template: templates/kafka-service/kafka_clean_kraft.yml
  kafka3_image: qubership-docker-kafka-3
  kafka4_image: qubership-docker-kafka-4
```

The migration sequence is:

```mermaid
flowchart TD
    A[Install ZooKeeper] --> B[Install Kafka 3 in ZooKeeper mode]
    B --> C[Install Kafka Services]
    C --> D[Migrate Kafka 3 to KRaft]
    D --> E[Update Kafka Services]
    E --> F[Upgrade Kafka Core to Kafka 4]
    F --> G[Upgrade Kafka Services]
    G --> H[Verify deployment and collect diagnostics]
```

Unlike regular matrix scenarios, this job changes the Kafka
engine version during execution.

Kafka charts are deployed using the requested service reference.

The field names in the `migration` section are part of the
reusable workflow contract and must not be renamed without
updating that workflow.

## Integration test selection

Robot Framework integration tests are selected through the
`integrationTests.tags` parameter in Helm values templates.

Example:

```yaml
integrationTests:
  install: true
  waitForResult: true
  tags: kafka_crudORaclORbackup
```

The Kafka Services Helm chart passes the tag expression to
the integration test container through the `TAGS` environment
variable.

### Test selection by scenario

| Scenario | Robot Framework tag expression |
| --- | --- |
| Release to Current Upgrade | `kafka_crudORaclORbackup` |
| Current Update Diff Params | `kafka_crudORaclORbackup` |
| Clean non-TLS | `kafka_crudORaclORbackup` |
| Monitoring and Allure | `kafka` |
| Clean TLS | `kafka_crudORaclORbackup` |
| Clean S3 | `kafka_crudORaclORbackup` |
| Hardening Check | `kafka_crud` |
| Kafka-Migration | `kafka_crudORkafka_images` |

The Monitoring and Allure scenario uses a broader tag
expression and can select additional integration tests.

The effective test set depends on:

- The deployed integration test image.
- The selected tags.
- Enabled application components.
- Runtime environment variables.
- Test exclusion rules.
- Conditional skip logic.

Refer to the [integration test catalog](../README.md) for
the available test suites, tags and prerequisites.

Refer to [integration test conventions](../CONVENTIONS.md)
for test identification, OpenSpec links and test lifecycle rules.

## OpenSpec coverage analysis

The pipeline provides deployment and execution context for
the existing OpenSpec traceability model.

```text
OpenSpec scenario
    -> Integration test ID and spec tag
    -> Robot Framework test assertions
    -> Test selection tags
    -> Helm values template
    -> Pipeline scenario
    -> Pipeline scope and execution results
```

The OpenSpec specification and integration test implementation
remain the sources of truth for functional coverage.

The pipeline configuration answers the following questions:

- Is the required test selected by an existing scenario?
- Is the feature enabled in the deployment configuration?
- Are all required dependencies and prerequisites available?
- Is the feature verified for the required Kafka versions?
- Is the feature verified during installation, upgrade or migration?
- Does the verification run in PR, nightly or hardening pipelines?

A matching test tag alone does not establish coverage.

A test may be selected but excluded or skipped if its
runtime prerequisites are not satisfied.

When analyzing a new or modified OpenSpec feature, inspect
the existing test assertions and determine whether the current
pipeline scenarios provide the required execution conditions.

Static coverage analysis must be distinguished from successful
test execution confirmed by CI results.

### Pipeline test cases

Integration test cases marked with the `pipeline` tag describe
behavior expected to be verified by deployment pipelines rather
than Robot Framework assertions.

For these cases, verify that the documented deployment steps
and expected results are implemented in the reusable workflow.

The presence of a `pipeline` tag or a skipped Robot Framework
record does not establish automated coverage.

Examples of pipeline test traceability:

| Test ID | Pipeline scenario | Coverage notes |
| --- | --- | --- |
| KAFKA-TC-0050 | Release to Current Upgrade | Verify source release semantics |
| KAFKA-TC-0051 | Release to Current Upgrade | Explicit N1 release selection is not configured |
| KAFKA-TC-0052 | Release to Current Upgrade | Explicit N2 release selection is not configured |
| KAFKA-TC-0053 | Current Update Diff Params | Verify the documented parameter changes |
| KAFKA-TC-0054 | None | S3 release upgrade is not configured |
| KAFKA-TC-0056 | Kafka-Migration | Verify preservation of data created before migration |

These mappings describe scenario correspondence,
not confirmed functional coverage.

For stateful upgrade and migration requirements, successful
deployment and independent integration test executions before
and after the operation do not automatically prove data preservation.

## Current scenario boundaries

The current workflow configuration does not contain dedicated
scenarios for:

- Non-TLS to TLS migration.
- Release upgrade with S3 backup storage enabled.
- Explicit N1 and N2 release upgrades.
- DRD-specific TLS installation and upgrade.
- Dedicated MirrorMaker disaster recovery validation.
- Dedicated CruiseControl full functional validation.

Consider these boundaries when analyzing whether existing
pipeline scenarios support a new feature.

## Extending pipeline coverage

Before adding a scenario, review the relevant OpenSpec
requirements, existing integration tests and deployment
configurations.

Prefer reusing existing scenarios where possible.

| Identified coverage gap | Recommended change |
| --- | --- |
| Required test already executes in an applicable scenario | No pipeline changes required |
| Required test is not selected | Review test tags or template tag expressions |
| Feature is disabled or required parameters are missing | Extend an existing Helm values template |
| Feature requires a different deployment configuration | Add a template and, if necessary, a new scenario |
| Feature requires an additional installation or upgrade combination | Add a scenario to `workflow-config/kafka.yaml` |
| Required orchestration is not supported | Extend the reusable workflow or shared action |
| Required functional assertion is missing | Extend the integration test implementation |

### Adding a scenario

1. Identify the required deployment conditions.
2. Reuse an existing template or create a new one under `templates/`.
3. Add the scenario to `workflow-config/kafka.yaml`.
4. Define the appropriate `scopes` and deployment `sequence`.
5. Configure installation and upgrade versions where applicable.
6. Reference the required templates using relative paths.
7. Verify that the template selects the required integration tests.
8. Check runtime prerequisites and exclusion rules.
9. Run the relevant pipeline scope and inspect the execution results.
10. Update the scenario documentation.

The configuration must retain the existing flat structure.

Do not introduce additional configuration layers, inheritance
mechanisms, schema versions or unnecessary workflow inputs.

## Updating the reusable workflow version

The reusable workflow is pinned by commit SHA in the caller workflows:

- [run_tests.yaml](../../.github/workflows/run_tests.yaml)
- [run_nightly_tests.yaml](../../.github/workflows/run_nightly_tests.yaml)
- [run_hardening_tests.yaml](../../.github/workflows/run_hardening_tests.yaml)
- [integration-kafka-build.yml](../../.github/workflows/integration-kafka-build.yml)

Example:

```yaml
uses: Netcracker/qubership-test-pipelines/.github/workflows/kafka.yaml@<sha>
```

To update the Test Pipelines version:

1. Verify compatibility with the service-local configuration.
2. Update the pinned workflow SHA in all caller workflows.
3. Update `pipeline_branch` to the same SHA wherever this input
   is required and explicitly provided.
4. Verify PR, nightly, hardening and patched-build execution.
5. Retain the previous compatible SHA for rollback.

If rollback requires an earlier configuration contract,
restore the corresponding compatible service configuration as well.

Existing pipeline triggers and schedules must not be changed
as part of a workflow version update.

## Related documentation

### Kafka repository

- [Repository instructions for AI agents](../../AGENTS.md)
- [OpenSpec configuration](../../openspec/config.yaml)
- [OpenSpec specifications](../../openspec/specs/)
- [Integration test catalog](../README.md)
- [Integration test conventions](../CONVENTIONS.md)

### Test Pipelines repository

- [Reusable Kafka workflow](https://github.com/Netcracker/qubership-test-pipelines/blob/main/.github/workflows/kafka.yaml)
- [Resolve Matrix action](https://github.com/Netcracker/qubership-test-pipelines/tree/main/actions/shared/resolve_matrix)
- [Helm Deploy action](https://github.com/Netcracker/qubership-test-pipelines/tree/main/actions/shared/helm_deploy)
- [Install Monitoring action](https://github.com/Netcracker/qubership-test-pipelines/tree/main/actions/shared/install_monitoring)