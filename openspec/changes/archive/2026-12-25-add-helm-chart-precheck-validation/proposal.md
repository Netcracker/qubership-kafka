## Why

Helm chart changes are not validated at pull-request level. Nothing lints the charts, renders them with
realistic values, or validates the rendered manifests against Kubernetes schemas. Rendering defects therefore
reach review or deployment unnoticed.

Image builds were also defined by two repository-local workflows (`dev_build.yml` and `push.yml`), a matrix
script, and a separate `repository_dispatch` integration build. The same `dev_build.yml`/`push.yml` logic is
maintained in several Qubership repositories. It can be replaced by the shared `platform-ci-toolkit` reusable
workflow, which also runs the Helm pre-check.

## What Changes

- Add values profiles `values-minimal.yaml`, `values-max.yaml` and `values-saas.yaml` under
  `operator/charts/helm/kafka/value-profiles/` and `operator/charts/helm/kafka-service/value-profiles/`.
  `values-minimal.yaml` renders the minimum set of chart resources, with optional components disabled.
  `values-max.yaml` renders the maximum set, with every optional component enabled. `values-saas.yaml` renders
  the SaaS shape.
- Run a Helm pre-check on branch pushes, pull requests and manual dispatches: `helm lint` and `helm template` for
  both charts and every profile, validated with `kubeconform`. It runs as the `helm-precheck` job inside the
  reusable `prechecks` workflow, called from `build.yml` with
  `helm-template-extra-args: "--api-versions gateway.networking.k8s.io/v1 --api-versions networking.k8s.io/v1/Ingress --api-versions policy/v1/PodDisruptionBudget"`
  so that the HTTPRoute, Ingress and `policy/v1` PodDisruptionBudget templates render.
- Replace `dev_build.yml`, `push.yml` and `.github/scripts/matrix.sh` with a single `build.yml` that calls
  `Netcracker/platform-ci-toolkit/.github/workflows/docker-buildx.yml`, pinned to a full commit SHA. Component
  selection comes from `.github/dev-build-config.cfg`, which already used explicit repository-root contexts for
  both transfer-image components.
- Add a root `.actrc` so `act` runs the image build locally (AMD64 images, nothing published). This follows the
  `adapt-docker-workflow-for-act` skill, which adapts a repository's production Docker image workflow to run
  locally with `nektos/act` while preserving hosted CI and publishing behaviour.
- Update `run_tests.yaml` and `run_hardening_tests.yaml` to wait for `build.yml` instead of `dev_build.yml`.
- Gate `multiplatform_build` on that `prechecks` job (`needs: prechecks`), pinned to the same commit SHA as
  `docker-buildx.yml`, also passing `skill-paths: agent-packages/troubleshoot-kafka/.apm/skills` so the
  repository's skill files are validated. The image build does not start until `prechecks` succeeds.
- Extend the build's `concurrency` group so a push to any branch other than `main` cancels its own previous
  in-progress build, the same way a pull request already does. Pushes to `main`, releases and manual dispatches
  keep their own unique group and are never cancelled by another run.
- Add Helm lint and render instructions to `AGENTS.md`, covering both charts.
- Fix duplicate keys in rendered output:
  - `operator/charts/helm/kafka/templates/cr.yaml` and `operator/charts/helm/kafka-service/templates/cr.yaml`
    build `defaultLabels` as a map and set `app.kubernetes.io/managed-by` on that map, instead of including
    `defaultLabels` as text and appending the same key again.
  - `operator/charts/helm/kafka-service/templates/backup-daemon/backup-daemon-deployment.yaml` merges the global
    pod security context, `backupDaemon.securityContext` and `fsGroup` from `INFRA_KAFKA_FS_GROUP` into one map
    before rendering it, instead of concatenating them as text.

  Resolved values do not change: the same keys win as before.

**BREAKING:** No.

- Both charts' APIs, CRDs, default values, values schemas and deployment parameters are unchanged.
- Rendered manifests differ only by the removal of duplicate keys.
- Image names, tags, Dockerfiles, contexts and platforms are preserved.
- Behaviour that changes in CI: the pre-check now runs for branch pushes, pull requests and manual dispatches, `dev_build.yml` is no longer a
  workflow that other automation can reference. `run_tests.yaml` and `run_hardening_tests.yaml` were the
  in-repository references and are updated. The separate `repository_dispatch` integration build
  (`integration-kafka-build.yml`) is unaffected. The build also waits on a `prechecks` job before any image builds,
  and pushing again to the same non-main branch cancels the previous build for that branch.

## Capabilities

### New Capabilities

- `ci/chart-validation`: lint, multi-profile rendering and manifest schema validation of both Helm charts,
  plus the guarantee that rendered labels and pod `securityContext` blocks contain no duplicate keys.
- `ci/ci-image-build`: image build and publish workflow based on the shared reusable workflow, gated on a shared
  `prechecks` job, with local execution through `act` and concurrency control that cancels a stale PR or
  feature-branch build.

### Modified Capabilities

None.

## Impact

- `operator/charts/helm/kafka/templates/cr.yaml`,
  `operator/charts/helm/kafka-service/templates/cr.yaml`,
  `operator/charts/helm/kafka-service/templates/backup-daemon/backup-daemon-deployment.yaml`.
- `operator/charts/helm/kafka/value-profiles/*.yaml` and
  `operator/charts/helm/kafka-service/value-profiles/*.yaml` (new).
- `.github/workflows/build.yml` and `.actrc` (new), `dev_build.yml`, `push.yml` and `matrix.sh` (removed),
  `run_tests.yaml` and `run_hardening_tests.yaml` (updated).
- `AGENTS.md`.
- Other templates use the same `with .Values.<component>.securityContext` pattern. They are not changed because
  their defaults are empty, so they render no duplicates today.
