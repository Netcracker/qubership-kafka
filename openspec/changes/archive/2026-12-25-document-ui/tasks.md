# Tasks

## 1. Specs

- [x] 1.1 Sync the two `ui` specs into `openspec/specs/`. Verify `openspec validate document-ui --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 No integration test covers this domain.

## 3. Resolve differences

- [ ] 3.1 Name the chart parameters `global.secrets.akhq.defaultUsername` and `defaultPassword` in `docs/public/security/akhq.md`, and fix the group name in the LDAP users example.
- [ ] 3.2 State in the deserialization docs when the config-map format applies and when `AkhqConfig` applies.

## 4. Cover scenarios without tests

- [ ] 4.1 Robot suite `ui/akhq_tests.robot` (run when AKHQ is installed): `akhq-deployment/akhq-shows-the-cluster-topics`, `akhq-authentication/anonymous-access-is-refused` and `wrong-password-is-refused` through the AKHQ REST API.
- [ ] 4.2 Robot tests for `akhq-deserialization` (create, delete, comma regex, duplicate regex, invalid Base64, configurator disabled), run only when the configurator is enabled.
- [ ] 4.3 `helm template` checks for `akhq-exposure/ingress-for-a-configured-host` and `no-exposure-without-a-host`.
- [ ] 4.4 Manual test cases for `akhq-authorization-groups` (both scenarios), `akhq-security-configuration-secret` (both scenarios) and `ldaps-trust/ldaps-server-with-an-imported-certificate`.
