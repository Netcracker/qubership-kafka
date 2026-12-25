# Proposal

## Why

AKHQ, its authentication and the `AkhqConfig` Protobuf configurator exist, but no spec describes them and no
integration test covers them. This change records the existing behaviour; it changes no code, CRD or chart
parameter.

## What Changes

- Add two specs to the `ui` domain, back-filled from:
  - docs: `docs/public/security/akhq.md`, `docs/public/protobufDeserialization.md`,
    `docs/public/akhq-protobuf-deserialization.md`
  - code: `operator/api/v1/akhqconfig_types.go`, `operator/controllers/akhqconfig/`,
    `operator/controllers/provider/akhq_provider.go`, `kafka-service` chart `akhq` values and `akhq-*` templates
- No integration test exists for this domain, so no test is tagged.

### Differences between docs and code found while back-filling

1. `docs/public/security/akhq.md` names the default credentials `DEFAULT_USER` and `AKHQ_DEFAULT_PASSWORD`; the chart
   parameters are `global.secrets.akhq.defaultUsername` and `defaultPassword`. The spec uses the chart parameters.
2. In the LDAP users example of `docs/public/security/akhq.md`, the text says `user-1` matches group `test-reader`,
   but the YAML maps it to `topic-reader`.
3. `docs/public/akhq-protobuf-deserialization.md` documents a config-map format with `key-message-type` and
   `value-message-type`; `AkhqConfig` uses `key-type` and `message-type`. The two describe different mechanisms; the
   docs do not say which one applies when.

## Capabilities

### New Capabilities

- `ui/akhq`: Deployment, exposure, authentication and LDAPS trust.
- `ui/akhq-deserialization`: `AkhqConfig` processing and validation.

### Modified Capabilities

## Impact

- Components: AKHQ image, operator in `kafkaservice` mode, `kafka-service` chart. Behaviour only described.
- Integration tests: none exist for this domain; see tasks.
