# Spec

## Purpose

Applications deployed across two datacenters need the same topics in each of them, and data produced in this
system often has to be streamed out to a Kafka cluster that belongs to someone else. Kafka Mirror Maker 2 (KMM),
installed by the `kafka-service` chart, copies topics and messages between exactly two Kafka clusters - this
installation's local cluster and one other cluster - whether both are managed here or the other is external. KMM
does not support replicating between more than two clusters. The operator builds its configuration from the
`mirrorMaker` parameters.

## Requirements

### Requirement: Mirror Maker deployment

`mirrorMaker.clusters` SHALL list exactly two clusters: this installation's local cluster and the one other cluster
it replicates with. With `mirrorMaker.install: true` (default `false`), the operator SHALL write the KMM
configuration to a config map and create one Deployment and Service named `<cluster>-<KafkaService name>-mirror-maker`.
When `mirrorMaker.regionName` is set, it SHALL create the deployment only for the cluster with that name; otherwise
it SHALL create one for each of the two clusters. A change of the KMM configuration or of its secret SHALL roll out
the deployments again.

#### Scenario: Region deployment runs only for its own cluster

- **WHEN** KMM is installed with both clusters and `regionName` naming one of them
- **THEN** exactly one KMM deployment exists, for the named cluster

#### Scenario: Changed configuration restarts Mirror Maker

- **WHEN** the KMM configuration changes
- **THEN** the KMM pods are recreated with the new configuration

### Requirement: Cluster connections

Each of the two entries of `mirrorMaker.clusters` SHALL define a cluster by `name` and `bootstrapServers`. When
`username` and `password` are set, KMM SHALL authenticate with SASL using `saslMechanism` (SCRAM or PLAIN). When
`enableSsl` is `true`, KMM SHALL connect with TLS, trusting the certificates in `sslSecretName`.

#### Scenario: Mirror Maker connects to a TLS cluster with SCRAM

- **WHEN** a cluster entry has credentials, `saslMechanism: SCRAM-SHA-512`, `enableSsl: true` and a CA secret
- **THEN** KMM connects to that cluster and replicates its topics

#### Scenario: Unreachable cluster does not stop the local deployment

- **WHEN** the other cluster's `bootstrapServers` cannot be reached
- **THEN** the local KMM deployment keeps running and the failure is visible in its container log

### Requirement: Replication flows

The configuration SHALL list both clusters. When `regionName` is set, it SHALL set `target.dc` to the region and
define a flow from the other cluster to the region; otherwise it SHALL define a flow in each direction between the
two clusters. Flows SHALL be enabled only when `mirrorMaker.replicationFlowEnabled` is `true` (default `false`) or
`global.disasterRecovery.mirrorMakerReplication.enabled` is `true`, a parameter kept for compatibility although
Mirror Maker is no longer a supported disaster recovery option (see `availability/disaster-recovery`). Which source
sets the topics and transformations for those flows is defined by `Topic selection source`.

#### Scenario: Region receives topics from other clusters

- **WHEN** replication flows are enabled with `regionName` set and a topic matching `topicsToReplicate` is written in
  the other cluster
- **THEN** the topic and its messages appear in the region's cluster

#### Scenario: Flows are disabled by default

- **WHEN** KMM is installed without `replicationFlowEnabled` and without `mirrorMakerReplication.enabled`
- **THEN** every flow in the configuration is disabled and no topic is copied

### Requirement: Topic selection source

`mirrorMaker.topicsToReplicate` and `KmmConfig` SHALL NOT both drive the topic list at once. When
`operator.kmmConfiguratorEnabled` is `false` (default), the operator SHALL write `mirrorMaker.topicsToReplicate`
into the KMM configuration as the topics to replicate, and SHALL apply `mirrorMaker.transformation` to every
enabled flow. When `operator.kmmConfiguratorEnabled` is `true`, the operator SHALL ignore
`mirrorMaker.topicsToReplicate` and `mirrorMaker.transformation`; topics and transformations SHALL come only from
`KmmConfig` resources (see `replication/kmm-configurator`), and the operator SHALL NOT overwrite the KMM config map
from the Helm Mirror Maker parameters on reconcile.

#### Scenario: topicsToReplicate is used when the configurator is off

- **WHEN** `operator.kmmConfiguratorEnabled` is `false` and `mirrorMaker.topicsToReplicate` names a topic
- **THEN** that topic list is written into the KMM configuration

#### Scenario: topicsToReplicate is ignored when the configurator is on

- **WHEN** `operator.kmmConfiguratorEnabled` is `true` and `mirrorMaker.topicsToReplicate` is also set
- **THEN** the KMM configuration does not take its topic list from `topicsToReplicate`; only `KmmConfig` resources
  add topics

### Requirement: Streaming to an external Kafka

A cluster entry of `mirrorMaker.clusters` MAY name a Kafka cluster that this installation does not manage, so that
data produced here can be streamed to a consumer's own Kafka. With KMM installed next to the source cluster,
`mirrorMaker.regionName` naming the external cluster and `mirrorMaker.replicationFlowEnabled: true`, the
configuration SHALL define a single flow from the local cluster to the external one, carrying only the topics
selected by `Topic selection source`, and no others. Each side SHALL be reached
with the credentials and TLS settings of its own cluster entry (see `Cluster connections`). The external cluster
SHALL need no component of this installation, and it is unrelated to the `global.externalKafka` parameters of
`connectivity/external-kafka`, which replace the Kafka that the supplementary services work with.

