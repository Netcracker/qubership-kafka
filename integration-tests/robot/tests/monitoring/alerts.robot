*** Variables ***
${KAFKA_SERVICE_NAME}               %{KAFKA_HOST}
${KAFKA_OS_PROJECT}                 %{KAFKA_OS_PROJECT}
${KAFKA_IS_DEGRADED_ALERT_NAME}     KafkaIsDegradedAlert
${KAFKA_IS_DOWN_ALERT_NAME}         KafkaIsDownAlert
${ALERT_RETRY_TIME}                 10min
${ALERT_RETRY_INTERVAL}             10s

*** Settings ***
Metadata  Capability  monitoring/alerts
Resource  ../shared/keywords.robot
Library  MonitoringLibrary  host=%{PROMETHEUS_URL}
...                         username=${PROMETHEUS_USER}
...                         password=${PROMETHEUS_PASSWORD}
Library     RetryFailed
Test Teardown    Run Keyword If Test Failed    Sleep    10s

*** Keywords ***
Check That Prometheus Alert Is Active
    [Arguments]    ${alert_name}

    ${res}=  Run Keyword And Ignore Error  Get Alert Status  ${alert_name}  ${KAFKA_OS_PROJECT}
    ${status}=  Set Variable    ${res[1]}
    Run Keyword If  "${status}" == ""  Fail  Cannot retrieve alert status
    Should Be Equal As Strings  ${status}  pending

Check That Prometheus Alert Is Inactive
    [Arguments]    ${alert_name}
    ${res}=  Run Keyword And Ignore Error  Get Alert Status  ${alert_name}  ${KAFKA_OS_PROJECT}
    ${status}=  Set Variable  ${res[1]}
    Run Keyword If  "${status}" == "" or "${status}" == "ERROR"
    ...  Fail  Could not retrieve alert status for ${alert_name}
    Run Keyword If    "${status}" == "pending"    Pass Execution    Alert ${alert_name} still pending
    Should Be Equal As Strings    ${status}    inactive

Check That Kafka Broker Is Up
    [Arguments]  ${service_name}
    ${replicas}=  Get Active Deployment Entities Count For Service  ${KAFKA_OS_PROJECT}  ${service_name}
    Run keyword if  "${replicas}" == "0"
    ...  Scale Up Deployment Entities By Service Name  ${service_name}  ${KAFKA_OS_PROJECT}  replicas=1  with_check=True
    Sleep  90s


*** Test Cases ***
Kafka Is Degraded Alert
    [Tags]  id:KAFKA-TC-0005  domain:monitoring  kafka  prometheus  kafka_prometheus_alert  kafka_is_degraded_alert  test:retry(3)  jira:CPCAP-13068
    ...  spec:monitoring/alerts/cluster-availability-alerts/one-broker-down-raises-the-degraded-alert
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Inactive  ${KAFKA_IS_DEGRADED_ALERT_NAME}
    ${replicas}=  Get Active Deployment Entities Count For Service  ${KAFKA_OS_PROJECT}  ${KAFKA_SERVICE_NAME}
    Pass Execution If  ${replicas} < 3  Kafka cluster has less than 3 brokers
    Scale Down Deployment Entities By Service Name  ${KAFKA_SERVICE_NAME}-1  ${KAFKA_OS_PROJECT}
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Active  ${KAFKA_IS_DEGRADED_ALERT_NAME}
    Scale Up Deployment Entities By Service Name  ${KAFKA_SERVICE_NAME}-1  ${KAFKA_OS_PROJECT}  replicas=1
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Inactive  ${KAFKA_IS_DEGRADED_ALERT_NAME}
    [Teardown]  Check That Kafka Broker Is Up  ${KAFKA_SERVICE_NAME}-1

Kafka Is Down Alert
    [Tags]  id:KAFKA-TC-0006  domain:monitoring  kafka  prometheus  kafka_prometheus_alert  kafka_is_down_alert  test:retry(3)  jira:CPCAP-13068
    ...  spec:monitoring/alerts/cluster-availability-alerts/all-brokers-down-raise-the-down-alert
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Inactive  ${KAFKA_IS_DOWN_ALERT_NAME}
    ${replicas}=  Get Active Deployment Entities Count For Service  ${KAFKA_OS_PROJECT}  ${KAFKA_SERVICE_NAME}
    Pass Execution If  ${replicas} < 3  Kafka cluster has less than 3 brokers
    Scale Down Deployment Entities By Service Name  ${KAFKA_SERVICE_NAME}  ${KAFKA_OS_PROJECT}
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Active  ${KAFKA_IS_DOWN_ALERT_NAME}
    Scale Up Deployment Entities By Service Name  ${KAFKA_SERVICE_NAME}  ${KAFKA_OS_PROJECT}  replicas=1
    Wait Until Keyword Succeeds  ${ALERT_RETRY_TIME}  ${ALERT_RETRY_INTERVAL}
    ...  Run Keyword And Return Status
    ...  Check That Prometheus Alert Is Inactive  ${KAFKA_IS_DOWN_ALERT_NAME}
    [Teardown]  Check That Kafka Broker Is Up  ${KAFKA_SERVICE_NAME}
