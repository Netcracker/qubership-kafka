# Tasks

## 1. Spec

- [x] 1.1 Sync `messaging/produce-consume` into `openspec/specs/`. Verify `openspec validate document-messaging --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 Set `Metadata Capability` of `messaging/consumer_producer_tests.robot` to `messaging/produce-consume` and tag `KAFKA-TC-0019` with `produce-and-consume/produced-message-is-consumed`.

## 3. Cover scenarios without tests

- [ ] 3.1 Automated test for `client-endpoint/client-bootstraps-through-the-common-service`: check that the metadata returned through the common service lists every broker.
- [ ] 3.2 Automated test for `client-endpoint/per-broker-service-reaches-one-broker`.
- [ ] 3.3 Automated test for `produce-and-consume/messages-produced-before-the-consumer-started-are-read`.
- [ ] 3.4 Tag the existing missing-topic test with `produce-and-consume/produce-to-a-missing-topic-fails` as well as the `topic-lifecycle` scenario it already covers (see `document-topic-lifecycle` task 3.1).
