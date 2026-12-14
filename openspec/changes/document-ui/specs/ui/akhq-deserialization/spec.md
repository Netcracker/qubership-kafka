# Spec Delta

## Purpose

Protobuf-encoded messages are unreadable in AKHQ without the matching descriptor, so support staff cannot inspect
the topics that matter most. Applications register Protobuf descriptors with the `AkhqConfig` custom resource
(`netcracker.com/v1`) so that AKHQ shows Protobuf messages in readable form, without an administrator editing
AKHQ's configuration for them.

## ADDED Requirements

### Requirement: AkhqConfig processing scope

The operator SHALL process `AkhqConfig` resources only when `operator.akhqConfigurator.enabled` is `true` (default
`false`) and AKHQ is installed.

#### Scenario: AkhqConfig is ignored when the configurator is disabled

- **WHEN** `operator.akhqConfigurator.enabled` is `false` and an `AkhqConfig` is created
- **THEN** AKHQ's deserialization configuration does not change and the resource status is not set

### Requirement: AkhqConfig processing

Each entry of `spec.configs` SHALL map `topic-regex` to the value type `message-type`, the optional key type
`key-type` and the descriptor `descriptor-file-base64`. Commas in `topic-regex` SHALL be read as alternatives
(`|`). Creating, changing or deleting a resource SHALL add, update or remove its entries in AKHQ's
deserialization configuration, and `status.isProcessed` SHALL be `true` after processing.

#### Scenario: Protobuf messages become readable

- **WHEN** an `AkhqConfig` maps a topic to its message type and descriptor
- **THEN** after AKHQ reloads its configuration, messages of that topic are shown decoded

#### Scenario: Comma in the topic regex matches either topic

- **WHEN** an `AkhqConfig` entry has `topic-regex` `orders,invoices`
- **THEN** messages of both `orders` and `invoices` are decoded with that entry's message type

#### Scenario: Deleted AkhqConfig removes its entries

- **WHEN** a processed `AkhqConfig` is deleted
- **THEN** its topic mappings are no longer in AKHQ's deserialization configuration

### Requirement: AkhqConfig validation

An `AkhqConfig` SHALL be invalid, with `status.isInvalid` `true` and the problem in `status.problemConfigs`, when two
entries have the same `topic-regex` or a descriptor is not valid Base64. An invalid resource SHALL NOT change the
deserialization configuration.

#### Scenario: Duplicate topic regex is rejected

- **WHEN** an `AkhqConfig` has two entries with the same `topic-regex`
- **THEN** the resource is marked invalid and the configuration is unchanged

#### Scenario: Invalid Base64 descriptor is rejected

- **WHEN** an `AkhqConfig` entry has a `descriptor-file-base64` that is not valid Base64
- **THEN** the resource is marked invalid, `status.problemConfigs` names that entry, and the configuration is
  unchanged

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- `docs/public/akhq-protobuf-deserialization.md` documents a config-map format with `key-message-type` and
  `value-message-type`, while `AkhqConfig` uses `key-type` and `message-type`. These are two different mechanisms
  and the documentation does not say which one applies when. Only the `AkhqConfig` mechanism is specified here.
