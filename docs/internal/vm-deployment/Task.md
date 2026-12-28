# Kafka Service — Non-Kubernetes Deployment on Virtual Machines

## Background

Kafka Service currently uses Helm charts and a Kubernetes Operator for
deployment on Kubernetes and OpenShift. Add support for virtual machines,
including installation, configuration, upgrades, monitoring and delivery
through the existing corporate CI/CD and GitOps infrastructure.

**Maximize reuse of Docker images, application logic, configuration and
monitoring across Kubernetes and VM deployments.**

## Repositories

### [qubership-kafka](https://github.com/Netcracker/qubership-kafka) — Open Source

This repository owns the product and its VM bundle. Relevant
directories include the following.

| Directory | Responsibility |
| --- | --- |
| `operator/charts/helm/` | Existing deployment parameters and defaults |
| `operator/controllers/provider/` | Component configuration and resource generation |
| `docker-kafka/` | Kafka images, startup scripts and health checks |
| `docker-akhq/` | AKHQ image |
| `monitoring/` | Monitoring implementation and Grafana dashboards |
| `.github/workflows/` | Image builds and release automation |

## Requirements

### VM deployment

- Use Ansible to orchestrate Docker Compose over SSH.
- Run Kafka 4 in KRaft mode, AKHQ and Monitoring using existing images.
- Keep `values.yaml` consistent with Helm parameters. Support independent
  component placement and pre-mounted data directories per broker.
- Provide idempotent installation, health checks, rolling upgrades and
  recovery procedures.
- Provide a Docker dev-kit that works from Git Bash on Windows without
  local Python or Ansible.
- Support external Prometheus and Grafana with a VM dashboard.
- Document client connectivity and infrastructure requirements.

Keep authentication enabled. Vault and TLS are outside the initial PoC scope.

## Implementation status as of 2026-12-28

[vm](../../../vm/README.md) installs Kafka, AKHQ and Monitoring by itself, from an
archive or as a Docker image. The pipeline in the separate repository
`vm-installer` runs the same image for a site and also serves other products. See
[Architecture](Architecture.md) and [Operations](operations.md).

## Remaining work

- Run the pipeline end to end: gear installation, release from GitHub to a VM.
- Test an update between two different Kafka versions.
- Validate separate placement on five live VMs.
- Qualify a combined broker and controller role for production load.
