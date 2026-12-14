# Spec Delta

## Purpose

Security policies require Kafka credentials to be rotated, and a rotation that needs a manual restart of every
broker and every dependent service will not be done on schedule. The admin and client credentials of Kafka are
therefore changed by changing `global.secrets.kafka` and upgrading, or by editing the `<global.name>-secret`
secret, and the operator applies the new credentials to the brokers and to the services that use them.

## ADDED Requirements

### Requirement: Credential change is applied automatically

When the admin or client credentials in `<global.name>-secret` change, the operator SHALL update the SCRAM users and
restart the brokers so they use the new credentials. When `kafka.autoRestartOnSecretChange` is `true` (default), an
edit of the secret alone SHALL trigger this without a Helm upgrade.

#### Scenario: New client password works and the old one is rejected

- **WHEN** the client password in `<global.name>-secret` is changed
- **THEN** after the operator has restarted the brokers, clients authenticate with the new password and the old
  password is rejected

#### Scenario: Secret edit alone does nothing when auto-restart is off

- **WHEN** the client password in `<global.name>-secret` is edited with `kafka.autoRestartOnSecretChange: false`
- **THEN** the brokers are not restarted and the old password keeps working until the next Helm upgrade

### Requirement: Credentials propagate to the supplementary services

New credentials SHALL also be propagated to the AKHQ and backup daemon deployments of `kafka-service`, so that
those services do not lose access after a rotation.

#### Scenario: AKHQ and the backup daemon keep working after a rotation

- **WHEN** the client credentials are changed on an installation with AKHQ and the backup daemon
- **THEN** both deployments are rolled out with the new credentials and remain able to reach Kafka

### Requirement: Restart strategy

A client credential change SHALL restart brokers one at a time, waiting for each to be ready, when rolling update is
enabled. An admin credential change SHALL restart all brokers at once without waiting.

#### Scenario: Admin password change restarts all brokers together

- **WHEN** the admin password is changed
- **THEN** all broker pods are recreated at the same time

#### Scenario: Client password change rolls brokers

- **WHEN** only the client password is changed and rolling update is enabled
- **THEN** brokers are restarted one after another, each becoming ready before the next restarts

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- An admin credential change restarts every broker at once, which makes Kafka unavailable for the length of the
  restart. A rolling admin rotation is not implemented, so admin passwords cannot be rotated without a planned
  outage.
