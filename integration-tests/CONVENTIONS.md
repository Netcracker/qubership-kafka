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
    [Tags]    id:KAFKA-TC-0001    domain:topic-management    kafka    kafka_crud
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
| --- | --- | --- |
| `id:KAFKA-TC-NNNN` | Exactly one | `id:KAFKA-TC-0042` |
| `manual` | On manual test cases only | `manual` |
| `pipeline` | On test cases covered by e2e deployment pipelines only; never together with `manual` | `pipeline` |
| `domain:<domain>` | Exactly one per test case: the suite's domain from `Metadata Capability`, written exactly as in `config.yaml` | `domain:availability`, `domain:security`, `domain:topic-management` |
| Area and feature tags | As today | `kafka`, `kafka_crud`, `backup`, `full_backup` |
| `spec:<domain>/<capability>/<requirement-slug>/<scenario-slug>` | Once the spec exists; one per scenario the test covers | `spec:configuration/native-config/precedence-of-environmentvariables-over-config/environmentvariables-wins-over-config-for-the-same-kafka-property` |
| `deprecated` | On test cases kept only for history; see [Deprecated test cases](#deprecated-test-cases) | `deprecated` |
| `jira:<JIRA-KEY>` | Optional, for test cases migrated from Jira | `jira:QA-913` |

Run selections such as smoke or full are defined as profiles over area tags, not as tags on tests.

Tags are lowercase `snake_case`. The `key:value` form is used only for `id:`, `domain:`, `spec:` and `jira:`, plus
`test:retry(N)`, which the RetryFailed listener reads to rerun a flaky test.

**Slug rule for `spec:` tags:**

1. Take the requirement or scenario name and lowercase it.
2. Replace every run of characters other than `a-z` and `0-9` with one hyphen.
3. Trim hyphens at both ends.

For example, `Invalid entry is skipped; valid entries still applied` becomes
`invalid-entry-is-skipped-valid-entries-still-applied`.

## Verification

Run the tag check after adding or changing tests or specs, and fix every error it prints:

```sh
pip install robotframework
python3 .github/scripts/check_test_tags.py
```

It checks that:

- every test has exactly one `id:KAFKA-TC-NNNN` tag, and no ID is used twice;
- every test has exactly one domain tag, the one of its suite's `Metadata Capability`;
- every suite's `Metadata Capability` is a domain or an existing spec;
- tags are lowercase `snake_case` (the domain after `domain:` is kebab-case), `key:value` tags use only the keys above, and `jira:` tags look like
  `jira:QA-913`;
- no test is both `manual` and `pipeline`, and those tests have `Steps:` and `Expected:` in `[Documentation]`
  and `Skip` as their body;
- every `spec:` tag names a spec, requirement and scenario that exists.

Scenarios are looked up in `openspec/specs/` and in the delta specs of active changes (not under
`openspec/changes/archive/`), so a test can link to a scenario its change adds before the change is archived. Once a
change that removes or renames a scenario is archived, tests that still link to the old name fail.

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
    [Tags]    id:KAFKA-TC-0207    manual    kafka    kafka_ha    jira:QA-913
    Skip    Manual test, steps in documentation
```

- **In regular runs:** run with `--skip manual`. Manual cases then show as SKIP, so reports list every case.
- **To execute them:** a tester runs `robot -i manual`.

## Pipeline test cases

Pipeline cases are scenarios checked by the e2e deployment pipelines (clean install, upgrade, migration),
not by Robot. They are recorded in the suite of their domain so every case has an ID and shows in reports.
They use the same full `[Documentation]` block as manual cases, the `pipeline` tag instead of `manual`,
and `Skip` as the body.

```robot
Clean Install Of Latest Sprint Release
    [Documentation]
    ...    Release: [LATEST_SPRINT]
    ...    Steps:
    ...    1. Run the clean install pipeline job for the release
    ...    2. Check pods
    ...    Expected:
    ...    - Job finished SUCCESS
    ...    - All pods are running and ready
    [Tags]    id:KAFKA-TC-0208    pipeline    domain:lifecycle    kafka    jira:QA-914
    Skip    Covered by e2e pipeline
```

- **In regular runs:** run with `--skip pipeline` (together with `--skip manual`).
- **To list them:** `robot -i pipeline --dryrun`.

## Deprecated test cases

A test case whose scheme is no longer used is kept, not deleted, so its ID is never reused and the history of
what was once checked stays readable. Mark it as follows:

```robot
Check Replication Between Active And Standby Side
    [Documentation]
    ...    DEPRECATED: kept for history. <what it covered> is not used and is not recommended.
    ...    <what covers the supported behaviour instead, by test ID>
    [Tags]    id:KAFKA-TC-0034    manual    deprecated    kafka    domain:availability
    Skip    Deprecated, kept for history: <reason>
```

- The `DEPRECATED:` note comes first in `[Documentation]`, says why the scheme is not recommended, and points at
  the cases that cover the supported behaviour instead.
- Keep `manual` (or `pipeline`) and `Skip` as the body, so the case is skipped in regular runs. The `Steps:` and
  `Expected:` block may be dropped or kept as it was; the note replaces it, and the tag check asks a deprecated
  case for the note instead of the block.
- Carry no `spec:` tag: a deprecated case describes behaviour no spec requires any more.
- Never reuse the ID and never renumber the remaining cases.
- When the behaviour becomes actual again, or the case is adopted for a supported scheme, drop the `deprecated`
  tag and the note, rename it if its subject changed, and give it the `spec:` tag of what it now covers, keeping
  its ID and `jira:` tag.
