#!/usr/bin/env python3
"""Install and update Kafka on virtual machines.

  ./deploy.py plan      show what would change, nothing is touched
  ./deploy.py apply     install, update or repair
  ./deploy.py verify    fail if a node is not healthy or differs from the values
"""

import sys

from common.deploy import Refused, component, data_dirs, main, node_addresses, placement

# What is the same for every installation. uid is the user in the image.
COMPONENTS = {
    "kafka": {"project": "qubership-kafka", "ports": [9092, 9093, 9096, 8080], "uid": 1000, "min_free_mb": 3072},
    "akhq": {"project": "qubership-kafka-services", "ports": [8081], "uid": 1000},
    "monitoring": {"project": "qubership-kafka-services", "ports": [8096], "uid": 1000},
}


def build_inventory(values):
    """Who runs what. Everything else is in the playbooks and in the templates."""
    parameters, addresses = values["parameters"], node_addresses(values)
    kafka = parameters["kafka"]
    nodes = {"kafka": kafka.get("nodes") or list(addresses)[:kafka["replicas"]]}
    if len(nodes["kafka"]) != kafka["replicas"]:
        raise Refused(f"kafka.replicas is {kafka['replicas']}, but there are {len(nodes['kafka'])} nodes for it")
    for name in ("akhq", "monitoring"):
        nodes[name] = [parameters[name].get("node") or next(iter(addresses))] if parameters[name]["install"] else []
    environment = {"kafka": broker_properties(kafka["config"])}
    components = {name: component(name, fixed, values, placement(name, nodes[name], addresses), environment.get(name))
                  for name, fixed in COMPONENTS.items()}
    disks = data_dirs("kafka", kafka["storage"], nodes["kafka"])
    brokers = [{"id": number, "name": node, "host": addresses[node]} for number, node in enumerate(nodes["kafka"], 1)]
    groups = {name: {"hosts": {node: {} for node in nodes[name]}} for name in ("akhq", "monitoring")}
    groups["kafka"] = {"hosts": {b["name"]: {"broker_id": b["id"], "data_dir": disks[b["name"]]} for b in brokers}}
    return {"all": {
        "hosts": {name: {"ansible_host": host} for name, host in addresses.items()},
        "children": groups,
        "vars": {"product": "kafka", "parameters": parameters, "components": components, "brokers": brokers,
                 "registry_auth": values["registryAuth"],
                 "tls": parameters["global"]["tls"]["enabled"] and kafka["tls"]["enabled"]},
    }}


def broker_properties(config):
    """log.retention.hours becomes CONF_KAFKA_LOG_RETENTION_HOURS."""
    return {"CONF_KAFKA_" + name.upper().replace(".", "_"): str(value).lower() if isinstance(value, bool) else str(value)
            for name, value in config.items()}


if __name__ == "__main__":
    sys.exit(main(__doc__, build_inventory))
