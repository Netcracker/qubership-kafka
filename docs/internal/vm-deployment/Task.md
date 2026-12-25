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

This repository owns the product and the reusable VM installer. Relevant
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

## Implementation status as of 2026-12-25

The [VM installer](../../../vm/README.md) implements component placement,
storage configuration, cluster checks and rolling upgrades. It includes
a Docker dev-kit, unit tests, Robot Framework smoke tests, a Grafana
dashboard and GitHub CI configuration. See [Architecture.md](Architecture.md)
for the diagrams and deployment flow.

Place the local `values.yaml` and OpenSSH private key named `key` in
`vm/dev-kit/`. Both files are excluded from Git. Choose one operation per run.

```bash
cd vm/dev-kit
./deploy.sh install
./deploy.sh verify
./deploy.sh upgrade
./deploy.sh services
./deploy.sh smoke
```

## Test environment

The lab has three Kafka brokers. The second VM also runs AKHQ and Monitoring.
Tests covered the Windows dev-kit, client connectivity, broker recovery,
a rolling restart with the same Kafka version, AKHQ and monitoring metrics.

## Remaining work

- Review the implementation and simplify it where appropriate.
- Test rolling upgrades between compatible Kafka versions.
- Validate independent component placement on five live VMs.
- Test GSF installation, pipeline upgrades and image propagation end to end.
- Review failure handling and production readiness. Update the runbooks
  with the results.
