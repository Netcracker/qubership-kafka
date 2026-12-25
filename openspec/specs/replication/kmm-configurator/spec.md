# Spec

## Purpose

Adding a topic to the Mirror Maker configuration by hand means editing a shared config map, which does not scale
across teams and cannot be expressed in an application's own deployment. Applications therefore add topics and
transformations to the Kafka Mirror Maker configuration declaratively with the `KmmConfig` custom resource
(`netcracker.com/v1`).

## Requirements

### Requirement: KmmConfig processing scope

The operator SHALL process `KmmConfig` resources only when `operator.kmmConfiguratorEnabled` is `true` (default
`false`) and Mirror Maker is installed, in the namespaces it watches. Only changes of the resource spec SHALL
trigger processing; status updates SHALL NOT. When the configurator is enabled, it is the sole source of topics and
transformations for Mirror Maker: `mirrorMaker.topicsToReplicate` and `mirrorMaker.transformation` SHALL be ignored
(see `replication/mirror-maker` `Topic selection source`).

#### Scenario: KmmConfig is ignored when the configurator is disabled

- **WHEN** `operator.kmmConfiguratorEnabled` is `false` and a `KmmConfig` is created
- **THEN** the KMM config map does not change

#### Scenario: Status update does not trigger processing

- **WHEN** only the status of a processed `KmmConfig` changes
- **THEN** the KMM config map does not change and Mirror Maker is not restarted

#### Scenario: Helm topic list does not apply alongside KmmConfig

- **WHEN** `operator.kmmConfiguratorEnabled` is `true` and `mirrorMaker.topicsToReplicate` is set
- **THEN** only `KmmConfig` resources change the flow topic lists; `topicsToReplicate` does not

### Requirement: Source and target datacenters

`spec.kmmTopics.targetDc` and `sourceDc` SHALL be comma-separated cluster names. Each target SHALL be in the config
map's `target.dc` property, or in `clusters` when `target.dc` is absent; without `targetDc`, the `target.dc` values
SHALL be used. Each source SHALL be in `clusters`; without `sourceDc`, all clusters other than the targets SHALL be
sources. When a datacenter is not allowed or no target can be resolved, the config map SHALL NOT change and the error
SHALL be reported in `status.problemTopics`. Mirror Maker supports exactly two clusters (see
`replication/mirror-maker`), so in practice `targetDc` and `sourceDc` each resolve to the one cluster that is not
the other.

#### Scenario: Targets default to the configured target datacenters

- **WHEN** a `KmmConfig` names neither `targetDc` nor `sourceDc` and the config map has `target.dc: dc1`
- **THEN** the topics are added to the flows from every other cluster to `dc1`

#### Scenario: Unknown source datacenter is reported

- **WHEN** a `KmmConfig` names a `sourceDc` that is not in `clusters`
- **THEN** the config map is unchanged and `status.problemTopics` names that datacenter

#### Scenario: Unresolvable target is reported

- **WHEN** a `KmmConfig` names no `targetDc` and the config map has no `target.dc` and no `clusters`
- **THEN** the config map is unchanged and the error is reported in `status.problemTopics`

### Requirement: Topic merge

For each source-to-target pair, the operator SHALL set `<source>-><target>.enabled = true` and merge the topics or
topic regexes of `spec.kmmTopics.topics` into `<source>-><target>.topics`, keeping the existing entries and adding
each new one once. KMM SHALL be restarted with the updated config map. `status.isProcessed` SHALL be `true` after
processing.

#### Scenario: Topics are added to an existing flow

- **WHEN** the flow `dc2->dc1` replicates `topic3` and a `KmmConfig` adds `topic1,topic2` from `dc2` to `dc1`
- **THEN** the flow is enabled with topics `topic3,topic1,topic2` and the resource is marked processed

#### Scenario: Same topic is not added twice

- **WHEN** a `KmmConfig` adds a topic the flow already replicates
- **THEN** the topic appears once in the flow's topic list

### Requirement: Transformations from KmmConfig

`spec.kmmTopics.transformation` SHALL add its transformations and predicates to each pair, with names prefixed by
`<KmmConfig name>_<namespace>_` so that resources of different applications do not overwrite each other.
`${replication_prefix}` SHALL be replaced as in the Mirror Maker transformations (see `replication/mirror-maker`).

#### Scenario: Transformation names are prefixed by resource

- **WHEN** `KmmConfig` `example` in namespace `ns` defines transformation `HeaderFilter`
- **THEN** the flow lists transformation `example_ns_HeaderFilter` with its parameters

### Requirement: KmmConfig deletion

Deleting a `KmmConfig` SHALL NOT remove its topics or transformations from the KMM configuration.

#### Scenario: Topics stay after deletion

- **WHEN** a processed `KmmConfig` is deleted
- **THEN** its topics are still in the flow's topic list

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- Deleting a `KmmConfig` leaves its topics and transformations replicating forever, with no resource left that
  records why. There is no supported way to undo a `KmmConfig` other than editing the config map by hand.
