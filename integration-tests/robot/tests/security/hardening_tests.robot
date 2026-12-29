*** Variables ***
${KAFKA_SERVICE_NAME}                  %{KAFKA_HOST}
${KAFKA_OS_PROJECT}                    %{KAFKA_OS_PROJECT}

*** Settings ***
Metadata  Capability  security/hardening
Resource  ../shared/keywords.robot

*** Test Cases ***
Test Container Hardening
    [Tags]  id:KAFKA-TC-0025  domain:security  kafka_container_hardening  kafka
    ...  spec:security/hardening/restricted-security-context/deployed-containers-pass-the-hardening-check
    ${part_of}=       Create List        kafka  kafka-services
    ${exclusions}=    Create Dictionary    ${KAFKA_SERVICE_NAME}-cruise-control=CH4
    Check Container Hardening    ${part_of}    ${KAFKA_OS_PROJECT}    ${exclusions}
