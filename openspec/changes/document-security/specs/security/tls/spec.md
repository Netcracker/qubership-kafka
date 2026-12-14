# Spec Delta

## Purpose

Kafka credentials and message payloads cross the network in the clear unless the listeners are encrypted, which
most security baselines do not allow. Kafka and the supplementary services can therefore encrypt connections with
TLS. Certificates come from cert-manager, from deployment parameters or from a pre-created secret.

## ADDED Requirements

### Requirement: Encrypted client connections

TLS SHALL be enabled for Kafka only when both `global.tls.enabled` (default `false`) and `kafka.tls.enabled` are
`true`. With TLS enabled, the client (9092), inter-broker (9093) and external (9094) listeners SHALL use `SASL_SSL`
(or `SSL` when authentication is disabled). `global.tls.cipherSuites` SHALL restrict the accepted cipher suites when
it is not empty.

#### Scenario: TLS client connects on 9092

- **WHEN** Kafka is deployed with TLS enabled and a client connects to port 9092 with `security.protocol=SASL_SSL`,
  trusting the cluster CA
- **THEN** the client can produce and consume

#### Scenario: Plaintext client is refused on the encrypted port

- **WHEN** TLS is enabled and a client connects to port 9092 with `SASL_PLAINTEXT`
- **THEN** the connection fails

#### Scenario: Client that does not trust the CA is refused

- **WHEN** TLS is enabled and a client connects to port 9092 with `SASL_SSL` without the cluster CA in its
  truststore
- **THEN** the TLS handshake fails

### Requirement: Non-encrypted access port

With TLS enabled and `global.tls.allowNonencryptedAccess` `true` (default), brokers SHALL additionally listen on port
9095 without TLS (`SASL_PLAINTEXT`, or `PLAINTEXT` when authentication is disabled). With
`global.tls.allowNonencryptedAccess: false`, port 9095 SHALL NOT be opened.

#### Scenario: Plaintext access on 9095 when allowed

- **WHEN** TLS is enabled with the default `allowNonencryptedAccess`
- **THEN** a client using `SASL_PLAINTEXT` on port 9095 can produce and consume

#### Scenario: No plaintext port when not allowed

- **WHEN** TLS is enabled with `global.tls.allowNonencryptedAccess: false`
- **THEN** brokers do not listen on port 9095

### Requirement: Certificate sources

With `global.tls.generateCerts.enabled` `true` (default) and `certProvider: cert-manager`, the chart SHALL request
certificates from cert-manager using `global.tls.generateCerts.clusterIssuerName`, valid for
`global.tls.generateCerts.durationDays` (default 365). Otherwise certificates SHALL be taken from
`kafka.tls.certificates` (`crt`, `key`, `ca`) or from the existing secret `kafka.tls.secretName`.

#### Scenario: cert-manager issues broker certificates

- **WHEN** Kafka is installed with TLS enabled and cert-manager certificate generation
- **THEN** a cert-manager Certificate is created for the brokers and the brokers serve that certificate

#### Scenario: Existing installation is switched to TLS

- **WHEN** an installation without TLS is upgraded with TLS enabled and certificate generation
- **THEN** certificates are generated, brokers restart with TLS listeners and clients using TLS can connect

#### Scenario: Certificates from a pre-created secret

- **WHEN** Kafka is installed with TLS enabled, certificate generation disabled and `kafka.tls.secretName` naming a
  secret with `tls.crt`, `tls.key` and `ca.crt`
- **THEN** the brokers serve the certificate from that secret

### Requirement: Incomplete certificate material fails the broker

A broker SHALL fail to start when TLS is enabled and any of `tls.crt`, `tls.key` or `ca.crt` is missing, rather
than falling back to an unencrypted listener.

#### Scenario: Missing key fails the broker start

- **WHEN** TLS is enabled and the certificate secret has `tls.crt` and `ca.crt` but no `tls.key`
- **THEN** the broker does not become ready and the missing material is reported in its container log

### Requirement: Mutual TLS

When `kafka.tls.enableTwoWaySsl` is `true`, the encrypted client listeners SHALL require a client certificate signed
by the cluster CA. The non-encrypted listener on 9095 SHALL NOT require one.

#### Scenario: Client without certificate is refused

- **WHEN** `kafka.tls.enableTwoWaySsl` is `true` and a client connects to port 9092 without a client certificate
- **THEN** the TLS handshake fails

#### Scenario: Client with a certificate from another CA is refused

- **WHEN** `kafka.tls.enableTwoWaySsl` is `true` and a client presents a certificate signed by a different CA
- **THEN** the TLS handshake fails

### Requirement: Trusted certificates

Certificates in the `<global.name>-trusted-certs` secret SHALL be imported into the brokers' truststore at start, in
addition to the JVM default CAs, with the file names as aliases.

#### Scenario: Added trusted certificate is used after restart

- **WHEN** a PEM certificate is added to the trusted-certs secret and the brokers are restarted
- **THEN** the brokers' truststore contains it under its file name

### Requirement: TLS for ZooKeeper and service APIs

In ZooKeeper mode, `kafka.zookeeperEnableSsl: true` SHALL make brokers connect to ZooKeeper over TLS. When
`global.tls.enabled` is `true` and TLS is enabled for the component, the backup daemon and the disaster-recovery
REST server SHALL serve HTTPS instead of HTTP; the ports and parameters of those two APIs are specified in
`backup/backup-management` and `availability/disaster-recovery`.

#### Scenario: Brokers connect to a TLS-only ZooKeeper

- **WHEN** ZooKeeper accepts only TLS and Kafka is deployed with `kafka.zookeeperEnableSsl: true`
- **THEN** brokers start and are ready

#### Scenario: Disaster-recovery API over HTTPS

- **WHEN** `global.tls.enabled` and `global.disasterRecovery.tls.enabled` are `true`
- **THEN** the disaster-recovery REST server answers on HTTPS port 8443

### Requirement: Certificate renewal

Renewed certificates SHALL take effect only after the pods are restarted; the services do not reload certificates
from a changed secret.

#### Scenario: Renewed certificate after restart

- **WHEN** cert-manager renews the broker certificate and the brokers are restarted
- **THEN** the brokers serve the renewed certificate

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- No service reloads its certificate from a changed secret. A certificate renewed by cert-manager is not used until
  the pods are restarted by hand, so an unattended installation can keep serving a certificate until it expires.
