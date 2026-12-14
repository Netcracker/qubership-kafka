# Spec Delta

## Purpose

Inspecting topics and messages with the Kafka CLI needs a shell inside the cluster and broker credentials, which
is not something support staff can be given. AKHQ is the web UI for browsing and managing Kafka topics, messages,
consumer groups and ACLs. The `kafka-service` chart installs it, exposes it and protects it with authentication so
that read-only access can be handed out without handing out broker credentials.

## ADDED Requirements

### Requirement: AKHQ deployment

With `akhq.install: true` (default), the operator SHALL deploy AKHQ connected to the managed or external Kafka, with
its UI served on port 8080.

#### Scenario: AKHQ shows the cluster topics

- **WHEN** Kafka and AKHQ are installed and a user signs in
- **THEN** AKHQ lists the cluster's topics and shows their messages

### Requirement: AKHQ exposure

The chart SHALL create an Ingress for AKHQ when `akhq.ingress.host` is set, and an HTTPRoute on the gateway in
`akhq.envoyGateway.parentRefs` when `akhq.envoyGateway.enabled` is `true` (default), on plain Kubernetes with the
Gateway API available. Only the resource matching the cluster's gateway type SHALL be created.

#### Scenario: Ingress for a configured host

- **WHEN** the chart is rendered for a legacy ingress cluster with `akhq.ingress.host` set
- **THEN** an Ingress routes that host to AKHQ port 8080

#### Scenario: No exposure without a host

- **WHEN** the chart is rendered with `akhq.ingress.host` empty and `akhq.envoyGateway.enabled: false`
- **THEN** neither an Ingress nor an HTTPRoute is rendered for AKHQ

### Requirement: AKHQ authentication

AKHQ SHALL NOT show any Kafka data to a user who has not signed in, and there SHALL be no deployment parameter
that turns authentication off. A user SHALL be able to sign in with the default user from
`global.secrets.akhq.defaultUsername` and `defaultPassword`, with a basic user, or with an LDAP user.

#### Scenario: Anonymous access is refused

- **WHEN** AKHQ is opened without signing in
- **THEN** no Kafka data is shown and the user is asked to sign in

#### Scenario: Wrong password is refused

- **WHEN** a user signs in with the default username and a wrong password
- **THEN** the sign-in fails and no Kafka data is shown

### Requirement: AKHQ authorization groups

A user's rights SHALL be those of the security group it belongs to. The groups `admin` (all rights), `reader`
(read only) and `no-roles` (sign-in only) SHALL be predefined.

#### Scenario: Reader cannot change topics

- **WHEN** a user of group `reader` tries to create or delete a topic
- **THEN** AKHQ refuses the action

#### Scenario: Group without roles can only sign in

- **WHEN** a user of group `no-roles` signs in
- **THEN** the sign-in succeeds and no topic, consumer group or ACL data is shown

### Requirement: AKHQ security configuration secret

Basic users, security groups, LDAP server settings and LDAP user mappings SHALL be read from the
`akhq-security-configuration` secret, under the keys `basic_auth_users_config`, `security_groups_config`,
`ldap_server_config` and `ldap_users_config`. A change of the secret SHALL take effect only after the AKHQ pod
restarts.

#### Scenario: Added basic user can sign in after restart

- **WHEN** a basic user is added to `basic_auth_users_config` and the AKHQ pod is restarted
- **THEN** that user can sign in with the rights of its group

#### Scenario: Changed secret has no effect before a restart

- **WHEN** a basic user is added to `basic_auth_users_config` and the AKHQ pod is not restarted
- **THEN** that user cannot sign in

### Requirement: LDAPS trust

Certificates in the `akhq-trusted-certs` secret SHALL be imported into the AKHQ truststore at start, with file names
as aliases, in addition to the JVM default CAs.

#### Scenario: LDAPS server with an imported certificate

- **WHEN** the LDAPS server certificate is in `akhq-trusted-certs` and AKHQ is restarted
- **THEN** LDAP users can sign in over LDAPS
