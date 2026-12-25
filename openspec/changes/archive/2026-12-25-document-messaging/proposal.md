# Proposal

## Why

Producing and consuming is the core behaviour of the service and is checked by the `kafka_consumer_producer`
suite, but no spec describes it. This change records the existing behaviour; it changes no code, CRD or chart
parameter.

## What Changes

- Add the spec `messaging/produce-consume`, back-filled from:
  - tests: `integration-tests/robot/tests/messaging/consumer_producer_tests.robot`
  - docs: `docs/public/architecture.md`, `docs/public/security.md` (exposed ports)
  - code: `operator/controllers/provider/kafka_provider.go` (services), `docker-kafka/4/docker-entrypoint.sh`
    (listeners)
- Link the existing test with a `spec:` tag.

## Capabilities

### New Capabilities

- `messaging/produce-consume`: Produce and consume through the client endpoint.

### Modified Capabilities

## Impact

- Components: Kafka image, operator in `kafka` mode. Behaviour only described.
- Integration tests: `messaging/consumer_producer_tests.robot` gets a `spec:` tag and its `Metadata Capability`
  becomes `messaging/produce-consume`.
- Out of scope: authentication and TLS of the client connection (`security/authentication`, `security/tls`),
  access from outside the Kubernetes cluster (`connectivity/external-access`).
