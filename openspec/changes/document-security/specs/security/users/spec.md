# Spec Delta

## Purpose

Every application that needs its own Kafka credentials would otherwise have to be given to an administrator to
create by hand, which does not fit a self-service platform. Applications therefore get Kafka users declaratively
by creating a `KafkaUser` custom resource (`netcracker.com/v1`). The operator creates the SCRAM user, optionally
generates its credentials secret and grants ACLs by role.

## ADDED Requirements

### Requirement: KafkaUser processing scope

The operator SHALL process `KafkaUser` resources only when `operator.kafkaUserConfigurator.enabled` is `true`
(default `false`), only in the namespaces listed in `operator.kafkaUserConfigurator.watchNamespace`, and only when
the annotation `kafka.netcracker.com/bootstrap.servers` matches the Kafka address the operator manages, so that one
resource is not acted on by several Kafka installations.

#### Scenario: KafkaUser for another cluster is ignored

- **WHEN** a `KafkaUser` has a `kafka.netcracker.com/bootstrap.servers` annotation with another Kafka address
- **THEN** the operator does not create a user and does not change the resource status

#### Scenario: KafkaUser outside the watched namespaces is ignored

- **WHEN** a `KafkaUser` is created in a namespace that is not in `operator.kafkaUserConfigurator.watchNamespace`
- **THEN** the operator does not create a user and does not change the resource status

### Requirement: User creation

For a processed `KafkaUser`, the operator SHALL create or update a SCRAM-SHA-512 user named
`<namespace>_<name>` with the password from the secret `spec.authentication.secret.name`, read in the format given
by `spec.authentication.secret.format` (`connection-properties` or `connection-uri`). The resource SHALL be invalid,
with `status.state` `failure`, when the username in the secret is not `<namespace>_<name>`.

#### Scenario: User from a pre-created secret

- **WHEN** a `KafkaUser` with `generate: false` references an existing secret with username `<namespace>_<name>`
- **THEN** a client can authenticate with that username and password and `status.state` is `success`

#### Scenario: Wrong username in the secret

- **WHEN** the referenced secret contains a username other than `<namespace>_<name>`
- **THEN** no user is created and `status.state` is `failure`

#### Scenario: Missing secret fails the resource

- **WHEN** a `KafkaUser` with `generate: false` references a secret that does not exist
- **THEN** no user is created and `status.state` is `failure`

### Requirement: Generated credentials

When `spec.authentication.secret.generate` is `true` and
`operator.kafkaUserConfigurator.secretCreatingEnabled` is `true` (default), the operator SHALL create the secret
with username `<namespace>_<name>`, a generated 12-character password and the Kafka connection settings, in the
requested format. When `spec.authentication.watchSecret` is `true` (default), later changes of the secret's password
SHALL be applied to the Kafka user.

#### Scenario: Secret is generated

- **WHEN** a `KafkaUser` with `generate: true` is created and the secret does not exist
- **THEN** the secret is created and its credentials authenticate to Kafka

#### Scenario: Changed password in a watched secret is applied

- **WHEN** the password in the generated secret of a `KafkaUser` with `watchSecret: true` is changed
- **THEN** the Kafka user accepts the new password and rejects the old one

### Requirement: Role-based ACLs

The operator SHALL grant ACLs by `spec.authorization.role`: `admin` on all topics, groups and transactional IDs
(literal `*`); `namespace-admin` on topics, groups and transactional IDs prefixed with the `KafkaUser` namespace.
Both roles SHALL get create, alter, delete, describe, describe-configs, read and write on topics, read on groups,
write on transactional IDs, and create, describe-configs and alter-configs on the cluster.

#### Scenario: Namespace admin is limited to its prefix

- **WHEN** a `KafkaUser` in namespace `ns1` has role `namespace-admin`
- **THEN** the user can create and use topic `ns1-orders` and is denied access to topic `other-orders`

#### Scenario: Admin role is not limited

- **WHEN** a `KafkaUser` has role `admin`
- **THEN** the user can create and use a topic with any name

### Requirement: Role validation

A `spec.authorization.role` other than `admin` or `namespace-admin` SHALL fail the resource. When Kafka
authorization is disabled, no ACLs SHALL be granted and `status.authorizationStatus.state` SHALL be `disabled`.

#### Scenario: Unknown role fails the resource

- **WHEN** a `KafkaUser` has a `spec.authorization.role` that is neither `admin` nor `namespace-admin`
- **THEN** the resource is reported as failed and no ACL is created

#### Scenario: Authorization disabled is reported

- **WHEN** a `KafkaUser` with a role is processed while `kafka.enableAuthorization` is `false`
- **THEN** `status.authorizationStatus.state` is `disabled` and no ACL is created

### Requirement: User deletion

Deleting a `KafkaUser` SHALL delete the Kafka user and all ACLs of its principal before the resource is removed.

#### Scenario: Deleted user can no longer connect

- **WHEN** a `KafkaUser` is deleted
- **THEN** authentication with its credentials fails and no ACL for `User:<namespace>_<name>` remains
