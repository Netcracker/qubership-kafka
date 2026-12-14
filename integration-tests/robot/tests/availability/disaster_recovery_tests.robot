*** Settings ***
Documentation  Kafka disaster recovery in active-standby mode.
Metadata  Capability  availability

*** Test Cases ***
Deploy Kafka In Active-Standby Mode
    [Documentation]
    ...  Preconditions:
    ...  TODO: missing in CPCAP-13074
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
    [Tags]  id:KAFKA-TC-0033  manual  kafka  availability  jira:CPCAP-13074
    ...  spec:availability/disaster-recovery/site-mode/active-standby-pair-replicates
    Skip  Manual test, steps in documentation

Check Replication Between Active And Standby Side
    [Documentation]
    ...  Preconditions:
    ...  - Kafka deployed in Kubernetes cluster in active-standby mode
    ...  - AKHQ available in each kafka side
    ...  Steps:
    ...  1. Navigate to AKHQ on active side
    ...  2. Add topic with name topic1
    ...  3. Add data to topic
    ...  4. Navigate to AKHQ on standby side
    ...  5. Check topic created
    ...  Expected:
    ...  - 3. Topic and data were added
    ...  - 5. Topic successfully moved to standby side
    [Tags]  id:KAFKA-TC-0034  manual  kafka  availability  jira:CPCAP-13075
    ...  spec:availability/disaster-recovery/site-mode/active-standby-pair-replicates
    Skip  Manual test, steps in documentation

Check Topics Config Replication Via Backup Daemon
    [Documentation]
    ...  Preconditions:
    ...  TODO: missing in CPCAP-13076
    ...  Steps:
    ...  1. Check number of last backup on s3 storage
    ...  2. Create new topic
    ...  3. Launch move operation
    ...  4. Check that number of last backup changed in s3 storage
    ...  5. Check that topic restored in another kafka-cluster
    ...  Expected:
    ...  TODO: missing in CPCAP-13076
    [Tags]  id:KAFKA-TC-0035  manual  kafka  availability  jira:CPCAP-13076
    ...  spec:availability/disaster-recovery/topic-configuration-backup-mode/topics-created-on-the-old-active-side-exist-after-switchover
    Skip  Manual test, steps in documentation

Switchover For Kafka. Change Active And Standby Site
    [Documentation]
    ...  Preconditions:
    ...  TODO: missing in CPCAP-13077
    ...  Steps:
    ...  1. Perform the switchover using the SiteManager functionality or Kafka disaster recovery REST server API
    ...  2. Switch standby Kafka cluster to active mode. Run the following command from within any Kafka pod on the standby side:
    ...  curl -XPOST -H "Content-Type: application/json" kafka-disaster-recovery.kafka-service:8068/sitemanager -d '{"mode":"active"}'
    ...  3. Switch active Kafka cluster to standby mode. Run the following command from within any Kafka pod on the active side:
    ...  curl -XPOST -H "Content-Type: application/json" kafka-disaster-recovery.kafka-service:8068/sitemanager -d '{"mode":"standby"}'
    ...  (kafka-service is the OpenShift/Kubernetes project/namespace of the Kafka cluster side)
    ...  4. Add topic2 to active now kafka
    ...  5. Check topic on standby side
    ...  Expected:
    ...  - 2. Mode changed to active. KMM pod deleted
    ...  - 3. Mode changed to standby. KMM pod created
    ...  - 5. Topic moved
    [Tags]  id:KAFKA-TC-0036  manual  kafka  availability  jira:CPCAP-13077
    ...  spec:availability/disaster-recovery/switchover/switchover-waits-for-replication
    ...  spec:availability/disaster-recovery/site-mode/mirror-maker-is-stopped-on-the-active-side
    Skip  Manual test, steps in documentation
