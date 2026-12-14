# Spec Delta

## Purpose

A Kafka cluster without authentication lets any workload that can reach the brokers read and write every topic, so
clients have to prove who they are before authorization can mean anything. Kafka therefore requires clients to
authenticate with SASL by default. Brokers create an admin and a client user from the deployment credentials,
accept SCRAM and OAuth bearer tokens, and can authenticate to ZooKeeper.

## ADDED Requirements

### Requirement: SASL authentication by default

When `global.secrets.kafka.disableSecurity` is `false` (default) and credentials are set, every client listener
SHALL require SASL authentication with `SCRAM-SHA-512` or `OAUTHBEARER`, and inter-broker traffic SHALL use
`SCRAM-SHA-512`.

#### Scenario: Client with valid SCRAM credentials connects

- **WHEN** a client connects with `security.protocol=SASL_PLAINTEXT`, `sasl.mechanism=SCRAM-SHA-512` and the client
  user's credentials
- **THEN** it can list topics, produce and consume

#### Scenario: Client with wrong password is rejected

- **WHEN** a client connects with the client username and a wrong password
- **THEN** the connection fails with an authentication error

#### Scenario: Client with unknown username is rejected

- **WHEN** a client connects with a username no SCRAM user exists for
- **THEN** the connection fails with an authentication error

#### Scenario: Unauthenticated client is rejected

- **WHEN** a client connects with `security.protocol=PLAINTEXT` while authentication is enabled
- **THEN** the client cannot fetch metadata or produce

### Requirement: Deployment SCRAM users

The brokers SHALL create SCRAM users for `global.secrets.kafka.adminUsername` and
`global.secrets.kafka.clientUsername` with their passwords. Both are super users (see `security/authorization`).

#### Scenario: Deployment credentials authenticate

- **WHEN** a client connects with the admin username and password, and another with the client username and
  password
- **THEN** both are authenticated

### Requirement: Authentication can be disabled

When `global.secrets.kafka.disableSecurity` is `true`, or when admin and client usernames and passwords are all
empty, brokers SHALL accept unauthenticated connections (`PLAINTEXT`, or `SSL` with TLS) and SHALL NOT enable
authorization.

#### Scenario: Security disabled accepts plaintext clients

- **WHEN** Kafka is deployed with `global.secrets.kafka.disableSecurity: true`
- **THEN** a client with `security.protocol=PLAINTEXT` and no credentials can produce and consume

### Requirement: OAuth bearer tokens

Brokers SHALL accept an OAuth access token only when its issuer is listed in `kafka.idpWhitelist` and its signature
verifies against a configured key. With an empty `kafka.idpWhitelist` (default) every OAuth authentication SHALL be
rejected. Public keys for signature validation SHALL be read from the `<global.name>-public-certs` secret, where each
file name without extension is the key ID (`kid`). Roles SHALL be read from the token claim at
`kafka.tokenRolesPath` (default `resource_access.account.roles`).

#### Scenario: Token from a whitelisted issuer is accepted

- **WHEN** a client authenticates with `OAUTHBEARER` using a token issued by an issuer in `kafka.idpWhitelist` and
  signed with a key present in the public-certs secret
- **THEN** the connection is authenticated with the token subject as principal

#### Scenario: Token from an unlisted issuer is rejected

- **WHEN** a client authenticates with a valid token whose issuer is not in `kafka.idpWhitelist`
- **THEN** the authentication fails

#### Scenario: Token signed with an unknown key is rejected

- **WHEN** a client authenticates with a token from a whitelisted issuer whose `kid` is not in the public-certs
  secret
- **THEN** the authentication fails

#### Scenario: Expired token is rejected

- **WHEN** a client authenticates with an otherwise valid token whose expiry has passed
- **THEN** the authentication fails

### Requirement: ZooKeeper authentication

In ZooKeeper mode, when ZooKeeper client credentials are set in `global.secrets.kafka`, brokers SHALL authenticate to
ZooKeeper with SASL. When no ZooKeeper credentials are set, brokers SHALL connect without SASL.

#### Scenario: Brokers authenticate to a SASL-only ZooKeeper

- **WHEN** Kafka is deployed with ZooKeeper credentials against a ZooKeeper that requires SASL
- **THEN** the brokers register in ZooKeeper and are ready

### Requirement: ZooKeeper znode ACLs

When `kafka.zookeeperSetACL` is `true` (default `false`), brokers SHALL create znodes with ACLs that give full
access only to the Kafka ZooKeeper user and read access to others, except `/consumers` and `/config`, which stay
open so that older clients and tools keep working.

#### Scenario: Secure znode ACLs

- **WHEN** Kafka is deployed with ZooKeeper credentials and `kafka.zookeeperSetACL: true`
- **THEN** `/brokers` has ACL `world:anyone:r` and `sasl:<zookeeper-user>:cdrwa`

#### Scenario: Open znodes stay unrestricted

- **WHEN** Kafka is deployed with `kafka.zookeeperSetACL: true`
- **THEN** `/consumers` and `/config` keep an ACL that allows anyone full access
