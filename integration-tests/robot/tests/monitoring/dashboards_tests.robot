*** Settings ***
Documentation  Kafka and backup daemon Grafana dashboards.
Metadata  Capability  monitoring/dashboards

*** Test Cases ***
Check Kafka Backup-Daemon Health In Grafana
    [Documentation]
    ...  Preconditions:
    ...  - Kafka was deployed with monitoring
    ...  Steps:
    ...  1. Navigate to Grafana and choose Kafka dashboard
    ...  2. Select your cloud project: the project where Kafka is deployed. Click the "Backup Daemon Dashboard" link at the top of the dashboard
    ...  3. Check widgets about backup daemon in backup-daemon dashboard
    ...  4. Scale down Backup Daemon
    ...  5. Check health status in grafana changed to DOWN
    ...  6. Scale up Backup Daemon
    ...  7. Choose current name of Backup Daemon. Check health status in grafana changed to UP
    ...  Expected:
    ...  - 2. The link opens the Backup Daemon dashboard for the selected project
    ...  - 3. Backup daemon widgets are displayed and have data
    ...  - 5. Health status is DOWN
    ...  - 7. Health status is UP
    [Tags]  id:KAFKA-TC-0032  manual  kafka  domain:monitoring  jira:CPCAP-13072
    ...  spec:monitoring/dashboards/backup-daemon-dashboard-link/link-points-to-the-backup-daemon-dashboard
    ...  spec:monitoring/metrics/backup-daemon-health-metrics/backup-daemon-health-follows-its-pod
    Skip  Manual test, steps in documentation

Kafka Monitoring In Grafana
    [Documentation]
    ...  Preconditions:
    ...  - kafka-monitoring is deployed
    ...  Steps:
    ...  1. Navigate to Grafana
    ...  2. Select Kafka monitoring dashboard
    ...  3. Select your cloud project: the project where Kafka monitoring is deployed
    ...  4. Check widgets
    ...  5. Navigate to Kubernetes and scale down one kafka pod
    ...  6. Go to Grafana and check health status
    ...  7. Navigate to Kubernetes and scale down all kafka pods
    ...  8. Go to Grafana and check health status
    ...  9. Navigate to Kubernetes and scale up all kafka pods
    ...  10. Go to Grafana and check health status
    ...  Expected:
    ...  - 4. Dashboard works and all widgets have data (cluster overview, JVM, RAM, CPU, Disk, Network, In-sync replica metrics, messages, threads, cluster overview as table)
    ...  - 6. One pod is down
    ...  - 8. All pods are down
    ...  - 10. All pods are up and all widgets have actual data
    [Tags]  id:KAFKA-TC-0061  pipeline  domain:monitoring  kafka  jira:CPCAP-13071
    ...  spec:monitoring/dashboards/kafka-monitoring-dashboard/dashboard-shows-broker-failures
    Skip  Covered by e2e pipeline
