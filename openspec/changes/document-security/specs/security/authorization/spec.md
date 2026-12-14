# Spec Delta

## Purpose

Shared clusters host topics belonging to different applications and teams, so knowing who a client is only helps
if the brokers also enforce what that client may touch. With authentication enabled, brokers therefore authorize
every request against Kafka ACLs. The admin and client users from the deployment are super users; every other
principal needs ACLs.

## ADDED Requirements

### Requirement: ACL authorization enabled by default

When authentication is enabled and `kafka.enableAuthorization` is `true` (the `kafka` chart default), brokers SHALL
authorize requests with ACLs. The users `global.secrets.kafka.adminUsername` and
`global.secrets.kafka.clientUsername` SHALL be super users that are allowed every operation regardless of ACLs. For
any other principal, an operation on a resource without a matching ALLOW ACL SHALL be denied.

#### Scenario: Principal without ACLs is denied

- **WHEN** an authenticated principal other than the admin or client user reads a topic that has no ACL for it
- **THEN** the request is denied with an authorization error

#### Scenario: Super user ignores ACLs

- **WHEN** a DENY ACL for READ on a topic matches the client user
- **THEN** the client user can still consume from the topic

#### Scenario: Authorization disabled

- **WHEN** Kafka is deployed with `kafka.enableAuthorization: false`
- **THEN** any authenticated principal can access any topic

### Requirement: Allow and deny ACLs

ACLs created through the Kafka Admin API SHALL take effect without a broker restart. An ALLOW ACL SHALL grant the
operation to the principal; a DENY ACL SHALL override any ALLOW ACL for the same principal, operation and resource.

#### Scenario: ALLOW ALL grants produce and consume

- **WHEN** ALLOW ACLs for all operations on a topic and its consumer group are added for a principal
- **THEN** that principal can produce to and consume from the topic

#### Scenario: DENY READ blocks consuming but not producing

- **WHEN** a principal has ALLOW ACLs for CREATE and WRITE and a DENY ACL for READ on a topic
- **THEN** the principal can produce to the topic and receives no messages when consuming

#### Scenario: Removed ACL takes effect without a restart

- **WHEN** an ALLOW ACL that a principal was using is deleted, without restarting any broker
- **THEN** that principal's next request for the operation is denied

### Requirement: Host-restricted ACLs

An ACL created with a host SHALL apply only to connections from that IP address.

#### Scenario: DENY by host applies only to that host

- **WHEN** a DENY READ ACL on a topic is created for a principal with the IP address of one client pod
- **THEN** that principal cannot consume from that pod, while consumers not matching the ACL still receive the
  messages
