## 1. Helm chart validation

- [x] 1.1 Add `value-profiles/values-minimal.yaml`, `values-max.yaml` and `values-saas.yaml` for both `kafka`
      and `kafka-service`
- [x] 1.2 Add the Helm lint and per-profile render commands for both charts to `AGENTS.md`
- [x] 1.3 Run the Helm pre-check (lint, per-profile render, `kubeconform`) for both charts as part of the build

> Covers: Values Profiles, Pre-check on Build, Local Chart Checks

---

## 2. Rendered output

- [x] 2.1 Rewrite `kafka/templates/cr.yaml` to set `app.kubernetes.io/managed-by` on the `defaultLabels` map
      instead of appending a literal line
- [x] 2.2 Rewrite `kafka-service/templates/cr.yaml` the same way
- [x] 2.3 Merge the global pod security context and `backupDaemon.securityContext` into one map in
      `backup-daemon-deployment.yaml`
- [x] 2.4 Render all profiles of both charts before and after the change and confirm the output differs only
      by removed duplicate keys

> Covers: No Duplicate Keys in Rendered Output

---

## 3. Image build workflow

- [x] 3.1 Add `build.yml` calling the pinned `docker-buildx.yml` with `config-path` and dispatch inputs
- [x] 3.2 Pin the toolkit workflow to a full commit SHA
- [x] 3.3 Remove `dev_build.yml`, `push.yml` and `.github/scripts/matrix.sh`
- [x] 3.4 Point `run_tests.yaml` and `run_hardening_tests.yaml` at `build.yml`
- [x] 3.5 Add the root `.actrc`
- [x] 3.6 Run `act --list` and one local image build, and check the image with `docker image inspect`
- [x] 3.7 Add a `prechecks` job calling the pinned `prechecks.yml` with `skill-paths: agent-packages/troubleshoot-kafka/.apm/skills` and `helm-template-extra-args`, and make `multiplatform_build` depend on it via `needs`
- [x] 3.8 Bump the `docker-buildx.yml` pin to the same commit as `prechecks.yml`
- [x] 3.9 Extend the `concurrency` group and `cancel-in-progress` so a repeated push to the same non-main branch cancels its own previous build

> Covers: Shared Build Workflow, Component Configuration, Manual Dispatch Inputs, Dependent Workflows, Local
> Build with act

---

## 4. Verification

- [x] 4.1 `helm lint` and `helm template` succeed for every profile of both charts
- [x] 4.2 The pre-check passes in CI for the pull request
- [x] 4.3 The `prechecks` job and the image build pass in CI with the new pin
