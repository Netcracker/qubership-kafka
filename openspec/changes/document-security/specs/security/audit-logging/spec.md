# Spec Delta

## Purpose

Security reviews and incident investigations need a record of who tried to reach which topic and whether they were
allowed, and that record has to exist without turning on extra components. Security events of the brokers are
therefore written to the container log so they can be collected for audit.

## ADDED Requirements

### Requirement: Default security events

Brokers SHALL always log failed authentications, denied authorizations, changes of SCRAM credentials and changes of
ACLs, including the principal and the client address where available. These events SHALL be logged whether or not
`kafka.enableAuditLogs` is set.

#### Scenario: Failed authentication is logged

- **WHEN** a client fails SASL authentication
- **THEN** the broker log contains a `Failed authentication` entry with the client address and SASL mechanism

#### Scenario: Denied operation is logged

- **WHEN** an authenticated principal is denied an operation by ACLs
- **THEN** the broker log contains an entry with the principal, operation, host and resource

#### Scenario: ACL change is logged

- **WHEN** an ACL is created or deleted through the Kafka Admin API
- **THEN** the broker log contains an entry naming the changed ACL

### Requirement: CEF audit log

When `kafka.enableAuditLogs` is `true` (default `false`), brokers SHALL additionally log every authentication and
authorization attempt, successful or not, in CEF format with category `kafka.audit` and the marker
`type=audit_log_type`.

#### Scenario: Successful access is logged in CEF

- **WHEN** audit logs are enabled and a principal reads a topic
- **THEN** the broker log contains a CEF `AUTHORIZATION` entry with `result=authorized` and `type=audit_log_type`

#### Scenario: No CEF entries by default

- **WHEN** `kafka.enableAuditLogs` keeps its default `false` and a principal reads a topic
- **THEN** the broker log contains no entry with `type=audit_log_type`
