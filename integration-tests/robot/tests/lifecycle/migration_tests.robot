*** Settings ***
Documentation  Migration of Kafka from ZooKeeper to KRaft schema.
Metadata  Capability  lifecycle/kraft-migration

*** Test Cases ***
Migration Latest Sprint To KRaft Schema
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Preconditions:
    ...  - Kafka is deployed with ZooKeeper
    ...  Steps:
    ...  1. Create topic with data
    ...  2. Launch upgrade to KRaft mode with parameters from integration-tests/robot/tests/lifecycle/params/kraft_migration_values.yaml (fill in the <placeholders>)
    ...  3. Check topic created
    ...  Expected:
    ...  TODO: missing in CPCAP-13037
    [Tags]  id:KAFKA-TC-0056  pipeline  domain:lifecycle  kafka  jira:CPCAP-13037
    ...  spec:lifecycle/kraft-migration/automatic-migration/topics-survive-migration
    Skip  Covered by e2e pipeline
