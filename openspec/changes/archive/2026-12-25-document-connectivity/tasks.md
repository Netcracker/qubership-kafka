# Tasks

## 1. Specs

- [x] 1.1 Sync the two `connectivity` specs into `openspec/specs/`. Verify `openspec validate document-connectivity --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 No integration test covers this domain.

## 3. Resolve differences

- [ ] 3.1 Document in `docs/public/external-access.md` that `kafka.createExternalServices` creates NodePort services only when `kafka.externalPorts` is set, and that the counts of host names and ports must equal the broker count.

## 4. Cover scenarios without tests

- [ ] 4.1 `helm template` checks for `generated-nodeport-services` (both scenarios) and `features-limited-for-external-kafka/no-broker-jmx-service-monitor-for-external-kafka`.
- [ ] 4.2 Operator unit tests for `external-access-configuration-validation` (both scenarios) (if `checkParamsForExternalAccess` is not yet covered).
- [ ] 4.3 Pipeline or manual test cases for `external-listener-addresses` (both scenarios), `supplementary-services-work-with-an-external-kafka` and `external-kafka-connection/wrong-credentials-leave-the-services-not-ready`.
