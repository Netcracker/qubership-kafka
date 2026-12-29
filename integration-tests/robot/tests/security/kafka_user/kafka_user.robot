*** Variables ***
${KAFKA_USER_PREFIX}                kafka-user
${CONNECTION_URI_FORMAT}            connection-uri
${SCRAM_SHA_512}                    scram-sha-512
${SUCCESS_STATE}                    success
${FAILURE_STATE}                    failure
${SUCCESS_MESSAGE}                  Custom resource is successfully processed
${CHECK_RESULT_RETRY_COUNT}         30x
${CHECK_RESULT_RETRY_INTERVAL}      5s
${OPERATION_RETRY_COUNT}            3x
${OPERATION_RETRY_INTERVAL}         3s

*** Settings ***
Metadata  Capability  security/users
Library  Collections
Library  String
Resource  ../../shared/keywords.robot
Library  ../../shared/lib/KafkaUserLibrary.py  namespace=%{KAFKA_OS_PROJECT}
...                                            bootstrap_servers=%{KAFKA_USER_BOOTSTRAP_SERVERS=}
Suite Setup  Setup Configuration
Test Setup  Prepare

*** Keywords ***
Setup Configuration
    ${admin}=  Create Admin Client
    Set Suite Variable  ${admin}
    ${kafka_brokers_count}=  Get Brokers Count  ${admin}
    Set Suite Variable  ${kafka_brokers_count}

Get Configuration
    [Arguments]  ${secret_name}  ${format}=connection-properties  ${generate}=${True}
    &{secret}=  Create Dictionary  format=${format}  generate=${generate}  name=${secret_name}
    &{authentication}=  Create Dictionary  type=${SCRAM_SHA_512}  secret=${secret}
    &{authorization}=  Create Dictionary  role=namespace-admin
    &{config}=  Create Dictionary  authentication=${authentication}  authorization=${authorization}
    RETURN  ${config}

Prepare
    ${postfix}=  Generate Random String  6  [LOWER][NUMBERS]
    Set Test Variable  ${resource_name}  ${KAFKA_USER_PREFIX}-${postfix}
    Set Test Variable  ${resource_secret_name}  ${KAFKA_USER_PREFIX}-${postfix}-secret

Check Kafka User Status With Retry
    [Arguments]  ${name}  ${expected_state}
    ${status}=  Wait Until Keyword Succeeds  ${CHECK_RESULT_RETRY_COUNT}  ${CHECK_RESULT_RETRY_INTERVAL}
    ...  Check Kafka User State  ${name}  ${expected_state}
    RETURN  ${status}

Check Kafka User State
    [Arguments]  ${name}  ${expected_state}
    ${status}=  Get Kafka User Status  ${name}
    Should Be Equal  ${status['state']}  ${expected_state}
    RETURN  ${status}

Check Successful Kafka User Status
    [Arguments]  ${status}
    Should Be Equal  ${status['message']}  ${SUCCESS_MESSAGE}
    Should Be Equal  ${status['authenticationStatus']['state']}  ${SUCCESS_STATE}
    Should Be Equal  ${status['authorizationStatus']['state']}  ${SUCCESS_STATE}

Check Secret Key Reference
    [Arguments]  ${reference}  ${expected_key}  ${expected_secret_name}
    Should Be Equal  ${reference['key']}  ${expected_key}
    Should Be Equal  ${reference['name']}  ${expected_secret_name}

Get Secret Value
    [Arguments]  ${secret}  ${key}
    ${value}=  Evaluate  base64.b64decode($secret.data[$key]).decode('utf-8')  modules=base64
    RETURN  ${value}

Check Consumed Message
    [Arguments]  ${consumer}  ${topic_name}  ${message}
    ${received_message}=  Consume Message  ${consumer}  ${topic_name}
    Should Contain  ${received_message}  ${message}

Produce And Consume Message With Credentials
    [Arguments]  ${topic_name}  ${username}  ${password}
    ${producer}=  Create Kafka Producer  username=${username}  password=${password}
    ${message}=  Create Test Message
    Wait Until Keyword Succeeds  ${OPERATION_RETRY_COUNT}  ${OPERATION_RETRY_INTERVAL}
    ...  Produce Message  ${producer}  ${topic_name}  ${message}
    Close Kafka Producer  ${producer}
    ${consumer}=  Create Kafka Consumer  ${topic_name}  username=${username}  password=${password}
    Wait Until Keyword Succeeds  ${OPERATION_RETRY_COUNT}  ${OPERATION_RETRY_INTERVAL}
    ...  Check Consumed Message  ${consumer}  ${topic_name}  ${message}
    Close Kafka Consumer  ${consumer}

Create Connection Properties Secret
    [Arguments]  ${secret_name}  ${username}  ${password}
    &{metadata}=  Create Dictionary  name=${secret_name}  namespace=%{KAFKA_OS_PROJECT}
    &{data}=  Create Dictionary  username=${username}  password=${password}  sasl.mechanism=scram-sha-512  security.protocol=sasl_plaintext
    &{body}=  Create Dictionary  apiVersion=v1  kind=Secret  metadata=${metadata}  stringData=${data}
    Create Secret  %{KAFKA_OS_PROJECT}  ${body}

Cleanup Kafka User
    [Arguments]  ${name}  ${secret_name}
    Run Keyword And Ignore Error  Delete Kafka User  ${name}
    Run Keyword And Ignore Error  Delete Secret By Name  ${secret_name}  %{KAFKA_OS_PROJECT}

Cleanup Kafka User And Topic
    [Arguments]  ${name}  ${secret_name}  ${topic_name}
    Cleanup Kafka User  ${name}  ${secret_name}
    Run Keyword And Ignore Error  Delete Topic  ${admin}  ${topic_name}

