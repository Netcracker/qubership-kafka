# security/chart-rbac Specification

## Purpose
Defines the RBAC that the `kafka` and `kafka-service` Helm charts render for the operator and auxiliary service
accounts. Every runtime and hook role must grant only the explicit permissions it needs and must match the
installation guide.

## Requirements

### Requirement: No wildcard RBAC rules in chart-rendered roles
Every `Role` and `ClusterRole` rendered by the `kafka` and `kafka-service` charts SHALL list explicit `apiGroups`,
`resources` and `verbs`. No rule SHALL contain `*` in any of these fields, for any combination of chart values.

#### Scenario: Default values render no wildcard
- **WHEN** either chart is rendered with `helm template` using its default values
- **THEN** no `Role` or `ClusterRole` rule contains `*` in `apiGroups`, `resources` or `verbs`

#### Scenario: Value profiles render no wildcard
- **WHEN** either chart is rendered with each file in its `value-profiles/` directory, including the profile that
  enables every optional component and sets `operator.secondaryApiGroup`
- **THEN** no `Role` or `ClusterRole` rule contains `*` in `apiGroups`, `resources` or `verbs`

### Requirement: Kafka operator runtime role grants only Kafka CR access in its API group
The operator `Role` rendered by the `kafka` chart SHALL grant, on `operator.apiGroup`, only `kafkas` with verbs `get`,
`list`, `watch`, `create`, `update`, `patch`, `delete`; `kafkas/status` with `get`, `update`, `patch`; and
`kafkas/finalizers` with `update`.

#### Scenario: Kafka operator rule on the CR API group
- **WHEN** the `kafka` chart is rendered with `operator.serviceAccount` unset
- **THEN** the operator `Role` rule for `operator.apiGroup` lists exactly `kafkas`, `kafkas/status` and
  `kafkas/finalizers` with the verbs above

#### Scenario: Kafka operator reconciles with the narrowed role
- **WHEN** the `kafka` chart is installed or upgraded on Kubernetes or OpenShift with the narrowed role
- **THEN** the operator reconciles the `Kafka` CR, updates its status, and creates owned Services and Deployments
  with controller owner references, and no RBAC `forbidden` errors appear in the operator log

### Requirement: Kafka service operator runtime role grants only managed CR access in its API groups
The operator `Role` rendered by the `kafka-service` chart SHALL grant, on `operator.apiGroup` and on
`operator.secondaryApiGroup` when that value is set, only `kafkaservices`, `kafkausers`, `kmmconfigs` and
`akhqconfigs` with verbs `get`, `list`, `watch`, `create`, `update`, `patch`, `delete`; their `/status`
subresources with `get`, `update`, `patch`; and their `/finalizers` subresources with `update`.

#### Scenario: Primary API group only
- **WHEN** the `kafka-service` chart is rendered with `operator.secondaryApiGroup` empty
- **THEN** the operator `Role` rule for the CR API group lists only `operator.apiGroup` and exactly the resources
  and verbs above

#### Scenario: Secondary API group set
- **WHEN** the `kafka-service` chart is rendered with `operator.secondaryApiGroup` set
- **THEN** the same rule lists both `operator.apiGroup` and `operator.secondaryApiGroup`, with the same resources
  and verbs

#### Scenario: Kafka service operator reconciles with the narrowed role
- **WHEN** the `kafka-service` chart is installed or upgraded with the narrowed role and with AKHQ, Mirror Maker,
  the KMM configurator and the KafkaUser configurator enabled
- **THEN** the operator reconciles `KafkaService`, `KafkaUser`, `KmmConfig` and `AkhqConfig` CRs in the release
  namespace, including status updates and finalizer handling, and no RBAC `forbidden` errors appear in the
  operator log

### Requirement: Operator and migrator roles grant no StatefulSet or DaemonSet access
The operator `Role`s of both charts and the `ownerref-migrator` hook `Role`s SHALL NOT grant any permission on `apps`
`statefulsets` or `daemonsets`, because Kafka does not deploy those kinds.

#### Scenario: No StatefulSet or DaemonSet rules
- **WHEN** either chart is rendered with `groupMigration.enabled: true`
- **THEN** the `apps` rule of the operator `Role` lists only `deployments` and `replicasets`, and the
  `ownerref-migrator` `Role` lists only `deployments` in `apps`

### Requirement: Hook roles are scoped separately from runtime roles
Roles bound to Helm hook jobs (`pre-install`, `pre-upgrade`) SHALL be separate objects from runtime roles. They SHALL
grant only the explicit permissions the hook job uses, and they SHALL keep their hook annotations so that they are
removed after the hook succeeds.

#### Scenario: Ownerref migrator hook role
- **WHEN** either chart is rendered with `groupMigration.enabled: true`
- **THEN** the `ownerref-migrator` `Role` has `helm.sh/hook: pre-install,pre-upgrade` and grants only `get`, `list`,
  `patch`, `update` on `apps` `deployments`, and on core `configmaps`, `secrets`, `services`,
  `persistentvolumeclaims`

#### Scenario: CRD init hook cluster role
- **WHEN** the `kafka-service` chart renders the `crd-init` `ClusterRole`
- **THEN** it has `helm.sh/hook: pre-install,pre-upgrade` and grants only `create`, `get`, `update` on
  `apiextensions.k8s.io` `customresourcedefinitions`

### Requirement: Installation guide permissions match chart RBAC
The installation guide SHALL list deployment-user permissions without wildcard resources on the operator API group.
It SHALL list the `netcracker.com` API group, and every RBAC snippet in it SHALL match the
roles the charts render.

#### Scenario: Deployment user role without wildcard
- **WHEN** a reader follows the Deployment Permissions section of `docs/public/installation.md`
- **THEN** the deployment-user `Role` names the explicit CR resources and subresources on `netcracker.com`
  (the `operator.apiGroup` default), and contains no `*`

#### Scenario: Pre-deployment examples list the default group
- **WHEN** a reader follows the Pre-deployment Resources examples in `docs/public/installation.md`
- **THEN** the operator ClusterRole lists `netcracker.com` in `apiGroups`, and the
  crd-init `resourceNames` list the CRD names for that group

#### Scenario: Documented snippets match rendered roles
- **WHEN** each RBAC snippet in the Deployment Permissions and Pre-deployment Resources sections is compared with
  the `helm template` output of the role it describes
- **THEN** the resources and verbs in the snippet equal those of the rendered role, ignoring API group names; a
  deployment-user snippet covers at least every permission that the charts grant to their service accounts
