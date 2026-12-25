"""Validate lab values and pass a private, static inventory to Ansible."""

import argparse
import base64
import os
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

import yaml


def broker_hosts(values):
    pool = values["vm"]["hosts"]
    kafka = values["kafka"]
    replicas = kafka.get("replicas", 3)
    if (not isinstance(pool, list) or len(pool) < 3
            or not all(isinstance(h, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", h) for h in pool)
            or len(set(pool)) != len(pool)):
        raise ValueError("Expected at least three unique VM names or IPv4 addresses")
    if type(replicas) is not int or replicas != 3:
        raise ValueError("The combined KRaft PoC supports kafka.replicas=3 only")
    hosts = kafka.get("hosts", pool[:replicas])
    if (not isinstance(hosts, list) or len(hosts) != replicas
            or any(h not in pool for h in hosts) or len(set(hosts)) != replicas):
        raise ValueError("kafka.hosts must select three distinct entries from vm.hosts")
    return hosts


def image_ref(config, name, default=None):
    # A pipeline release supplies all image references together.
    image = os.environ.get(f"KAFKA_VM_{name.upper()}_IMAGE", config.get("dockerImage", config.get("image", default)))
    if not isinstance(image, str) or not re.fullmatch(r"[\w][\w./:@-]+", image):
        raise ValueError(f"Invalid {name} image")
    return image


def service_settings(values, hosts):
    pool = values["vm"]["hosts"]
    legacy = values.get("services")
    if legacy is not None and any(k in values for k in ("akhq", "monitoring")):
        raise ValueError("Replace services with akhq and monitoring together")
    targets, images = {}, {}
    for name, repo in (("akhq", "docker-akhq"), ("monitoring", "kafka-monitoring")):
        config = values.get(name)
        if legacy is not None:
            config = {"host": legacy["host"]}
            if name + "Image" in legacy:
                config["image"] = legacy[name + "Image"]
        if config is None:
            continue
        if not isinstance(config, dict) or type(config.get("install", True)) is not bool:
            raise ValueError(f"Invalid {name} configuration")
        if config.get("install", True):
            targets[name] = config.get("host", pool[0])
            if targets[name] not in pool:
                raise ValueError(f"{name}.host must be in vm.hosts")
            images[name] = image_ref(config, name, f"ghcr.io/netcracker/qubership-{repo}:main")
    if not targets and legacy is None and not any(k in values for k in ("akhq", "monitoring")):
        return {}
    result = {"targets": targets, "images": images,
              "bootstrap": ",".join(f"{h}:9092" for h in hosts),
              "exporters": ",".join(f"{h}:8080" for h in hosts)}
    if "akhq" not in targets:
        return result
    credentials = values["global"]["secrets"].get("akhq", {})
    username = credentials.get("defaultUsername", "admin")
    password = credentials.get("defaultPassword", (legacy or {}).get("akhqPassword"))
    if not isinstance(username, str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_.-]*", username):
        raise ValueError("Invalid global.secrets.akhq.defaultUsername")
    if not isinstance(password, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{12,}", password):
        raise ValueError("Use at least 12 letters, digits, dots, underscores or hyphens for AKHQ")
    return dict(result, username=username, password=password)


def inventory(values, operation):
    vm = values["vm"]
    kafka = values["kafka"]
    auth = values["global"]["secrets"]["kafka"]
    hosts = broker_hosts(values)
    if (auth.get("disableSecurity", False) is not False
            or kafka.get("enableAuthorization", True) is not True
            or kafka.get("kraft", {}).get("enabled", True) is not True
            or kafka.get("tls", {}).get("enabled", False) is not False):
        raise ValueError("Only KRaft with SCRAM, ACLs and no TLS is supported")
    if kafka.get("install", True) is not True:
        raise ValueError("This deployment requires Kafka")
    if auth["adminUsername"] == auth["clientUsername"]:
        raise ValueError("Use different admin and client identities")
    for field in ("adminUsername", "adminPassword", "clientUsername", "clientPassword"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", auth[field]):
            raise ValueError(f"Invalid {field}, use letters, digits, dot, underscore or hyphen")
    storage = kafka["storage"]
    paths = storage.get("nodes", {})
    if not isinstance(paths, dict) or not set(paths).issubset(hosts):
        raise ValueError("kafka.storage.nodes must map broker hosts to paths")
    brokers = {}
    for n, host in enumerate(hosts, 1):
        path = paths.get(host, storage.get("path"))
        if not isinstance(path, str) or not re.fullmatch(r"/(?:[\w-]+/)+[\w-]+", path):
            raise ValueError(f"Provide a dedicated absolute Kafka data directory for {host}")
        brokers[f"broker{n}"] = {"ansible_host": host, "node": n, "data_dir": path}
    heap = kafka.get("heapSize", 768)
    if type(heap) is not int or not 256 <= heap <= 1024:
        raise ValueError("heapSize must be 256 to 1024 MiB for the lab")
    voters = ",".join(f"{n}@{h}:9096" for n, h in enumerate(hosts, 1))
    services = service_settings(values, hosts)
    if operation == "services" and not services:
        raise ValueError("Configure akhq or monitoring first")
    extra = {f"extra{n}": {"ansible_host": h}
             for n, h in enumerate(vm["hosts"], 1) if h not in hosts}
    return {"all": {
        "children": {"brokers": {"hosts": brokers}, "extras": {"hosts": extra}},
        "vars": {
            "ansible_user": vm.get("user", "ubuntu"),
            "ansible_ssh_private_key_file": os.path.expanduser(vm.get("sshKey", "~/.ssh/id_ed25519")),
            "ansible_python_interpreter": "/usr/bin/python3",
            "op": operation, "broker_image": image_ref(kafka, "kafka"),
            "auth": auth, "heap": heap, "voters": voters,
            "auxiliary": services,
            "controllers": ",".join(f"{h}:9096" for h in hosts),
            "candidate_id": base64.urlsafe_b64encode(uuid.uuid4().bytes).decode().rstrip("="),
            "work": "/opt/qubership-kafka",
        },
    }}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["install", "verify", "upgrade", "services"])
    parser.add_argument("values", type=Path)
    args = parser.parse_args()
    data = inventory(yaml.safe_load(args.values.read_text()), args.operation)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "inventory.yml"
        path.write_text(yaml.safe_dump(data))
        playbook = Path(__file__).parent / "ansible" / "cluster.yml"
        subprocess.run(["ansible-playbook", "-i", str(path), str(playbook)], check=True)


if __name__ == "__main__":
    main()
