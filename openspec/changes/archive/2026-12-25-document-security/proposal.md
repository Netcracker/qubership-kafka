# Proposal

## Why

Authentication, ACL authorization, TLS, declarative users, password change, audit logging and pod hardening exist
and are partly covered by the `acl`, `password_change`, TLS pipeline and container hardening tests, but no spec
describes them. This change records the existing behaviour; it changes no code, CRD or chart parameter.

## What Changes

- Add seven specs to the `security` domain, back-filled from:
  - tests: `security/acl/acl_tests.robot`, `security/password_change/password_change.robot`,
    `security/tls_tests.robot`, `availability/ha_tests.robot` (container hardening)
  - docs: `docs/public/security.md`, `docs/public/security/kafka.md`, `docs/public/security/authorization.md`,
    `docs/public/encrypted-access.md`, `docs/public/trusted-certificates.md`, `docs/public/public-certificates.md`,
    `docs/public/declarative-users-management.md`, `docs/public/password-changing.md`, `docs/public/audit.md`,
    `docs/public/security-hardening-guide`
  - code: `docker-kafka/4/docker-entrypoint.sh` (listeners, SASL, authorizer, super users, TLS, audit),
    `operator/controllers/kafkauser/` (KafkaUser), `operator/controllers/kafka/kafka_reconciler.go`
    (credential change and restart), `kafka` and `kafka-service` chart values and `_helpers.tpl`
- Link existing tests with `spec:` tags and move `KAFKA-TC-0025` to a new suite `security/hardening_tests.robot`.

### Differences between docs and code found while back-filling

1. `docs/public/security/kafka.md` says authorization is disabled by default. The `kafka` chart sets
   `kafka.enableAuthorization: true`. The spec follows the chart.
2. `docs/public/security/kafka.md` documents container variables (`DISABLE_SECURITY`, `ENABLE_AUTHORIZATION`,
   `ENABLE_AUDIT_LOGS`, `ZOOKEEPER_SET_ACL`) instead of the chart parameters users set
   (`global.secrets.kafka.disableSecurity`, `kafka.enableAuthorization`, `kafka.enableAuditLogs`,
   `kafka.zookeeperSetACL`). The specs use the chart parameters.
3. `docs/public/security/authorization.md` does not say that the client user is a super user; with authorization
   enabled, both admin and client users bypass ACLs.

## Capabilities

### New Capabilities

- `security/authentication`: SASL SCRAM and OAuth authentication, disabling security, ZooKeeper authentication.
- `security/authorization`: ACL authorizer, super users, allow/deny and host ACLs.
- `security/tls`: Encrypted listeners, non-encrypted port, certificate sources, mutual TLS, trusted certificates,
  TLS for ZooKeeper and service APIs, renewal.
- `security/users`: `KafkaUser` resources, generated credentials, role ACLs, deletion.
- `security/password-change`: Applying changed admin and client credentials.
- `security/audit-logging`: Default security events and CEF audit log.
- `security/hardening`: Restricted pod and container security contexts.

### Modified Capabilities

## Impact

- Components: Kafka image, operator in both modes, both charts. Behaviour only described.
- Integration tests: `security/*` suites get `spec:` tags and capability metadata; `KAFKA-TC-0025` moves from
  `availability/ha_tests.robot` to `security/hardening_tests.robot` with domain tag `security` (ID kept).
