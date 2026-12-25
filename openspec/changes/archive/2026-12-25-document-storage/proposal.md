# Proposal

## Why

The operator creates broker volume claims in several ways and grows them when the size is raised, but only the
resize-job guard (`storage/pvc-resize`) has a spec. This change records the existing volume behaviour; it changes no
code, CRD or chart parameter.

## What Changes

- Add `storage/persistent-volumes`, back-filled from:
  - docs: `docs/public/installation.md` (`kafka.storage` parameters), `docs/public/kafka-on-nfs.md`
  - code: `operator/controllers/provider/kafka_provider.go` (`NewKafkaPersistentVolumeClaimForCR`, data volume and
    node affinity), `operator/controllers/kafka/kafka_reconciler.go` (`restartBrokerAfterPVCResize`,
    `scaleBrokerForPVCResize`), `kafka` chart `values.yaml`
- `storage/pvc-resize` stays as it is.
- No integration test covers this capability, so no test is tagged.

### Differences between docs and code found while back-filling

1. With only `kafka.storage.labels` set (no volumes, no class name), the operator creates claims selected by label,
   but the broker deployment mounts an `emptyDir` because the data-volume check looks only at volumes and class
   names. Brokers then keep data on ephemeral storage while the claims stay unused. The spec does not cover the
   labels-only case; the task list asks to confirm and fix it.
2. The class name `emptyDir` is treated as "no persistent storage". The docs do not mention this value.

## Capabilities

### New Capabilities

- `storage/persistent-volumes`: Broker claims, ephemeral storage, node placement, volume expansion.

### Modified Capabilities

## Impact

- Components: Kafka operator and `kafka` chart. Behaviour only described.
- Integration tests: none; see tasks.
