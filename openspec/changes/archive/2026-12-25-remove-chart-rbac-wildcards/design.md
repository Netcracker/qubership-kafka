# Design

## Context

The `kafka` and `kafka-service` charts contain 11 `Role`/`ClusterRole` templates. Only two rules use a wildcard. Both
are `resources: ['*']` on the operator CR API group:

| Template                                                         | Kind        | Lifecycle                      | Wildcard                                                          |
|------------------------------------------------------------------|-------------|--------------------------------|-------------------------------------------------------------------|
| `kafka/templates/operator/role.yaml`                             | Role        | runtime                        | `resources: ['*']` on `operator.apiGroup`                         |
| `kafka-service/templates/operator/role.yaml`                     | Role        | runtime                        | `resources: ['*']` on `operator.apiGroup` (+ `secondaryApiGroup`) |
| `kafka/templates/pre-deploy/ownerref-migrator-rbac.yaml`         | Role        | hook `pre-install,pre-upgrade` | none                                                              |
| `kafka-service/templates/pre-deploy/ownerref-migrator-rbac.yaml` | Role        | hook `pre-install,pre-upgrade` | none                                                              |
| `kafka-service/templates/crd-init/cluster_role.yaml`             | ClusterRole | hook `pre-install,pre-upgrade` | none                                                              |
| `kafka-service/templates/integration_tests/role.yaml`            | Role        | runtime                        | none                                                              |
| `kafka-service/templates/kafka-mirror-maker-role.yaml`           | Role        | runtime                        | none                                                              |
| `kafka-service/templates/kmm-config-cluster-role.yaml`           | ClusterRole | runtime                        | none                                                              |
| `kafka-service/templates/operator/akhq-config-cluster-role.yaml` | ClusterRole | runtime                        | none                                                              |
| `kafka-service/templates/operator/kafka_user_cluster_role.yaml`  | ClusterRole | runtime                        | none                                                              |
| `kafka-service/templates/operator/cluster_role.yaml` (nodes)     | ClusterRole | runtime                        | none                                                              |

The DR `ClusterRoleBinding` references the built-in `system:auth-delegator` role. The charts do not own that role.

What the operator uses at runtime (from `operator/workers/jobs/*.go` and `operator/controllers/*`):

- `kafka` mode runs only `KafkaJob`, which starts the `Kafka` controller on the primary API group (`runDuplicate =
  false`). It reads and updates `kafkas` and writes `kafkas/status`. It calls `SetControllerReference(kafkaCR, …)` on
  Services and Deployments.
- `kafkaservice` mode runs `KafkaJob` (the `KafkaService` controller), `AkhqJob`, `KmmJob` and `KafkaUserJob`. The last
  three can be duplicated on `SECONDARY_API_GROUP`. They read and update the CRs, write status, and add or remove
  finalizers in `metadata.finalizers`. The AKHQ protobuf ConfigMap gets a controller owner reference.
- The `+kubebuilder:rbac` markers in the controllers list exactly `<cr>`, `<cr>/status` and `<cr>/finalizers` for each
  of these kinds.
- Leader election is off: `--leader-elect` is not set by either chart. It is not covered by this change.

## Goals / Non-Goals

**Goals:**
- Remove every `*` from chart-rendered RBAC without removing any permission the operator uses.
- Keep runtime and hook RBAC separate, and verify each against what it actually runs.
- Make the installation guide match the rendered RBAC exactly.

**Non-Goals:**
- Trimming verbs that the code may not call today, and resources other than `statefulsets`/`daemonsets`. `replicasets`
  is also unused by the code and stays, for a separate decision. `statefulsets` stays in the integration-test Role,
  because the external test library's "Deployment Entities" keywords can look up StatefulSets.
  For verbs, for example, `create`/`delete` on CRs and `update` in the
  ownerref-migrator hook role. These are already explicit, and removing them adds regression risk without removing a
  wildcard.
- Changing the ClusterRoles for KafkaUser/AKHQ/KMM cross-namespace watching.
- Adding leader-election (`coordination.k8s.io/leases`) permissions.
- Rewriting the out-of-scope parts of the installation guide, such as the integration-test ZooKeeper role.

## Decisions

1. **Enumerate the resources from the kubebuilder markers, per mode.** The `kafka` chart grants only the `kafkas`
   family. The `kafka-service` chart grants the `kafkaservices`, `kafkausers`, `kmmconfigs` and `akhqconfigs`
   families. *Alternative:* a single shared list in `_helpers.tpl` for both charts. Rejected, because each chart would
   then get CR access it never uses, and the charts do not share a helpers file.
2. **Include `/finalizers` with `update`.** `SetControllerReference` sets `blockOwnerDeletion: true`. With the
   `OwnerReferencesPermissionEnforcement` admission plugin, which is on by default in OpenShift, that requires
   `update` on `<owner>/finalizers`. Without it, creating owned objects fails on OpenShift. *Alternative:* omit it and
   rely on plain Kubernetes defaults. Rejected, because OpenShift is a supported platform.
3. **Keep the verbs that exist today on the main resources.** They already equal the kubebuilder markers. Only the
   resource list changes, so the change can be reviewed as "wildcard removed" only.
4. **Keep the secondary API group handling unchanged.** The `kafka-service` rule keeps its conditional
   `operator.secondaryApiGroup` entry. The `kafka` rule keeps the primary group only, which matches
   `KafkaJob.runDuplicate = false`.
5. **Align the existing guide snippets; no new RBAC table or document.** The component has no RBAC document, so that
   acceptance criterion does not apply. The existing Deployment Permissions and Pre-deployment Resources snippets are
   corrected so that they match what the charts render and grant. A separate role table was tried and dropped at
   review, because it repeated the templates and would drift from them.
6. **Wildcard check as a render-and-grep command.** The verification step renders every profile and fails if any
   RBAC rule contains `*`. It runs locally as part of the AGENTS.md Helm checks. The shared CI pre-check is unchanged.

## Risks / Trade-offs

- [A code path uses a CR kind in the group that the markers do not list] → Code search found only the five kinds.
  Install/upgrade on a real environment with every configurator enabled, plus the integration tests, confirms it.
  Check the operator logs for `forbidden`.
- [Deployment users with pre-created narrowed Roles from older guides] → No impact. Helm only renders these Roles when
  `operator.serviceAccount` is unset.
- [Upgrade replaces the Role in place] → The Role keeps its name and is patched by Helm. The operator never runs
  without CR permissions during the upgrade.
- [Guide named only `qubership.com`, while the chart default is `netcracker.com`] → The guide lists
  `netcracker.com`, the `operator.apiGroup` default; installations using a different group are covered by the
  note to list that group instead. The chart templates do not change; they still take their groups from values.

## Migration Plan

No user action is needed: `helm upgrade` replaces the Role rules. Rollback is `helm rollback` to the previous revision,
which restores the wildcard rule.
