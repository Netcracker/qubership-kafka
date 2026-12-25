# Proposal

## Why

External client access to brokers and the use of the supplementary services with a managed Kafka (Amazon MSK,
Aiven) exist, but no spec describes them and no integration test covers them. This change records the existing
behaviour; it changes no code, CRD or chart parameter.

## What Changes

- Add two specs to the `connectivity` domain, back-filled from:
  - docs: `docs/public/external-access.md`, `docs/public/managed/amazon.md`, `docs/public/managed/aiven.md`
  - code: `operator/controllers/kafka/kafka_reconciler.go` (`checkParamsForExternalAccess`),
    `operator/controllers/provider/kafka_provider.go` (`EXTERNAL_HOST_NAME`, `EXTERNAL_PORT`),
    `kafka` chart `templates/external-services.yaml`, `kafka-service` chart `global.externalKafka` and
    `templates/service_monitor_jmx_exporter.yaml`, integration test `tags_exclusion.py` files
- The client endpoint inside the cluster is already in `messaging/produce-consume`; it is not repeated here.
- No integration test exists for this domain, so no test is tagged.

### Differences between docs and code found while back-filling

1. `docs/public/external-access.md` describes manual NodePort and LoadBalancer services, but does not say that
   `kafka.createExternalServices` creates NodePort services only, and only when `kafka.externalPorts` is set.
2. The docs do not say that the operator rejects host name or port lists whose length differs from the broker count.

## Capabilities

### New Capabilities

- `connectivity/external-access`: External listener addresses and generated NodePort services.
- `connectivity/external-kafka`: Supplementary services connected to a Kafka the operator does not manage.

### Modified Capabilities

## Impact

- Components: Kafka operator, `kafka` and `kafka-service` charts. Behaviour only described.
- Integration tests: none exist for this domain; see tasks.
