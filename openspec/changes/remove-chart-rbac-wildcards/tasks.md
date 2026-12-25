# Tasks

## 1. Narrow the `kafka` chart operator Role

- [x] 1.1 In `operator/charts/helm/kafka/templates/operator/role.yaml`, replace the `resources: ['*']` rule on
  `operator.apiGroup` with three rules: `kafkas` with `get, list, watch, create, update, patch, delete`;
  `kafkas/status` with `get, update, patch`; `kafkas/finalizers` with `update`. Verify that
  `helm template test operator/charts/helm/kafka | grep -n "'\*'\|\"\*\"\|- \*$"` prints nothing, and that the
  rendered Role shows exactly these resources.

## 2. Narrow the `kafka-service` chart operator Role

- [x] 2.1 In `operator/charts/helm/kafka-service/templates/operator/role.yaml`, replace the `resources: ['*']` rule
  with rules for `kafkaservices`, `kafkausers`, `kmmconfigs` and `akhqconfigs`
  (`get, list, watch, create, update, patch, delete`), their `/status` subresources (`get, update, patch`) and
  their `/finalizers` subresources (`update`). Keep the conditional `operator.secondaryApiGroup` entry in
  `apiGroups`. Verify by rendering with `--set operator.secondaryApiGroup=example.com` and without it. Both API
  groups must appear only when the value is set, and the output must contain no `*`.

## 3. Review hook and remaining runtime roles

- [x] 3.1 Render both charts with `groupMigration.enabled=true` and the `crd-init` conditions enabled. Confirm that
  the `ownerref-migrator` Roles and the `crd-init` ClusterRole keep their `pre-install,pre-upgrade` hook
  annotations and grant only the explicit rules listed in `specs/security/chart-rbac/spec.md`. They must match what
  `ownerref-migrator-job.yaml` (`kubectl get`/`patch`) and the crd-init job use. Record the result in the PR
  description.
- [x] 3.3 Remove `statefulsets` and `daemonsets` from the `apps` rule in both operator Roles, and `statefulsets` from
  both `ownerref-migrator-rbac.yaml` and the `RESOURCES` default in both `ownerref-migrator-job.yaml`. Keep
  `statefulsets` in the integration-test Role. Verify with `grep -rniE "statefulset|daemonset" operator/charts/helm`,
  which must return only the integration-test Role, and with the lint and profile checks.
- [x] 3.2 Run the wildcard check across every chart and profile. Render each `value-profiles/*.yaml` of both charts
  with the AGENTS.md `helm template` flags, extract the `Role`/`ClusterRole` documents, and fail on any `*` in
  `apiGroups`, `resources` or `verbs`. Verify that every profile reports no wildcard.

## 4. Update the installation guide

- [x] 4.1 In `docs/public/installation.md` → Deployment Permissions, replace `resources: "*"` in the deployment-user
  Role with the explicit list: `kafkas`, `kafkaservices`, `kafkausers`, `kmmconfigs`, `akhqconfigs` and their
  `/status` and `/finalizers` subresources. Set `apiGroups` to `netcracker.com`, and note
  that the group follows `operator.apiGroup`/`operator.secondaryApiGroup`. Verify with
  `grep -n '"\*"' docs/public/installation.md`, which must show no hit in that section, and check that `netcracker.com`
  is listed.
- [x] 4.2 In the pre-deployment ClusterRole examples in the same file, replace `qubership.com` with `netcracker.com`
  in each `apiGroups`. Set the crd-init `resourceNames` to `kafkausers.netcracker.com`, `akhqconfigs.netcracker.com`
  and `kmmconfigs.netcracker.com`. Verify that `grep -n` finds `netcracker.com` and no `qubership.com` in each of
  those blocks.
- [x] 4.3 Make the existing RBAC snippets in `docs/public/installation.md` match the rendered roles: drop the
  deployment-user `apps` `statefulsets` rule; replace `configmaps`
  with `secrets` (`get, list, watch`, `create` if `secretCreatingEnabled`) in the KafkaUser ClusterRole; change the
  CRD verbs to `get, create, update`; rename the DR binding to `token-review-kafka-crb-NAMESPACE`. Do not add a
  separate chart-managed RBAC table. Verify each snippet against `helm template` output.

## 5. Chart checks and environment verification

- [x] 5.1 Run `helm lint operator/charts/helm/kafka operator/charts/helm/kafka-service` and the AGENTS.md
  profile-render loop. Verify that lint succeeds and every profile prints `PASS`.
- [x] 5.2 On a test environment (OpenShift preferred, for `OwnerReferencesPermissionEnforcement`), do a clean install
  of `kafka` and then `kafka-service` from this branch, with AKHQ, Mirror Maker, the KMM configurator, the KafkaUser
  configurator and integration tests enabled. Verify that the `Kafka` and `KafkaService` CRs reach a successful
  status and that `kubectl logs` for both operators contains no `forbidden`.
- [x] 5.3 On a second environment that runs the previous release, `helm upgrade` both charts to this branch, with
  `groupMigration.enabled=true` so that the pre-upgrade hooks run. Verify that the hook jobs succeed and are
  deleted, the operators reconcile with no `forbidden` errors, and
  `kubectl auth can-i --list --as=system:serviceaccount:<ns>:<operator-sa>` shows no `*` on the CR group.
- [x] 5.4 Run the integration tests on the upgraded environment, at minimum the `kafka_crud`,
  `kafka_consumer_producer` and `backup` suites, plus the suites for the enabled components (AKHQ, KafkaUser,
  Mirror Maker). Verify that all of them pass, and attach the Robot report to the PR.