#### Scenario: Listed topics reach the external cluster

- **WHEN** KMM is installed with a local source cluster entry and an external target entry, flows enabled and
  `topicsToReplicate` naming a topic of the local cluster
- **THEN** messages produced to that topic appear in the external cluster, under the name given by
  `Replicated topic names`

#### Scenario: Unlisted topic stays local

- **WHEN** messages are produced to a local topic that `topicsToReplicate` does not name
- **THEN** no such topic appears in the external cluster

### Requirement: Replicated topic settings

KMM internal and replicated topics SHALL be created with replication factor `mirrorMaker.replicationFactor`
(default 3). `tasks.max` SHALL default to the replica count of the KMM deployment. The topic and group lists SHALL
be refreshed every `mirrorMaker.refreshTopicsIntervalSeconds` and `mirrorMaker.refreshGroupsIntervalSeconds`
seconds (both default 5). ACLs SHALL NOT be synchronized between clusters. KMM SHALL never delete topics in a
target cluster.

#### Scenario: Replicated topic gets the configured replication factor

- **WHEN** a topic is replicated with `mirrorMaker.replicationFactor` left at its default
- **THEN** the replicated topic in the target cluster has replication factor 3

#### Scenario: ACLs are not replicated

- **WHEN** a source topic has ACLs and is replicated
- **THEN** the target cluster has no ACL for the replicated topic

### Requirement: Replicated topic names

When `mirrorMaker.replicationPrefixEnabled` is `true` (default) and `mirrorMakerReplication.enabled` is `false`, a
replicated topic SHALL be named `<source cluster>.<topic>`. Otherwise KMM SHALL use the identity replication policy and
keep the source topic name.

#### Scenario: Replicated topic gets the source prefix

- **WHEN** topic `orders` is replicated from cluster `dc2` with the default prefix setting
- **THEN** the target cluster has topic `dc2.orders`

#### Scenario: Replicated topic keeps its name without prefix

- **WHEN** `replicationPrefixEnabled` is `false` and topic `orders` is replicated
- **THEN** the target cluster has topic `orders`

### Requirement: Repeated replication

When `mirrorMaker.repeatedReplication` is `false` (default), KMM SHALL NOT replicate topics whose names start with a
cluster prefix (`<cluster>.`), internal topics and topics starting with `__`, so that a topic replicated from the
other cluster is not copied straight back to it. When it is `true`, these topics SHALL NOT be excluded.

#### Scenario: Replicated topic is not replicated back

- **WHEN** cluster `dc1` has topic `dc2.orders` replicated from `dc2` and repeated replication is off
- **THEN** `dc2.orders` is not copied back from `dc1` to `dc2`

#### Scenario: Repeated replication can be enabled

- **WHEN** cluster `dc1` has topic `dc2.orders` and `mirrorMaker.repeatedReplication` is `true`
- **THEN** `dc1.dc2.orders` appears in `dc2`

### Requirement: Mirror Maker properties from environment variables

Native property names in `mirrorMaker.config` are covered by `configuration/native-config`. A container variable
`CONF_<NAME>` SHALL set property `<name>`, `<CLUSTER>_CONF_<NAME>` SHALL set `<cluster>.<name>`, and
`<SOURCE>_<TARGET>_CONF_<NAME>` SHALL set `<source>-><target>.<name>`, with `_` turned into `.` and names lowercased.

#### Scenario: Flow property from an environment variable

- **WHEN** `mirrorMaker.environmentVariables` contains `SOURCE_TARGET_CONF_EMIT_HEARTBEATS_ENABLED=false`
- **THEN** the effective KMM configuration has `source->target.emit.heartbeats.enabled = false`

### Requirement: Message transformations

`mirrorMaker.transformation` SHALL add Kafka Connect single message transformations and predicates to every enabled
flow, when the KMM configurator is disabled. The placeholder `${replication_prefix}` in their parameters SHALL be
replaced by `<source cluster>.` when prefixed names are used and by an empty string otherwise. The KMM image SHALL
provide the transformation `HeaderFilter`, which includes or excludes (`filter.type`) records that carry any of the
listed headers (`key` or `key=value`) on the listed topics or topic regexes.

#### Scenario: Records with an excluded header are not replicated

- **WHEN** a `HeaderFilter` with `filter.type: exclude` and header `heartbeat` is configured for a topic, and records
  with and without that header are written
- **THEN** only the records without the header reach the target cluster

#### Scenario: Include filter keeps only matching records

- **WHEN** a `HeaderFilter` with `filter.type: include` and header `keep` is configured for a topic, and records with
  and without that header are written
- **THEN** only the records carrying the header reach the target cluster

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- `mirrorMaker.repeatedReplication`, `mirrorMaker.refreshTopicsIntervalSeconds` and
  `mirrorMaker.refreshGroupsIntervalSeconds` are read by the chart and documented, but are missing from
  `values.yaml`, so they are not discoverable from the chart's own defaults.
- `docs/public/replication.md` and `docs/public/kmmConfigurator.md` give the header filter class as
  `com.qubership.kafka.mirror.extension.HeaderFilter`. The extension ships
  `com.netcracker.kafka.mirror.extension.HeaderFilter` and `org.qubership.kafka.mirror.extension.HeaderFilter`; no
  `com.qubership` class exists.
