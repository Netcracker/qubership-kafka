*** Settings ***
Documentation  Kafka disaster recovery in active-standby mode.
Metadata  Capability  availability

*** Test Cases ***
Deploy Kafka In Active-Standby Mode
    [Documentation]
    ...  Preconditions:
    ...  - Two Kubernetes/OpenShift clouds, one for each side, with ZooKeeper available in each (zookeeper.zookeeper-service:2181)
    ...  Steps:
    ...  1. Navigate to the Jenkins job DP.Pub.Helm_deployer
    ...  2. Go - Build with parameters
    ...  3. Set parameters:
    ...  - PROJECTS: kafka-service
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release under test
    ...  - Set CLOUD for active kafka, with parameters from integration-tests/robot/tests/availability/params/active_standby_active_values.yaml (fill in the <placeholders>)
    ...  - Set CLOUD for standby kafka, with parameters from integration-tests/robot/tests/availability/params/active_standby_standby_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    ...  - Both deploy jobs (active and standby side) finish successfully
    [Tags]  id:KAFKA-TC-0033  manual  kafka  domain:availability  jira:CPCAP-13074
    ...  spec:availability/disaster-recovery/site-mode/deployed-mode-is-reported
    Skip  Manual test, steps in documentation

Check Replication Between Active And Standby Side
    [Documentation]
    ...  DEPRECATED: kept for history. This case covers message replication between the disaster recovery sides
    ...  through Kafka Mirror Maker. That scheme is not used and is not recommended: the only supported disaster
    ...  recovery option is the topic configuration backup mode (see KAFKA-TC-0035 and KAFKA-TC-0036). Mirror
    ...  Maker replication between two independent Kafka clusters is covered by KAFKA-TC-0062.
    [Tags]  id:KAFKA-TC-0034  manual  deprecated  kafka  domain:availability  jira:CPCAP-13075
    Skip  Deprecated, kept for history: Mirror Maker is not used for disaster recovery

Check Topics Config Replication Via Backup Daemon
    [Documentation]
    ...  Preconditions:
    ...  - Two Kafka sides deployed as an active-standby pair with `global.disasterRecovery.topicsBackup.enabled`
    ...  - S3 storage configured for the backup daemon
    ...  Steps:
    ...  1. Check number of last backup on s3 storage
    ...  2. Create new topic
    ...  3. Launch move operation
    ...  4. Check that number of last backup changed in s3 storage
    ...  5. Check that topic restored in another kafka-cluster
    ...  Expected:
    ...  - 4. The number of the last backup in S3 storage has changed
    ...  - 5. The new topic exists in the other Kafka cluster
    [Tags]  id:KAFKA-TC-0035  manual  kafka  domain:availability  jira:CPCAP-13076
    ...  spec:availability/disaster-recovery/topic-configuration-backup-mode/topics-created-on-the-old-active-side-exist-after-switchover
    Skip  Manual test, steps in documentation

Switchover Changes The Active And Standby Side
    [Documentation]
    ...  Preconditions:
    ...  - Two Kafka sides deployed as an active-standby pair with `global.disasterRecovery.topicsBackup.enabled`
    ...  - Backup daemon running on the active side and scaled to 0 on the standby side
    ...  Steps:
    ...  1. Perform the switchover using the SiteManager functionality or Kafka disaster recovery REST server API
    ...  2. Switch the standby Kafka cluster to active mode. Run the following command from within any Kafka pod on the standby side:
    ...  curl -XPOST -H "Content-Type: application/json" kafka-site-manager.kafka-service:8080/sitemanager -d '{"mode":"active"}'
    ...  3. Switch the active Kafka cluster to standby mode. Run the following command from within any Kafka pod on the active side:
    ...  curl -XPOST -H "Content-Type: application/json" kafka-site-manager.kafka-service:8080/sitemanager -d '{"mode":"standby"}'
    ...  (kafka-service is the OpenShift/Kubernetes project/namespace of the Kafka cluster side)
    ...  4. Check `status.disasterRecoveryStatus` of the KafkaService resource on both sides
    ...  5. Check `GET /sitemanager` on both sides
    ...  Expected:
    ...  - 2. Mode changed to active. Backup daemon scaled up and the latest full backup restored
    ...  - 3. Mode changed to standby. Backup taken and the backup daemon then scaled to 0
    ...  - 4. `status.disasterRecoveryStatus` passes through `running` and ends as `done` on both sides
    ...  - 5. Each side reports its new mode
    [Tags]  id:KAFKA-TC-0036  manual  kafka  domain:availability  jira:CPCAP-13077
    ...  spec:availability/disaster-recovery/switchover/switchover-waits-for-a-backup-to-restore
    Skip  Manual test, steps in documentation
