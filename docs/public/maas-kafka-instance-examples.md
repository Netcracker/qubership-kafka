# MaaS KafkaInstance Examples

The `kafka-service` chart renders these resources from `templates/maas-kafka-instance.yaml` when
`maasOperator.enabled` is `true` and the `maas.netcracker.com/v1/KafkaInstance` CRD is installed.

All examples use release namespace `kafka`, `global.name` unset (Kafka name `kafka`), and
`MAAS_INTERNAL_ADDRESS=http://maas-service.maas:8080`, so the MaaS namespace is `maas`. Labels are omitted. For
installed Kafka with `SASL_SSL` the chart gives MaaS the broker certificate. Applications get a client certificate only
when the `kafka` chart generates one; see [mTLS](#mtls).

<!-- TOC -->
* [MaaS KafkaInstance Examples](#maas-kafkainstance-examples)
  * [Templates](#templates)
  * [How the Chart Fills the KafkaInstance](#how-the-chart-fills-the-kafkainstance)
  * [Admin and Client Certificates](#admin-and-client-certificates)
  * [Resources](#resources)
  * [CA Secret](#ca-secret)
  * [Installed Kafka](#installed-kafka)
    * [SASL\_SSL](#sasl_ssl)
    * [SASL\_PLAINTEXT](#sasl_plaintext)
    * [SSL](#ssl)
    * [PLAINTEXT](#plaintext)
  * [External Kafka](#external-kafka)
    * [SASL\_SSL with SCRAM](#sasl_ssl-with-scram)
    * [SASL\_PLAINTEXT with PLAIN](#sasl_plaintext-with-plain)
    * [SSL without credentials](#ssl-without-credentials)
    * [Credentials from CMDB](#credentials-from-cmdb)
    * [SASL\_SSL with PLAIN](#sasl_ssl-with-plain)
  * [mTLS](#mtls)
    * [mTLS with SASL\_SSL](#mtls-with-sasl_ssl)
    * [mTLS with SSL](#mtls-with-ssl)
<!-- TOC -->

## Templates

| Template                                   | Chart           | Renders                                                       |
|--------------------------------------------|-----------------|---------------------------------------------------------------|
| [maas-kafka-instance.yaml][maas-instance]  | `kafka-service` | `kafka-maas-secret`, Role, RoleBinding, KafkaInstance         |
| [_helpers.tpl][service-helpers]            | `kafka-service` | Credential, TLS, bootstrap server, and SASL mechanism helpers |
| [kafka-services-secret.yaml][services-sec] | `kafka-service` | `kafka-services-secret` for add-ons (admin keys hold client)  |
| [kafka-secret.yaml][kafka-sec]             | `kafka`         | `kafka-secret` with the broker admin and client credentials   |
| [kafka-tls-secret.yaml][kafka-tls]         | `kafka`         | `kafka-tls-secret` and `kafka-client-tls-secret` with Helm    |
| [kafka-tls-certificate.yaml][kafka-cert]   | `kafka`         | cert-manager Certificate that writes `kafka-tls-secret`       |
| [kafka-client-tls-certificate.yaml][ccert] | `kafka`         | ClusterIssuer Certificate for `kafka-client-tls-secret`       |
| [kafka-services-tls-issuer.yaml][issuer]   | `kafka`         | Default self-signed cert-manager Issuer                       |
| [_helpers.tpl][kafka-helpers]              | `kafka`         | Broker credential and TLS helpers                             |
| [cr.yaml][kafka-cr]                        | `kafka`         | Kafka CR with `disableSecurity` and `enableTwoWaySsl`         |

[maas-instance]: ../../operator/charts/helm/kafka-service/templates/maas-kafka-instance.yaml
[ccert]: ../../operator/charts/helm/kafka/templates/kafka-client-tls-certificate.yaml
[service-helpers]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka-service/templates/_helpers.tpl
[services-sec]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka-service/templates/kafka-services-secret.yaml
[kafka-sec]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/kafka-secret.yaml
[kafka-tls]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/kafka-tls-secret.yaml
[kafka-cert]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/kafka-tls-certificate.yaml
[issuer]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/kafka-services-tls-issuer.yaml
[kafka-helpers]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/_helpers.tpl
[kafka-cr]: https://github.com/Netcracker/qubership-kafka/blob/main/operator/charts/helm/kafka/templates/cr.yaml

## How the Chart Fills the KafkaInstance

The fields follow the MaaS `KafkaInstance` CRD (`maas.netcracker.com/v1`). The MaaS operator reads fixed Secret keys
and derives the MaaS auth type from the protocol, the SASL mechanism, and whether a credential has a client
certificate.

| CR field                                   | Value                                                         | Secret keys the operator reads       |
|--------------------------------------------|---------------------------------------------------------------|--------------------------------------|
| `address.protocol`                         | `SASL_` with SASL, then `SSL` with TLS or `PLAINTEXT`         | —                                    |
| `address.saslMechanism`                    | With SASL: `PLAIN` or `SCRAM`                                 | —                                    |
| `address.bootstrapServers`                 | Kafka bootstrap servers                                       | —                                    |
| `address.caCertSecretRef`                  | With TLS: the Kafka TLS Secret                                | `ca.crt`                             |
| `credentials.admin.credentialsSecretRef`   | With SASL: `kafka-maas-secret`                                | `admin-username`, `admin-password`   |
| `credentials.client.credentialsSecretRef`  | With SASL: `kafka-maas-secret`                                | `client-username`, `client-password` |
| `credentials.admin.clientCertSecretRef`    | With `kafka-client-tls-secret`: the Kafka TLS Secret          | `tls.crt`, `tls.key`                 |
| `credentials.client.clientCertSecretRef`   | With `kafka-client-tls-secret`                                | `tls.crt`, `tls.key`                 |

The `kafka` chart writes `kafka-client-tls-secret` only with `kafka.tls.enableTwoWaySsl: true` and its own CA, see
[mTLS](#mtls). Both roles get a certificate together or neither does. The chart skips the KafkaInstance for `SASL_SSL`
with `PLAIN` without a client certificate, because the CRD rejects it.

| Kafka                                                    | Protocol         | `admin`                    | `client`                          |
|----------------------------------------------------------|------------------|----------------------------|-----------------------------------|
| Installed, without `enableTwoWaySsl` or own CA           | `SASL_SSL`       | login                      | login                             |
| Installed, `enableTwoWaySsl` + Helm or ClusterIssuer     | `SASL_SSL`       | login + `kafka-tls-secret` | login + `kafka-client-tls-secret` |
| Installed, without `enableTwoWaySsl` or own CA           | `SSL`            | nothing                    | nothing                           |
| Installed, `enableTwoWaySsl` + Helm or ClusterIssuer     | `SSL`            | `kafka-tls-secret`         | `kafka-client-tls-secret`         |
| Installed                                                | `SASL_PLAINTEXT` | login                      | login                             |
| Installed                                                | `PLAINTEXT`      | nothing                    | nothing                           |
| External                                                 | any              | login with SASL            | login with SASL                   |

## Admin and Client Certificates

With [mTLS](#mtls), `admin` and `client` reference different certificates on purpose.

`admin` is used only by MaaS for topic operations and health checks. MaaS never returns it. It presents the broker
certificate from `kafka-tls-secret`, which the brokers, the Kafka operator, and the admin client in the broker pod
already use. No new trust is added.

`client` is returned to every application in each topic response, including the private key. It must not be the broker
certificate:

* The broker certificate holds every broker host name. Anyone with its key can serve those names, and other clients
  accept that server as the broker and send it their traffic and SASL passwords.
* A leaked key is revoked only by issuing a new broker certificate and restarting the brokers, for every application
  at once. A separate client certificate is replaced without touching the brokers.
* The broker logs and ACLs cannot tell an application from a platform component that shares the same certificate.
* The key would be copied into the configuration and memory of every application instead of staying in one Secret in
  the Kafka namespace.

`kafka-client-tls-secret` is signed by the same CA, so the broker trusts it, but has no broker host names. With SASL
the broker takes the user from the login, so the certificate only passes the mTLS check. Without SASL the user comes
from the certificate subject: `kafka-client`.

The MaaS operator stores certificates and keys without the PEM `BEGIN` and `END` lines, because client libraries add
those lines themselves. It requires one certificate in `ca.crt` and an unencrypted `tls.key`, and passes the key in
the format the Secret holds. The chart issues RSA PKCS#1 keys with both providers.

## Resources

| Resource                          | Rendered when          |
|-----------------------------------|------------------------|
| Secret `kafka-maas-secret`        | SASL is enabled        |
| Role and RoleBinding `kafka-maas` | SASL or TLS is enabled |
| KafkaInstance `kafka`             | Always                 |

The Role grants `get` on every Secret the KafkaInstance references: the MaaS Secret, the Kafka TLS Secret, and the
client certificate Secret. The RoleBinding is the same in every example:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: kafka-maas
  namespace: kafka
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: kafka-maas
subjects:
  - kind: ServiceAccount
    name: maas-service
    namespace: "maas"
```

## CA Secret

The template does not render the CA Secret. `caCertSecretRef` names an existing Secret, and MaaS reads its `ca.crt`
key. With [mTLS](#mtls), `credentials.admin.clientCertSecretRef` names the same Secret, and MaaS reads `tls.crt` and
`tls.key` from it as its own client certificate.

| Kafka     | Secret                               | Created by                                                                               |
|-----------|--------------------------------------|------------------------------------------------------------------------------------------|
| Installed | `<kafka name>-tls-secret`            | The `kafka` chart: Helm-generated, `kafka.tls.certificates`, or cert-manager Certificate |
| Installed | `kafka.tls.secretName`               | The user, when certificates are not generated                                            |
| External  | `global.externalKafka.sslSecretName` | The user                                                                                 |

`kafka-tls-secret` generated by the `kafka` chart (`global.tls.generateCerts.certProvider: helm`):

```yaml
apiVersion: v1
kind: Secret
type: kubernetes.io/tls
metadata:
  name: kafka-tls-secret
  namespace: kafka
  annotations:
    "helm.sh/resource-policy": keep
data:
  tls.crt: <base64 PEM broker certificate>
  tls.key: <base64 PEM broker private key>
  ca.crt: <base64 PEM CA certificate>
```

With `certProvider: cert-manager`, the `kafka` chart renders the `kafka-tls-certificate` `Certificate` with
`secretName: kafka-tls-secret`, and cert-manager writes the same three keys.

An external Kafka CA Secret needs only `ca.crt`, so the chart does not reference it as a client certificate:

```yaml
apiVersion: v1
kind: Secret
type: Opaque
metadata:
  name: ext-kafka-ca
  namespace: kafka
data:
  ca.crt: <base64 PEM CA certificate>
```

## Installed Kafka

Common values:

```yaml
global:
  secrets:
    kafka:
      adminUsername: admin
      adminPassword: admin-pass
      clientUsername: client
      clientPassword: client-pass
```

### SASL_SSL

Values: `global.tls.enabled: true`, `kafka.tls.enabled: true`, `kafka.tls.enableTwoWaySsl: false`.

The broker does not ask for client certificates, so neither role has one. MaaS auth type is `SCRAM` for both roles.
Applications get only the `client` credential. For brokers that require client certificates, see
[mTLS with SASL_SSL](#mtls-with-sasl_ssl).

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: kafka-maas-secret
type: Opaque
stringData:
  admin-username: "admin"
  admin-password: "admin-pass"
  client-username: "client"
  client-password: "client-pass"
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: kafka-maas
  namespace: kafka
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["kafka-maas-secret","kafka-tls-secret"]
    verbs: ["get"]
---
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SASL_SSL
    bootstrapServers:
      - "kafka.kafka:9092"
    saslMechanism: SCRAM
    caCertSecretRef:
      name: kafka-tls-secret
  credentials:
    admin:
      credentialsSecretRef:
        name: kafka-maas-secret
    client:
      credentialsSecretRef:
        name: kafka-maas-secret
```

### SASL_PLAINTEXT

Values: `global.tls.enabled: false`.

The Secret is the same as in [SASL_SSL](#sasl_ssl). The Role names only `kafka-maas-secret`.

```yaml
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SASL_PLAINTEXT
    bootstrapServers:
      - "kafka.kafka:9092"
    saslMechanism: SCRAM
  credentials:
    admin:
      credentialsSecretRef:
        name: kafka-maas-secret
    client:
      credentialsSecretRef:
        name: kafka-maas-secret
```

### SSL

Values: `global.tls.enabled: true`, `global.secrets.kafka.disableSecurity: true`.

No Secret is rendered. The Role names only `kafka-tls-secret`.

Without `kafka.tls.enableTwoWaySsl` neither role has a certificate, so MaaS and applications connect without
credentials. For brokers that require client certificates, see [mTLS with SSL](#mtls-with-ssl).

```yaml
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SSL
    bootstrapServers:
      - "kafka.kafka:9092"
    caCertSecretRef:
      name: kafka-tls-secret
  credentials:
    admin: {}
    client: {}
```

### PLAINTEXT

Values: `global.tls.enabled: false`, `global.secrets.kafka.disableSecurity: true`.

No Secret, Role, or RoleBinding is rendered.

```yaml
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: PLAINTEXT
    bootstrapServers:
      - "kafka.kafka:9092"
  credentials:
    admin: {}
    client: {}
```

## External Kafka

Common values:

```yaml
kafka:
  install: false
global:
  externalKafka:
    enabled: true
    bootstrapServers: "ext-kafka-1:9093,ext-kafka-2:9093"
```

### SASL_SSL with SCRAM

Values: `username: ext-user`, `password: ext-pass`, `enableSsl: true`, `sslSecretName: ext-kafka-ca` under
`global.externalKafka`. `saslMechanism` is unset, so it defaults to `SCRAM-SHA-512`.

Admin and client use the same external user.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: kafka-maas-secret
type: Opaque
stringData:
  admin-username: "ext-user"
  admin-password: "ext-pass"
  client-username: "ext-user"
  client-password: "ext-pass"
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: kafka-maas
  namespace: kafka
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["kafka-maas-secret","ext-kafka-ca"]
    verbs: ["get"]
---
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SASL_SSL
    bootstrapServers:
      - "ext-kafka-1:9093"
      - "ext-kafka-2:9093"
    saslMechanism: SCRAM
    caCertSecretRef:
      name: ext-kafka-ca
  credentials:
    admin:
      credentialsSecretRef:
        name: kafka-maas-secret
    client:
      credentialsSecretRef:
        name: kafka-maas-secret
```

### SASL_PLAINTEXT with PLAIN

Values: `username: ext-user`, `password: ext-pass`, `saslMechanism: PLAIN` under `global.externalKafka`.

The Secret is the same as in [SASL_SSL with SCRAM](#sasl_ssl-with-scram). The Role names only `kafka-maas-secret`.

```yaml
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SASL_PLAINTEXT
    bootstrapServers:
      - "ext-kafka-1:9093"
      - "ext-kafka-2:9093"
    saslMechanism: PLAIN
  credentials:
    admin:
      credentialsSecretRef:
        name: kafka-maas-secret
    client:
      credentialsSecretRef:
        name: kafka-maas-secret
```

### SSL without credentials

Values: `enableSsl: true`, `sslSecretName: ext-kafka-ca` under `global.externalKafka`, no username.

No Secret is rendered. The Role names only `ext-kafka-ca`.

```yaml
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SSL
    bootstrapServers:
      - "ext-kafka-1:9093"
      - "ext-kafka-2:9093"
    caCertSecretRef:
      name: ext-kafka-ca
  credentials:
    admin: {}
    client: {}
```

### Credentials from CMDB

Values: `global.cloudIntegrationEnabled: true`, `INFRA_KAFKA_ADMIN_USERNAME: cmdb-admin`,
`INFRA_KAFKA_ADMIN_PASSWORD: cmdb-admin-pass`, `INFRA_KAFKA_CLIENT_USERNAME: cmdb-client`,
`INFRA_KAFKA_CLIENT_PASSWORD: cmdb-client-pass`, `enableSsl: true`, `sslSecretName: ext-kafka-ca` under
`global.externalKafka`. `global.externalKafka.username` is unset.

SASL is enabled because the admin user from CMDB is not empty. Admin and client are different users.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: kafka-maas-secret
type: Opaque
stringData:
  admin-username: "cmdb-admin"
  admin-password: "cmdb-admin-pass"
  client-username: "cmdb-client"
  client-password: "cmdb-client-pass"
```

The Role and the KafkaInstance are the same as in [SASL_SSL with SCRAM](#sasl_ssl-with-scram).

### SASL_SSL with PLAIN

Values: `username`, `password`, `saslMechanism: PLAIN`, `enableSsl: true` under `global.externalKafka`.

Nothing is rendered. The KafkaInstance CRD rejects `SASL_SSL` with `PLAIN` unless `client` has a client certificate,
and the chart has none for applications.

## mTLS

A broker installed with `kafka.tls.enableTwoWaySsl: true` requires a client certificate on every connection. MaaS
(`admin`) presents the broker certificate. Applications (`client`) need their own, signed by a CA the broker trusts. It
must not be the broker certificate, because applications receive its key.

Set `kafka.tls.enableTwoWaySsl: true` in both the `kafka` and the `kafka-service` charts. The `kafka` chart then writes
`kafka-client-tls-secret` when it generates certificates with a CA it can sign with. The certificate has no broker host
names and is signed by the broker CA. `kafka-service` references it in `credentials.client.clientCertSecretRef` and the
broker `kafka-tls-secret` in `credentials.admin.clientCertSecretRef`:

| Broker certificate                                             | Client certificate                                                   |
|----------------------------------------------------------------|----------------------------------------------------------------------|
| Helm-generated (`certProvider: helm`)                          | Generated with the broker certificate by the same CA in one render   |
| cert-manager with `global.tls.generateCerts.clusterIssuerName` | Certificate `kafka-client-tls-certificate`, same ClusterIssuer       |
| cert-manager with the default self-signed `Issuer`             | None. Every certificate is signed by its own key                     |
| `kafka.tls.certificates` or `kafka.tls.secretName`             | None. The CA belongs to the user                                     |
| External Kafka                                                 | None. The CA belongs to the owner of the external cluster            |

Helm generates the CA and both certificates again on every upgrade. cert-manager renews each certificate with the same
CA. Without the client certificate the chart sets no certificate on either role, and applications cannot connect to a
broker that requires one.

Each role references its own `kubernetes.io/tls` Secret: `admin` the broker `kafka-tls-secret`, `client`
`kafka-client-tls-secret`. The operator reads `tls.crt` and `tls.key` from each.

### mTLS with SASL_SSL

Values: `global.tls.enabled: true`, `kafka.tls.enabled: true`, `kafka.tls.enableTwoWaySsl: true`,
`global.tls.generateCerts.certProvider: helm`.

MaaS auth type is `sslCert+SCRAM` for both roles. The broker takes the user from the SASL login, so MaaS acts as
`admin` and applications as `client`.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: kafka-maas-secret             # credentialsSecretRef of admin and client
  namespace: kafka
type: Opaque
stringData:
  admin-username: "admin"
  admin-password: "admin-pass"
  client-username: "client"
  client-password: "client-pass"
---
apiVersion: v1
kind: Secret
metadata:
  name: kafka-tls-secret              # caCertSecretRef and admin clientCertSecretRef, written by the kafka chart
  namespace: kafka
type: kubernetes.io/tls
data:
  tls.crt: <base64 PEM broker certificate>
  tls.key: <base64 PEM broker private key>
  ca.crt: <base64 PEM CA certificate>
---
apiVersion: v1
kind: Secret
metadata:
  name: kafka-client-tls-secret       # client clientCertSecretRef, written by the kafka chart
  namespace: kafka
type: kubernetes.io/tls
data:
  tls.crt: <base64 PEM client certificate>
  tls.key: <base64 PEM client private key>
  ca.crt: <base64 PEM CA certificate>
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: kafka-maas
  namespace: kafka
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["kafka-maas-secret","kafka-tls-secret","kafka-client-tls-secret"]
    verbs: ["get"]
---
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SASL_SSL
    bootstrapServers:
      - "kafka.kafka:9092"
    saslMechanism: SCRAM
    caCertSecretRef:
      name: kafka-tls-secret
  credentials:
    admin:
      credentialsSecretRef:
        name: kafka-maas-secret
      clientCertSecretRef:
        name: kafka-tls-secret
    client:
      credentialsSecretRef:
        name: kafka-maas-secret
      clientCertSecretRef:
        name: kafka-client-tls-secret
```

### mTLS with SSL

Values: `global.tls.enabled: true`, `global.secrets.kafka.disableSecurity: true`, `kafka.tls.enableTwoWaySsl: true`,
`global.tls.generateCerts.clusterIssuerName: ca-issuer`.

MaaS auth type is `sslCert` for both roles. No `kafka-maas-secret` is rendered. Without SASL the broker takes the user
from the certificate subject.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: kafka-tls-secret              # caCertSecretRef and admin clientCertSecretRef, written by the kafka chart
  namespace: kafka
type: kubernetes.io/tls
data:
  tls.crt: <base64 PEM broker certificate>
  tls.key: <base64 PEM broker private key>
  ca.crt: <base64 PEM CA certificate>
---
apiVersion: v1
kind: Secret
metadata:
  name: kafka-client-tls-secret       # client clientCertSecretRef, written by the kafka chart
  namespace: kafka
type: kubernetes.io/tls
data:
  tls.crt: <base64 PEM client certificate>
  tls.key: <base64 PEM client private key>
  ca.crt: <base64 PEM CA certificate>
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: kafka-maas
  namespace: kafka
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["kafka-tls-secret","kafka-client-tls-secret"]
    verbs: ["get"]
---
apiVersion: maas.netcracker.com/v1
kind: KafkaInstance
metadata:
  name: kafka
  namespace: kafka
spec:
  operatorNamespace: "maas"
  address:
    protocol: SSL
    bootstrapServers:
      - "kafka.kafka:9092"
    caCertSecretRef:
      name: kafka-tls-secret
  credentials:
    admin:
      clientCertSecretRef:
        name: kafka-tls-secret
    client:
      clientCertSecretRef:
        name: kafka-client-tls-secret
```
