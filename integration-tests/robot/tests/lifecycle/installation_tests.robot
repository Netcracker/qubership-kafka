*** Settings ***
Documentation  Installation of Kafka service.
Metadata  Capability  lifecycle/installation

*** Test Cases ***
Deploy Kafka With Custom Labels
    [Documentation]
    ...  Preconditions:
    ...  - No Kafka is installed in the target project (clean install)
    ...  Steps:
    ...  1. Navigate to the Jenkins job Infrastructure/cleaninstall/fullredeploy.Infrastructure
    ...  2. Go - Build with parameters
    ...  3. Set parameters from integration-tests/robot/tests/lifecycle/params/custom_labels_values.yaml (fill in the <placeholders>)
    ...  4. Check custom labels
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1. AT passed
    ...  - Custom labels are displayed
    [Tags]  id:KAFKA-TC-0030  manual  kafka  domain:lifecycle  jira:CPCAP-13051
    ...  spec:lifecycle/installation/custom-labels/custom-labels-appear-on-pods
    Skip  Manual test, steps in documentation

Clean Install Previous Sprint
    [Documentation]
    ...  Release: [PREVIOUS_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0037  pipeline  domain:lifecycle  kafka  jira:CPCAP-13029
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  To be confirmed: KRaft or ZooKeeper schema (the parameters use zookeeperConnect)
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0038  pipeline  domain:lifecycle  kafka  jira:CPCAP-13040
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint Non-KRaft Schema
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  To be confirmed: KRaft or ZooKeeper schema (the parameters use zookeeperConnect)
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0039  pipeline  domain:lifecycle  kafka  jira:CPCAP-13041
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    ...  spec:lifecycle/installation/coordination-mode/zookeeper-install-with-a-connection-string
    Skip  Covered by e2e pipeline

Clean Install N1 Release
    [Documentation]
    ...  Release: [N1_RELEASE]
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0040  pipeline  domain:lifecycle  kafka  jira:CPCAP-13045
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install N2 Release
    [Documentation]
    ...  Release: [N2_RELEASE]
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0041  pipeline  domain:lifecycle  kafka  jira:CPCAP-13047
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint Consul Integration KRaft CruiseControl Full-AT
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Preconditions:
    ...  - Consul is deployed with client and without ACL
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Go - Build with parameters
    ...  3. Set parameters:
    ...  - CLOUD_URL: URL of the target cloud
    ...  - CLOUD_NAMESPACE: kafka-service
    ...  - DEPLOYMENT_MODE: clean
    ...  - DESCRIPTOR_URL: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/consul_kraft_cruise_control_values.yaml (fill in the <placeholders>)
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0042  pipeline  domain:lifecycle  kafka  jira:CPCAP-13031
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    ...  spec:lifecycle/installation/coordination-mode/kraft-install-without-zookeeper
    Skip  Covered by e2e pipeline

Clean Install Previous Sprint Non-TLS
    [Documentation]
    ...  Release: [PREVIOUS_SPRINT]
    ...  Steps:
    ...  1. Navigate to install job and Build with Parameters
    ...  2. Launch clean install with parameters from integration-tests/robot/tests/lifecycle/params/clean_install_values.yaml (fill in the <placeholders>)
    ...  3. Check pods created
    ...  Expected:
    ...  - Job finished SUCCESS
    ...  - All pods ready
    ...  - AT passed
    [Tags]  id:KAFKA-TC-0043  pipeline  domain:lifecycle  kafka  jira:CPCAP-13038
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint Zoo+Kafka Infra Passport
    [Documentation]
    ...  Release: [LATEST_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/infra_passport_params.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0044  pipeline  domain:lifecycle  kafka  jira:CPCAP-13042
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Previous Sprint S3
    [Documentation]
    ...  Release: [PREVIOUS_SPRINT]
    ...  Steps:
    ...  1. Navigate to the Jenkins job INFRA/groovy.deploy.v3
    ...  2. Specify parameters:
    ...  - PROJECT: kafka-service
    ...  - OPENSHIFT_CREDENTIALS: credentials of the target cloud
    ...  - DEPLOY_MODE: Clean Install
    ...  - ARTIFACT_DESCRIPTOR_VERSION: the artifact descriptor of the release
    ...  - CUSTOM_PARAMS: integration-tests/robot/tests/lifecycle/params/s3_values.yaml (fill in the <placeholders>)
    ...  3. Click button Build
    ...  4. Check pods on kubernetes
    ...  Expected:
    ...  - Job - Finished: SUCCESS
    ...  - All pods are up, status - running, Containers Ready - 1/1
    [Tags]  id:KAFKA-TC-0045  pipeline  domain:lifecycle  kafka  jira:CPCAP-13043
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Clean Install Previous Sprint Restricted
    [Documentation]
    ...  Release: [PREVIOUS_SPRINT]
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
    [Tags]  id:KAFKA-TC-0046  pipeline  domain:lifecycle  kafka  jira:CPCAP-13034
    ...  spec:lifecycle/installation/restricted-installation/install-with-pre-created-roles-and-crds
    Skip  Covered by e2e pipeline

Clean Install Latest Sprint Restricted
    [Documentation]
    ...  Release: [LATEST_SPRINT]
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
    [Tags]  id:KAFKA-TC-0047  pipeline  domain:lifecycle  kafka  jira:CPCAP-13050
    ...  spec:lifecycle/installation/restricted-installation/install-with-pre-created-roles-and-crds
    Skip  Covered by e2e pipeline

Installation To The AWS Public Cloud
    [Documentation]
    ...  Steps:
    ...  - No manual steps: the installation is run by the e2e pipeline against the AWS public cloud
    ...  Expected:
    ...  - Installation in AWS cloud is completed successfully
    ...  - Robot tests are passed
    [Tags]  id:KAFKA-TC-0048  pipeline  domain:lifecycle  kafka  jira:CPCAP-16261
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline

Installation To The OpenShift Cloud
    [Documentation]
    ...  Steps:
    ...  - No manual steps: the installation is run by the e2e pipeline against the OpenShift cloud
    ...  Expected:
    ...  - Installation to the OCP cloud is completed successfully
    ...  - Robot tests are passed
    [Tags]  id:KAFKA-TC-0049  pipeline  domain:lifecycle  kafka  jira:CPCAP-16262
    ...  spec:lifecycle/installation/chart-installation/clean-install-brings-all-pods-to-ready
    Skip  Covered by e2e pipeline
