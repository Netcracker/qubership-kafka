# Tasks

## 1. Specs

- [x] 1.1 Sync `configuration/broker-settings` into `openspec/specs/`. Verify `openspec validate document-configuration --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 `configuration/native_config/native_config_tests.robot` (capability stays `configuration/native-config`): `KAFKA-TC-0027` `native-config/native-config-map-field/kafka-properties-appear-in-server-properties-under-original-names`, `native-config/precedence-of-environmentvariables-over-config/environmentvariables-wins-over-config-for-the-same-kafka-property` and `broker-settings/properties-from-environment-variables/environment-variable-sets-a-broker-property`.

## 3. Resolve differences

- [x] 3.1 None found.

## 4. Cover scenarios without tests

- [ ] 4.1 Robot test for `built-in-broker-defaults` (both scenarios) and `rack-awareness/racks-from-an-explicit-list` (read broker configs through the Admin API; skip when racks are not set).
- [ ] 4.2 Operator unit tests for `rack-configuration-validation` (both scenarios) and `heap-size/heap-follows-the-parameter`, if not yet covered.
- [ ] 4.3 Pipeline test case for `configuration-rollout/rolling-restart-keeps-the-cluster-available` and `configuration-rollout/restart-without-rolling-update`.
- [ ] 4.4 Robot test for `properties-from-environment-variables/forced-property-is-not-overridden` (shares its redeploy with the `topic-lifecycle` task for the same behaviour; tag both scenarios on one test).
- [ ] 4.5 Pipeline or manual test case for `rack-awareness/racks-from-node-labels`.
