# Proposal

## Why

Kafka Mirror Maker 2 replication between datacenters and the `KmmConfig` configurator exist and have unit tests in
the operator, but no spec describes them and no integration test covers them. This change records the existing
behaviour; it changes no code, CRD or chart parameter.

## What Changes

- Add two specs to the `replication` domain, back-filled from:
  - docs: `docs/public/replication.md`, `docs/public/kmmConfigurator.md`, `docs/public/installation.md`
    (Mirror Maker parameters)
  - code: `operator/controllers/provider/mirror_maker_provider.go`,
    `operator/controllers/kafkaservice/mirror_maker_reconciler.go`, `operator/controllers/kmmconfig/`,
    `operator/api/v1/kmmconfig_types.go`, `mirror-maker/docker/docker-entrypoint.sh`,
    `mirror-maker/kafka-mm2-extension`, `kafka-service` chart values and `templates/cr.yaml`
- No automated integration test exists for this domain. The manual case `KAFKA-TC-0062` covers replication between two independent Kafka clusters; the task list asks for the rest.

### Differences between docs and code found while back-filling

1. The docs give the header filter class as `com.qubership.kafka.mirror.extension.HeaderFilter`
   (`replication.md`, `kmmConfigurator.md`). The extension ships `com.netcracker.kafka.mirror.extension.HeaderFilter`
   and `org.qubership.kafka.mirror.extension.HeaderFilter`; no `com.qubership` class exists. The spec names the
   transformation without a package.
2. `replication.md` shows `topics.blacklist` with cluster prefixes only. The operator also excludes internal topics
   (`.*\..*-internal`, `.*\..*\.internal`) and topics starting with `__`.
3. `mirrorMaker.repeatedReplication`, `refreshTopicsIntervalSeconds` and `refreshGroupsIntervalSeconds` are used by
   the chart and documented in `replication.md`, but are missing from `values.yaml`.
4. Deleting a `KmmConfig` leaves its topics and transformations in the KMM configuration. The docs do not say so.
   The spec records this behaviour.

## Capabilities

### New Capabilities

- `replication/mirror-maker`: Deployment per region, cluster connections, replication flows, streaming to an
  external Kafka, topic naming, repeated replication, properties from environment variables, message
  transformations.
- `replication/kmm-configurator`: `KmmConfig` scope, datacenter checks, topic merge, transformations, deletion.

### Modified Capabilities

## Impact

- Components: operator in `kafkaservice` mode, Mirror Maker image, `kafka-service` chart. Behaviour only described.
- Integration tests: the new suite `replication/mirror_maker_tests.robot` holds the manual case `KAFKA-TC-0062`; the rest are in the tasks.
