*** Settings ***
Documentation  Kafka service with TLS.
Metadata  Capability  security

*** Test Cases ***
Clean Install Latest Sprint TLS ZooKeeper TLS
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Preconditions:
    ...  - ZooKeeper is deployed with TLS enabled (via cert-manager)
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/cleaninstall/fullredeploy.Infrastructure
    ...  2. Go - Build with parameters
    ...  3. Set parameters from integration-tests/robot/tests/security/params/tls_zookeeper_tls_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1. AT passed
    [Tags]  id:KAFKA-TC-0057  pipeline  security  kafka  jira:CPCAP-13035
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint DRD TLS Secrets
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Preconditions:
    ...  - Secret with certificates is created from integration-tests/robot/tests/security/params/drd_tls_s3_ca_secret.yaml (fill in the <placeholders>)
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/cleaninstall/fullredeploy.Infrastructure
    ...  2. Go - Build with parameters
    ...  3. Set parameters from integration-tests/robot/tests/security/params/drd_tls_secrets_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    [Tags]  id:KAFKA-TC-0058  pipeline  security  kafka  jira:CPCAP-13039
    Skip  Covered by e2e pipeline

Upgrade Latest Sprint DRD TLS Certs
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure
    ...  2. Build with parameters
    ...  3. Deploy with parameters from integration-tests/robot/tests/security/params/drd_tls_certs_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  TODO: missing in CPCAP-13036
    [Tags]  id:KAFKA-TC-0059  pipeline  security  kafka  jira:CPCAP-13036
    Skip  Covered by e2e pipeline

Migration From Previous Sprint Non-TLS To Latest Sprint TLS
    [Documentation]
    ...  Release: from [PREVIOUS_SPRINT] to [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/cleaninstall/fullredeploy.Infrastructure
    ...  2. Go - Build with parameters
    ...  3. Set parameters from integration-tests/robot/tests/security/params/tls_migration_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    ...  - Certificates were generated automatically
    ...  - AT passed
    [Tags]  id:KAFKA-TC-0060  pipeline  security  kafka  jira:CPCAP-13033
    Skip  Covered by e2e pipeline
