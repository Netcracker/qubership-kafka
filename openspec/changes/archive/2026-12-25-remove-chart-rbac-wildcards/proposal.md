# Proposal

Implements CPCAP-17939 (parent change request JCPR-3505).

## Why

Both operator `Role`s grant `resources: ['*']` on the operator CR API group (`operator.apiGroup`, default
`netcracker.com`, plus `operator.secondaryApiGroup` in `kafka-service`). The operator therefore gets full control
over every current and future custom resource in that group in the namespace, which is far more than it needs and
fails least-privilege reviews. The installation guide asks the deployment user for the same wildcard, so the wildcard
also spreads to the people who install the charts.

## What Changes

- `operator/charts/helm/kafka/templates/operator/role.yaml` (runtime, operator in `kafka` mode): replace
  `resources: ['*']` on `operator.apiGroup` with `kafkas`, `kafkas/status`, `kafkas/finalizers`.
- `operator/charts/helm/kafka-service/templates/operator/role.yaml` (runtime, operator in `kafkaservice` mode): replace
  `resources: ['*']` on `operator.apiGroup` and the optional `operator.secondaryApiGroup` with `kafkaservices`,
  `kafkausers`, `kmmconfigs`, `akhqconfigs` and their `/status` and `/finalizers` subresources.
- Verbs stay explicit. For each rule they match the operator's `+kubebuilder:rbac` markers: the main resource keeps the
  verb list the Role grants today, `/status` gets `get`, `update`, `patch`, and `/finalizers` gets `update`.
- Kafka has no StatefulSets or DaemonSets. Remove `statefulsets` and `daemonsets` from the `apps` rule of both operator
  Roles. Remove `statefulsets` from the `ownerref-migrator` hook Roles (pre-install/pre-upgrade) in both charts and
  from that hook script's default resource list.
- Other hook roles are reviewed separately and do not change: the `crd-init` ClusterRole (pre-install/pre-upgrade) in
  `kafka-service` already lists explicit resources and verbs.
- The other runtime roles (integration tests, Mirror Maker, KMM, AKHQ, KafkaUser and node ClusterRoles) already have
  no wildcards and do not change.
- `docs/public/installation.md`, [Deployment Permissions](../../../../docs/public/installation.md#deployment-permissions):
  replace `resources: "*"` in the deployment-user `Role` with the explicit CR resources the charts create and grant.
  In that section and in the pre-deployment ClusterRole examples, list `netcracker.com` (the `operator.apiGroup`
  default) in `apiGroups`, replacing the `qubership.com` entries. Make every existing RBAC snippet in the guide match
  the roles the charts render: the deployment-user `apps` rules, the KafkaUser ClusterRole (`secrets`, not `configmaps`), the CRD
  ClusterRole verbs (`update`, not `patch`) and the DR ClusterRoleBinding name. The guide does not get a separate
  chart-managed RBAC table.

**BREAKING:** No. Chart values, CRDs and the operator binary do not change. The operator keeps every permission it uses.
Users who pre-create the operator Role themselves (`operator.serviceAccount` set) are not affected. They can narrow
their own Role by following the updated guide.

## Capabilities

### New Capabilities

- `security/chart-rbac`: the RBAC that the `kafka` and `kafka-service` Helm charts render for runtime and hook service
  accounts. It must be least-privilege, with no wildcards, and must match the documented permissions.

### Modified Capabilities

None.

## Impact

- Helm templates: `operator/charts/helm/kafka/templates/operator/role.yaml` and
  `operator/charts/helm/kafka-service/templates/operator/role.yaml`.
- Docs: `docs/public/installation.md` (Deployment Permissions and Pre-deployment Resources).
- Runtime: the operator in both modes, on Kubernetes and on OpenShift. On OpenShift the
  `OwnerReferencesPermissionEnforcement` admission plugin needs `/finalizers`.
- Deployment users: Helm can create the narrowed Role with fewer rights, because RBAC escalation checks now require
  only the listed resources instead of `*`.
- No change to Go code, CRDs, values files, values schemas or images.
