# Overview

kafka-monitoring is extended original telegraf image for monitoring of kafka cluster.

# Description

This service provides custom telegraf sh plugin which collect metrics from dynamic cluster of kafka.
Dynamic means that cluster support scale up/down operations.

## What does plugin do?

1. Sh script get all broker from `<kafka-root>/brokers/ids`.
2. After from each broker script get response
3. Print metrics in line protocol, the Telegraf input format `data_format = "influx"`. InfluxDB is not required:
   Telegraf exposes the metrics for Prometheus through the `outputs.prometheus_client` plugin.

## Telegraf configuration file

For including this sh input plugin, you need add next configuration in telegraf.conf file

```
 [[inputs.exec]]
   ## Commands array
   commands = [
     "python3 /opt/kafka-monitoring/exec-scripts/kafka_metric.py"
   ]

   ## Timeout for each command to complete.
   timeout = "10s"

   ## measurement name suffix (for separating different commands)
   name_prefix = "kafka_"

   ## Data format to consume.
   ## Each data format has it's own unique set of configuration options, read
   ## more about them here:
   ## https://github.com/influxdata/telegraf/blob/master/docs/DATA_FORMATS_INPUT.md
   data_format = "influx"
```

If you use OpenShift, prefix name parameter is set in `setEnv.sh` for OpenShift deployer script.

## Grafana

The Kafka dashboard uses the Prometheus datasource. It is located in
`operator/charts/helm/kafka-service/monitoring/kafka-dashboard.json`.

### Dashboard exporting

```bash
curl -XGET -k -u username:password http://localhost:3000/api/dashboards/db/kafka-monitoring \
  | jq . > dashboard/kafka-dashboard.json
```

  Where:
   
   * `username:password` grafana user login and password
   * `http://localhost:3000` grafana URL
   * `kafka-monitoring` dashboard name
 
### Dashboard importing

Dashboard can be imported using the following command:

```bash
curl -XPOST \
  -u username:password \
  --data @./dashboard/kafka-dashboard.json \
  -H 'Content-Type: application/json'  \
  -k \
   http://localhost:3000/api/dashboards/db
```

  Where:
   
   * `username:password` grafana user login and password
   * `http://localhost:3000` grafana URL
