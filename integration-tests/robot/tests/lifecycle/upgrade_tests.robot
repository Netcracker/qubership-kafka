*** Settings ***
Documentation  Upgrade of Kafka service.
Metadata  Capability  lifecycle/upgrade

*** Test Cases ***
Upgrade From Previous Sprint To Latest Sprint
    [Documentation]
    ...  Release: from [PREVIOUS_SPRINT] to [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure.update
    ...  2. Specify parameters:
    ...  - PROJECT: the project of the deployed Kafka service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Rolling Update
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the target release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0050  pipeline  domain:lifecycle  kafka  jira:CPCAP-13030
    ...  spec:lifecycle/upgrade/rolling-upgrade/upgrade-from-an-earlier-release
    Skip  Covered by e2e pipeline

Upgrade From N1 Release To Latest Sprint
    [Documentation]
    ...  Release: from [N1_RELEASE] to [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure.update
    ...  2. Specify parameters:
    ...  - PROJECT: the project of the deployed Kafka service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Rolling Update
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the target release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0051  pipeline  domain:lifecycle  kafka  jira:CPCAP-13046
    ...  spec:lifecycle/upgrade/rolling-upgrade/upgrade-from-an-earlier-release
    Skip  Covered by e2e pipeline

Upgrade From N2 Release To Latest Sprint
    [Documentation]
    ...  Release: from [N2_RELEASE] to [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure.update
    ...  2. Specify parameters:
    ...  - PROJECT: the project of the deployed Kafka service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Rolling Update
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the target release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0052  pipeline  domain:lifecycle  kafka  jira:CPCAP-13048
    ...  spec:lifecycle/upgrade/rolling-upgrade/upgrade-from-an-earlier-release
    Skip  Covered by e2e pipeline

Upgrade Latest Sprint Diff Params
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure.update
    ...  2. Specify parameters:
    ...  - PROJECT: the project of the deployed Kafka service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Rolling Update
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the target release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/upgrade_diff_params_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0053  pipeline  domain:lifecycle  kafka  jira:CPCAP-13032
    ...  spec:lifecycle/upgrade/rolling-upgrade/upgrade-with-changed-parameters
    Skip  Covered by e2e pipeline

Upgrade From Previous Sprint To Latest Sprint S3
    [Documentation]
    ...  Release: from [PREVIOUS_SPRINT] to [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/Infrastructure.update
    ...  2. Specify parameters:
    ...  - PROJECT: the project of the deployed Kafka service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Rolling Update
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the target release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/s3_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0054  pipeline  domain:lifecycle  kafka  jira:CPCAP-13044
    ...  spec:lifecycle/upgrade/rolling-upgrade/upgrade-from-an-earlier-release
    Skip  Covered by e2e pipeline

Upgrade From Previous Sprint To Latest Sprint Restricted
    [Documentation]
    ...  Release: from [PREVIOUS_SPRINT] to [LATEST_SPRINT]
    ...  To be confirmed: these steps describe a clean install, not an upgrade
    ...  Preconditions:
    ...  - kafka-operator is deployed in another namespace
    ...  - ZooKeeper service is already installed
    ...  - CRDs are created manually
    ...  - Restricted role and rolebinding are created
    ...  Steps:
    ...  1. Navigate to the Jenkins job DP.Pub.Helm_deployer
    ...  2. Go - Build with parameters
    ...  3. Set parameters:
    ...  - PROJECTS: kafka-service
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - ADDITIONAL_OPTIONS: --skip-crds
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/restricted_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1. AT passed
    [Tags]  id:KAFKA-TC-0055  pipeline  domain:lifecycle  kafka  jira:CPCAP-13049
    ...  spec:lifecycle/installation/restricted-installation/install-with-pre-created-roles-and-crds
    Skip  Covered by e2e pipeline
