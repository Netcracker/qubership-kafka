# Design: Helm chart pre-check and shared image build

## Context

The charts `operator/charts/helm/kafka` and `operator/charts/helm/kafka-service` are rendered from Go
templates. Helm treats helper output as text, so a helper that emits `defaultLabels` and a template that
appends one of the same keys afterward produce a map with duplicate keys. The same happens when a global pod
security-context helper and a component's `securityContext` value are concatenated as text and share a key.
Helm does not report it. Kubernetes keeps the last value. `kubeconform` parses the output strictly and fails
with `key "..." already set in map`.

Image builds were split between `dev_build.yml` (selective builds for pushes and pull requests, with a release
trigger) and `push.yml` (its own release and dispatch triggers, a static 15-component matrix) with a
`matrix.sh` helper. Both are replaced by the shared workflow. The separate `repository_dispatch` integration
build in `integration-kafka-build.yml` is unrelated and is not touched.

## Decisions

### Run the pre-check inside the shared prechecks workflow

At the pinned toolkit commit, the Helm pre-check (`helm lint`, `helm template`, `kubeconform`) is a job inside
the reusable `prechecks.yml`, not inside `docker-buildx.yml`. Calling `prechecks` from `build.yml` avoids a
separate `helm-precheck.yaml` and keeps one definition of the check across repositories, for both `kafka` and
`kafka-service`. `helm-template-extra-args: "--api-versions gateway.networking.k8s.io/v1 --api-versions networking.k8s.io/v1/Ingress --api-versions policy/v1/PodDisruptionBudget"`
is passed to `prechecks`, because that is the workflow that accepts it. It makes the HTTPRoute and Ingress
templates render, and the PodDisruptionBudget render as `policy/v1`.

### Three values profiles per chart

Each chart gets its own `values-minimal.yaml`, `values-max.yaml` and `values-saas.yaml`. Every profile is
rendered and validated, so a template defect behind a feature flag in either chart is caught by at least one of
them. Rendering both profiles of each chart confirmed the minimal set of resource kinds is a strict subset of
the max set.

### Build labels and security contexts as one map instead of concatenating text

Old behaviour: `{{ include "kafka.defaultLabels" . | nindent N }}` (or the `kafka-services.` equivalent)
followed by a literal `app.kubernetes.io/managed-by: operator` line, which `defaultLabels` already renders. The
backup-daemon deployment concatenated the global pod security context and `.Values.backupDaemon.securityContext`
as text, which share keys such as `runAsUser` and `runAsGroup` once a component value is set.

New behaviour: `defaultLabels` is parsed with `fromYaml` into a map and the extra key is set on that map with
`set`, rendered once with `toYaml`. The backup-daemon security context is merged with `mergeOverwrite` before
being rendered once. `fsGroup` from `INFRA_KAFKA_FS_GROUP` is set on the same map when cloud integration is
enabled. Precedence is unchanged, so resolved values are the same.

### Pin the reusable workflow to a commit SHA

The caller pins `docker-buildx.yml` to a full SHA, so that a change in the toolkit cannot alter this
repository's build unnoticed. The caller grants only `contents: read` and `packages: write`.
`multiplatform_build` also carries `needs: prechecks`. Both shared workflows are pinned to the same toolkit
commit, so that this repository calls one known-good revision.

The build's `concurrency` group and `cancel-in-progress` cover pull requests and pushes to any branch other than
`main`, excluding a branch-deletion event: a new run cancels the previous run for the same ref. A push to `main`,
a release, and a `workflow_dispatch` run keep a unique-per-run group and are never cancelled, because those
builds must run to completion and publish.

### Local execution with `act`

`.actrc` selects `build.yml`, the `multiplatform_build` job, `linux/amd64` and a runner image. The shared
workflow detects `env.ACT`, builds changed components for AMD64, loads images locally and skips registry login
and push. Because `multiplatform_build` needs `prechecks`, `act` runs the `prechecks` jobs first.

## Risks and trade-offs

- The pre-check runs on branch pushes, pull requests and manual dispatches, including those that do not touch
  either chart, so a chart defect can fail an unrelated change. Releases, tag pushes and ref deletions skip it.
- `agent-packages/**` is in `paths-ignore`, so a change to skill files alone does not start the workflow and is
  not validated by it.
- Image selection moves from repository scripts to the toolkit. Component `changeset` entries in
  `.github/dev-build-config.cfg` must list every path that influences an image, otherwise it is not rebuilt. The
  two transfer-image components list only their Dockerfile folder, their own chart and `docs/`, the paths they
  copy, so other changes do not rebuild them.
- The `kubeconform` schemas are those bundled in the pre-check image. Custom resources without a schema are
  skipped, so they are not validated.


## Migration

No action is needed for deployments. Anything outside this repository that referenced `dev_build.yml` or
`push.yml` by name must be updated to `build.yml`.
