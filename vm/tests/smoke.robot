*** Settings ***
Library    Process
Library    services.py

*** Test Cases ***
External Client Reaches All Three Brokers And Reads Its Writes
    [Tags]    kafka_consumer_producer    vm
    ${result}=    Run Process    python    ${CURDIR}/smoke.py    ${VALUES}    timeout=120s
    Should Be Equal As Integers    ${result.rc}    0    ${result.stderr}
    Log    ${result.stdout}

Only The Selected VM Runs AKHQ And Cluster Monitoring
    [Tags]    vm    services
    Check Cluster Services    ${VALUES}
