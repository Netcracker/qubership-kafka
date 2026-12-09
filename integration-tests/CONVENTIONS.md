# Integration test conventions

How test cases are identified, tagged and linked to specs. The suite catalog
(what each suite covers and when it runs) stays in `README.md`.

## Folder structure

Tests are organized by the same domains as the OpenSpec specs (the Domains list in
`openspec/config.yaml`), not by component:

```text
robot/tests/
  <domain>/                 one folder per spec domain, e.g. availability, security, backup
    <suite>.robot           suites live directly in the domain folder
    <subfolder>/<suite>.robot   optional, when suites need their own prerequisites or helpers
    tags_exclusion.py       exclusion rules for the suites in this folder
  shared/                   keywords and libraries used by all domains
```

- A suite goes in the folder of the domain its `Metadata Capability` names. The folder name is the
  domain name exactly as in `config.yaml` (`topic-management`, not `topic_management`).
- A new domain in `config.yaml` gets a matching test folder when its first suite is added.
- Suites import shared code with a relative path, for example `Resource  ../shared/keywords.robot`
  (one more `../` per subfolder level).

## Test case anatomy

```robot
*** Settings ***
Documentation    Topic creation, change and deletion.
Metadata         Capability    topic-management

*** Test Cases ***
Topic Is Created With Requested Partitions
    [Documentation]    Creating a topic with 3 partitions results in a topic with 3 partitions.
    [Tags]    id:KAFKA-TC-0001    topic_management    kafka    kafka_crud
    ...
```

- **`Metadata Capability`** (once per suite): the spec domain the suite belongs to, from the
  Domains list in `openspec/config.yaml`. When the suite's spec exists, use its full path
  (`topic-management/topic-lifecycle`).
- **Test name**: a sentence describing the behaviour.
- **`[Documentation]`**: one line saying what the test checks. Manual tests use the full block
  described in [Manual test cases](#manual-test-cases).
- **`[Tags]`**: see [Tags](#tags).

## Test case IDs

- Format: `KAFKA-TC-NNNN`, written as the tag `id:KAFKA-TC-0001`.
- Exactly one per test, unique across the repo.
- Never reused, even after the test is deleted.
- Kept when the test is renamed or moved.
- New test: highest existing number + 1.

## Tags

| Tag | Rule | Examples |
|---|---|---|
| `id:KAFKA-TC-NNNN` | Exactly one | `id:KAFKA-TC-0042` |
| `manual` | On manual test cases only | `manual` |
| Domain tag | Exactly one per test case: the suite's domain from `Metadata Capability`, with `-` written as `_` | `availability`, `security`, `topic_management` |
| Area and feature tags | As today | `kafka`, `kafka_crud`, `backup`, `full_backup` |
| `spec:<domain>/<capability>/<requirement-slug>/<scenario-slug>` | Once the spec exists; one per scenario the test covers | `spec:configuration/native-config/precedence-of-environmentvariables-over-config/environmentvariables-wins-over-config-for-the-same-kafka-property` |
| `jira:<JIRA-KEY>` | Optional, for test cases migrated from Jira | `jira:QA-913` |

Run selections such as smoke or full are defined as profiles over area tags, not as tags on tests.

Tags are lowercase `snake_case`. The `key:value` form is used only for `id:`, `spec:` and `jira:`.

**Slug rule for `spec:` tags:**
1. Take the requirement or scenario name and lowercase it.
2. Replace every run of characters other than `a-z` and `0-9` with one hyphen.
3. Trim hyphens at both ends.

For example, `Invalid entry is skipped; valid entries still applied` becomes
`invalid-entry-is-skipped-valid-entries-still-applied`.

## Manual test cases

Manual cases live in the suite they belong to, next to the automated ones.

```robot
Rolling Restart Keeps Data Available
    [Documentation]
    ...    Preconditions:
    ...    - 3 brokers, topic with replication factor 3, producer running
    ...    Steps:
    ...    1. Restart brokers one at a time
    ...    2. Watch ISR and consumer lag
    ...    Expected:
    ...    - No message loss
    ...    - ISR recovers within 5 minutes
    [Tags]    id:KAFKA-TC-0207    manual    kafka    kafka_ha    legacy:QA-913
    Skip    Manual test, steps in documentation
```

- **In regular runs:** run with `--skip manual`. Manual cases then show as SKIP, so reports list every case.
- **To execute them:** a tester runs `robot -i manual`.