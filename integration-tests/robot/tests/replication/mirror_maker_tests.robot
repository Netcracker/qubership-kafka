*** Settings ***
Documentation  Kafka Mirror Maker replication between Kafka clusters.
Metadata  Capability  replication/mirror-maker

*** Test Cases ***
Check Replication Between Two Independent Kafka Clusters
    [Documentation]
    ...  Preconditions:
    ...  - Two independent Kafka clusters, neither of them a disaster recovery side of the other
    ...  - Kafka Mirror Maker installed next to the source cluster with `mirrorMaker.install: true`,
    ...    both clusters listed in `mirrorMaker.clusters` with their bootstrap servers and credentials,
    ...    `mirrorMaker.regionName` naming the target cluster and `mirrorMaker.replicationFlowEnabled: true`
    ...  - `mirrorMaker.topicsToReplicate` names topic2, or the KMM configurator selects it
    ...  - AKHQ available for each cluster
    ...  Steps:
    ...  1. Navigate to AKHQ of the source cluster
    ...  2. Add topic with name topic2
    ...  3. Add data to topic2
    ...  4. Add a second topic that `topicsToReplicate` does not name and add data to it
    ...  5. Navigate to AKHQ of the target cluster
    ...  6. Check topic2 and its data
    ...  7. Check the topic from step 4
    ...  Expected:
    ...  - 3. Topic and data were added in the source cluster
    ...  - 6. topic2 exists in the target cluster with the same data, named `<source cluster>.topic2` with the
    ...    default `mirrorMaker.replicationPrefixEnabled`, or topic2 when the prefix is disabled
    ...  - 7. The topic from step 4 does not exist in the target cluster
    [Tags]  id:KAFKA-TC-0062  manual  kafka  domain:replication  mirror_maker
    ...  spec:replication/mirror-maker/replication-flows/region-receives-topics-from-other-clusters
    Skip  Manual test, steps in documentation
