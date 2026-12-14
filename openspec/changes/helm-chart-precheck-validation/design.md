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

### Run the pre-check inside the shared build workflow

The reusable `docker-buildx.yml` already runs the `helm-precheck` action on every chart it is given. Calling it
from `build.yml` with `helm-template-extra-args: "--api-versions gateway.networking.k8s.io/v1 --api-versions
networking.k8s.io/v1/Ingress"` avoids a separate `helm-precheck.yaml` and keeps one definition of the check
across repositories, for both `kafka` and `kafka-service`.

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
being rendered once. Precedence is unchanged in both cases, so resolved values are the same. `fsGroup` is still
appended separately after the merged map, because the chart's default `backupDaemon.securityContext` does not
set `fsGroup`, so no duplicate is introduced there today.

### Pin the reusable workflow to a commit SHA

The caller pins `docker-buildx.yml` to a full SHA, so that a change in the toolkit cannot alter this
repository's build unnoticed. The caller grants only `contents: read` and `packages: write`. The pin was
corrected once during this change, from a branch-tracking ref to the toolkit's `main`-equivalent commit SHA.

### Local execution with `act`

`.actrc` selects `build.yml`, the `multiplatform_build` job, `linux/amd64` and a runner image. The shared
workflow detects `env.ACT`, builds changed components for AMD64, loads images locally and skips registry login
and push.

## Risks and trade-offs

- The pre-check now runs on every build, including builds that do not touch either chart, so a chart defect can
  fail an unrelated change.
- Image selection moves from repository scripts to the toolkit. Component `changeset` entries in
  `.github/dev-build-config.cfg` must list every path that influences an image, otherwise it is not rebuilt. A
  later, separate commit on this branch narrowed the two transfer-image components' match-all `changeset`
  entries to their Docker, chart and docs paths; that narrowing should be reviewed as its own decision.
- The `kubeconform` schemas are those bundled in the pre-check image. Custom resources without a schema are
  skipped, so they are not validated.
- The backup-daemon `fsGroup` line remains a latent duplicate risk if a future change gives
  `backupDaemon.securityContext` a default `fsGroup`.

## Migration

No action is needed for deployments. Anything outside this repository that referenced `dev_build.yml` or
`push.yml` by name must be updated to `build.yml`.
