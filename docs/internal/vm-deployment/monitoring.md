# Monitoring

Use the existing JMX agent on each VM and the customer's external Prometheus
and Grafana. The optional Monitoring container collects cluster metrics
on `monitoring.node`. The JMX targets remain independent.

## Prometheus

Add the following jobs under scrape_configs. Keep the sample namespace
label so the copied dashboard can reuse its existing selectors. It is just
a grouping label.

```yaml
- job_name: qubership-kafka-vm
  scrape_interval: 15s
  metrics_path: /metrics
  static_configs:
    - targets:
        - k1.lab.example:8080
        - k2.lab.example:8080
        - k3.lab.example:8080
      labels:
        cluster: orders
        namespace: kafka-vm
- job_name: qubership-kafka-cluster
  scrape_interval: 15s
  static_configs:
    - targets: ["k2.lab.example:8096"]
      labels:
        cluster: orders
        namespace: kafka-vm
```

The [entrypoint](../../../docker-kafka/4/docker-entrypoint.sh) starts the
agent on port 8080 and uses BROKER_HOST_NAME for brokerInstance. Restrict
both HTTP endpoints to the monitoring network. Set the second job's target
to the new VM when `monitoring.node` changes. Omit that job if Monitoring is
switched off.

## Grafana

1. Import [the VM dashboard](../../../vm/components/monitoring/grafana-dashboard.json).
   This is a standalone copy of [the chart's Prometheus JSON](../../../operator/charts/helm/kafka-service/monitoring/kafka-dashboard.json).
2. The copy has UID qubership-kafka-vm and title Qubership Kafka VM.
   Select the external Prometheus data source.
   If variable queries require Kubernetes, use the fixed values above
   and select brokers by brokerInstance.
3. Confirm kafka_cluster_size is 3 and kafka_cluster_status is 0. These
   panels need the collector on port 8096. The first query below measures
   JMX exporter availability. Check Kafka quorum separately.
4. Import manually and select orders. Store the exported VM copy with
   the installer. Align it with upstream changes manually.

```promql
sum(up{job="qubership-kafka-vm",cluster="orders"})

max by (brokerInstance) (
  kafka_server_ReplicaManager_Value{cluster="orders",name="UnderReplicatedPartitions"}
)
```

## Check during the rolling test

Expect three targets up and zero under-replicated partitions at rest. Stop
k2 long enough for a scrape. Confirm two targets, watch replication recover
after restart and verify three targets again. Missing metrics must be
investigated before treating a blank graph as healthy.

Consumer lag, host metrics and alert rules can follow after the first
round trip. The existing lag-exporter image can then run once per cluster
on port 9308 with its own dashboard.