*** Test Cases ***
Create And Delete Kafka User With Connection Properties
    [Tags]  id:KAFKA-TC-0063  domain:security  kafka  kafka_user  kafka_user_connection_properties
    ...  spec:security/users/generated-credentials/secret-is-generated
    ${topic_name}=  Set Variable  %{KAFKA_OS_PROJECT}-${resource_name}-topic
    &{config}=  Get Configuration  ${resource_secret_name}
    Create Kafka User  ${resource_name}  ${config}
    ${status}=  Check Kafka User Status With Retry  ${resource_name}  ${SUCCESS_STATE}
    Check Successful Kafka User Status  ${status}
    Check Secret Key Reference  ${status['authenticationStatus']['username']}  username  ${resource_secret_name}
    Check Secret Key Reference  ${status['authenticationStatus']['password']}  password  ${resource_secret_name}

    ${secret}=  Get Secret  ${resource_secret_name}  %{KAFKA_OS_PROJECT}
    ${username}=  Get Secret Value  ${secret}  username
    ${password}=  Get Secret Value  ${secret}  password
    ${bootstrap_servers}=  Get Secret Value  ${secret}  bootstrap.servers
    ${sasl_mechanism}=  Get Secret Value  ${secret}  sasl.mechanism
    Should Be Equal  ${username}  %{KAFKA_OS_PROJECT}_${resource_name}
    Should Not Be Empty  ${password}
    Should Not Be Empty  ${bootstrap_servers}
    Should Be Equal  ${sasl_mechanism}  ${SCRAM_SHA_512}

    Create Topic  ${admin}  ${topic_name}  ${kafka_brokers_count}  ${1}
    Produce And Consume Message With Credentials  ${topic_name}  ${username}  ${password}

    Delete Kafka User  ${resource_name}
    Wait Until Keyword Succeeds  ${CHECK_RESULT_RETRY_COUNT}  ${CHECK_RESULT_RETRY_INTERVAL}
    ...  Run Keyword And Expect Error  *Reason: Not Found*  Get Kafka User  ${resource_name}
    [Teardown]  Cleanup Kafka User And Topic  ${resource_name}  ${resource_secret_name}  ${topic_name}

Create Kafka User With Connection URI
    [Tags]  id:KAFKA-TC-0066  domain:security  kafka  kafka_user  kafka_user_connection_uri
    &{config}=  Get Configuration  ${resource_secret_name}  format=${CONNECTION_URI_FORMAT}
    Create Kafka User  ${resource_name}  ${config}
    ${status}=  Check Kafka User Status With Retry  ${resource_name}  ${SUCCESS_STATE}
    Check Successful Kafka User Status  ${status}
    Check Secret Key Reference  ${status['authenticationStatus']['connectionUri']}  connection-uri  ${resource_secret_name}

    ${secret}=  Get Secret  ${resource_secret_name}  %{KAFKA_OS_PROJECT}
    ${connection_uri}=  Get Secret Value  ${secret}  connection-uri
    Should Start With  ${connection_uri}  kafka://%{KAFKA_OS_PROJECT}_${resource_name}:
    Should Contain  ${connection_uri}  sasl.mechanism=${SCRAM_SHA_512}
    [Teardown]  Cleanup Kafka User  ${resource_name}  ${resource_secret_name}

Create Kafka User With Pre-Created Secret
    [Tags]  id:KAFKA-TC-0064  domain:security  kafka  kafka_user  kafka_user_pre_created_secret
    ...  spec:security/users/user-creation/user-from-a-pre-created-secret
    ${topic_name}=  Set Variable  %{KAFKA_OS_PROJECT}-${resource_name}-topic
    ${username}=  Set Variable  %{KAFKA_OS_PROJECT}_${resource_name}
    ${password}=  Generate Random String  16  [LETTERS][NUMBERS]
    Create Connection Properties Secret  ${resource_secret_name}  ${username}  ${password}

    &{config}=  Get Configuration  ${resource_secret_name}  generate=${False}
    Create Kafka User  ${resource_name}  ${config}
    ${status}=  Check Kafka User Status With Retry  ${resource_name}  ${SUCCESS_STATE}
    Check Successful Kafka User Status  ${status}
    Check Secret Key Reference  ${status['authenticationStatus']['username']}  username  ${resource_secret_name}
    Check Secret Key Reference  ${status['authenticationStatus']['password']}  password  ${resource_secret_name}

    Create Topic  ${admin}  ${topic_name}  ${kafka_brokers_count}  ${1}
    Produce And Consume Message With Credentials  ${topic_name}  ${username}  ${password}
    [Teardown]  Cleanup Kafka User And Topic  ${resource_name}  ${resource_secret_name}  ${topic_name}

Create Kafka User Without Existing Secret
    [Tags]  id:KAFKA-TC-0065  domain:security  kafka  kafka_user  kafka_user_without_secret
    ...  spec:security/users/user-creation/missing-secret-fails-the-resource
    &{config}=  Get Configuration  ${resource_secret_name}  generate=${False}
    Create Kafka User  ${resource_name}  ${config}
    ${status}=  Check Kafka User Status With Retry  ${resource_name}  ${FAILURE_STATE}
    Should Be Equal  ${status['authenticationStatus']['state']}  ${FAILURE_STATE}
    Should Contain  ${status['message']}  ${resource_secret_name}
    Should Contain  ${status['message']}  not found
    Run Keyword And Expect Error  *Not Found*  Get Secret  ${resource_secret_name}  %{KAFKA_OS_PROJECT}
    [Teardown]  Cleanup Kafka User  ${resource_name}  ${resource_secret_name}
