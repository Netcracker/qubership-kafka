#!/usr/bin/python
"""Everything about a running Kafka cluster that Ansible cannot do by itself.

The tools of the running container are used. They log in as its client user.
"""

import json
from pathlib import Path
import re
import subprocess
import time
import uuid

ADMIN = "/opt/kafka/bin/adminclient.properties"
SECRETS = "/etc/secrets/kafka-pod-secrets"
FIELDS = ("admin-username", "admin-password", "client-username", "client-password")
IDLE = "No partition reassignments found."


class Failed(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Failed(message)


def wait(function, timeout, every=5):
    """Repeat until the function stops failing."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            return function()
        except Failed:
            if time.monotonic() + every > deadline:
                raise
            time.sleep(every)


def docker(*command, **options):
    done = subprocess.run(["docker", *command], input=options.get("input", ""), stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, universal_newlines=True, timeout=options.get("timeout", 300))
    if done.returncode and options.get("check", True):
        text = done.stderr.strip() or done.stdout.strip()
        # Kafka tools repeat wrong input in their errors, and the input may be a password.
        for word in sorted(set(re.split(r"[\s=,;:\[\]{}\"']+", options.get("input", ""))), key=len, reverse=True):
            text = text.replace(word, "***") if len(word) > 3 else text
        raise Failed(" ".join(text.splitlines()[-5:]) or f"exit code {done.returncode}")
    return done.stdout


class Cluster:
    def __init__(self, project, host, brokers):
        self.host, self.brokers, self.messages = host, brokers, []
        self.container = docker("ps", "-q", "--filter", f"label=com.docker.compose.project={project}",
                                "--filter", "label=com.docker.compose.service=kafka", "--filter", "status=running").strip()

    def exec(self, *command, **options):
        require(self.container, "Kafka does not run on this node")
        return docker("exec", "-i", self.container, *map(str, command), **options)

    def tool(self, name, *arguments, **options):
        return self.exec(f"/opt/kafka/bin/{name}", "--bootstrap-server", f"{self.host}:9092",
                         "--command-config", ADMIN, *arguments, **options)

    def topics(self, *arguments):
        return self.tool("kafka-topics.sh", "--describe", *arguments).strip()

    def partitions(self):
        """{(topic, partition): [broker, ...]}"""
        found = re.findall(r"Topic: (\S+)\s+Partition: (\d+)\s.*?Replicas: ([\d,]+)", self.topics())
        return {(topic, int(number)): [int(b) for b in replicas.split(",")] for topic, number, replicas in found}

    def idle(self):
        require(IDLE in self.tool("kafka-reassign-partitions.sh", "--list"), "a partition reassignment is active")

    # Actions

    def in_sync(self):
        """All brokers are there, the quorum has a leader without lag and every partition is replicated."""
        status = self.tool("kafka-metadata-quorum.sh", "describe", "--status")
        require(re.search(r"^LeaderId:\s+\d+$", status, re.M), "the quorum has no leader")
        require(re.search(r"^MaxFollowerLag:\s+0$", status, re.M), "controllers are catching up")
        ids = sorted(map(int, re.findall(r"\(id: (\d+)", self.tool("kafka-broker-api-versions.sh"))))
        require(ids == sorted(self.brokers), f"brokers {ids} are available, expected {sorted(self.brokers)}")
        require(not self.topics("--under-replicated-partitions"), "partitions are under-replicated")

    def may_stop(self):
        self.idle()
        blocked = self.topics("--at-min-isr-partitions")
        require(not blocked, f"these partitions would stop accepting writes, raise their replication factor:\n{blocked}")

    def may_shrink(self):
        largest = max((len(r) for r in self.partitions().values()), default=0)
        require(largest <= len(self.brokers), f"a topic has {largest} replicas, {len(self.brokers)} brokers are not enough")

    def spread(self, throttle, timeout, only_if_empty=False):
        """Move as few replicas as possible until these brokers hold about the same number."""
        current = self.partitions()
        if only_if_empty:
            used = {b for replicas in current.values() for b in replicas}
            limited = "throttled.rate" in self.tool("kafka-configs.sh", "--describe", "--entity-type", "brokers")
            if not current or (set(self.brokers) <= used and not limited):
                return False
        wait(self.idle, timeout, every=10)
        current = self.partitions()
        moves = {key: r for key, r in assign(current, self.brokers).items() if r != current[key]}
        document = json.dumps({"version": 1, "partitions": [
            {"topic": topic, "partition": number, "replicas": r} for (topic, number), r in (moves or current).items()]})

        def reassign(*arguments):
            return self.tool("kafka-reassign-partitions.sh", "--reassignment-json-file", "/dev/stdin", *arguments,
                             input=document)
        if moves:
            reassign("--execute", "--throttle", throttle)

        def finished():
            # --verify also removes the throttle, even one that an interrupted run left behind.
            require("still in progress" not in reassign("--verify"), "replicas are still moving")
        wait(finished, timeout, every=10)
        left = [key for key, r in self.partitions().items() if set(r) - set(self.brokers)]
        require(not left, f"{len(left)} partitions still use other brokers")
        self.messages.append(f"moved replicas of {len(moves)} partitions to brokers {self.brokers}")
        return bool(moves)

    def unregister(self, broker):
        """Forget a removed broker, otherwise the cluster waits for it forever."""
        self.messages.append(self.exec("/opt/kafka/bin/kafka-cluster.sh", "unregister", "--bootstrap-server",
                                       f"{self.host}:9092", "--command-config", ADMIN, "--id", broker, check=False).strip())
        return True

    def set_credentials(self, wanted):
        """SCRAM passwords live in the metadata, a new password file alone changes nothing.

        The client user is the last one: the tools log in as this user until the container is replaced.
        """
        users = [wanted[:2], wanted[2:]]
        if all(self.login_works(*user) for user in users):
            return False
        old = [self.exec("cat", f"{SECRETS}/{name}").strip() for name in (FIELDS[0], FIELDS[2])]
        known = self.tool("kafka-configs.sh", "--describe", "--entity-type", "users")
        for (name, password), previous in zip(users, old):
            self.set_password(name, password)
            # Never delete a user: after a restart Kafka 4 may then lose all other users as well.
            # A random password locks the old user out just as well.
            if previous not in (users[0][0], users[1][0]) and f"'{previous}'" in known:
                self.set_password(previous, uuid.uuid4().hex)
        return True

    def set_password(self, name, password):
        self.tool("kafka-configs.sh", "--alter", "--entity-type", "users", "--entity-name", name,
                  "--add-config-file", "/dev/stdin", input=f"SCRAM-SHA-512=password={password}\n")

    def login_works(self, name, password):
        config = re.sub(r'username="[^"]*" password="[^"]*"',
                        lambda _: f'username="{name}" password="{password}"', self.exec("cat", ADMIN))
        # A failed login does not set an exit code in every tool. A login that works lists the topics.
        return "ok" in self.exec("bash", "-c", f"/opt/kafka/bin/kafka-topics.sh --bootstrap-server {self.host}:9092 "
                                 "--command-config /dev/stdin --list >/dev/null 2>&1 && echo ok || true", input=config)


def assign(partitions, brokers):
    """Keep every replica that can stay. The first replica is the preferred leader."""
    load = {b: sum(b in replicas for replicas in partitions.values()) for b in brokers}
    result = {key: list(replicas) for key, replicas in partitions.items()}

    def move(replicas, position, target):
        if replicas[position] in load:
            load[replicas[position]] -= 1
        replicas[position] = target
        load[target] += 1
    for replicas in result.values():
        for position, broker in enumerate(replicas):
            if broker not in load:
                move(replicas, position, min((b for b in brokers if b not in replicas), key=load.get))
    while True:
        low = min(brokers, key=load.get)
        for high in sorted(brokers, key=load.get, reverse=True):
            replicas = next((r for r in result.values() if high in r and low not in r), None)
            if load[high] - load[low] > 1 and replicas:
                move(replicas, replicas.index(high), low)
                break
        else:
            return result


def inspect(cluster, data_dir, base, wanted):
    """What this node knows about itself: identity on the disk, passwords and TLS of the running container."""
    result = {"running": bool(cluster.container), "cluster_id": "", "node_id": "", "full_restart": "", "locked_out": False,
              "broker": 0, "disk": ""}
    meta = Path(data_dir, str(cluster.brokers[0]) if cluster.brokers else "", "meta.properties") if data_dir else None
    if meta and meta.is_file():
        text = meta.read_text()
        for key, name in (("cluster.id", "cluster_id"), ("node.id", "node_id")):
            found = re.search(rf"^{re.escape(key)}=(\S+)$", text, re.M)
            result[name] = found[1] if found else result[name]
    if cluster.container:
        # A node that leaves is not in the values any more, only its container knows the number and the disk.
        result["broker"] = int(cluster.exec("printenv", "BROKER_ID").strip())
        result["disk"] = docker("inspect", "--format", '{{range .Mounts}}{{if eq .Destination "/var/opt/kafka/data"}}'
                                "{{.Source}}{{end}}{{end}}", cluster.container).strip()
        running = [cluster.exec("cat", f"{SECRETS}/{name}").strip() for name in FIELDS]
        environment = cluster.exec("printenv", "ENABLE_SSL", check=False).strip().lower() == "true"
        if wanted["credentials"] and running != wanted["credentials"]:
            result["full_restart"] = "the passwords change"
        elif environment != wanted["tls"]:
            result["full_restart"] = "TLS is switched"
    elif wanted["credentials"]:
        stored = [Path(base, "current/secrets/kafka-pod-secrets", name) for name in FIELDS]
        result["locked_out"] = all(f.is_file() for f in stored) and [f.read_text() for f in stored] != wanted["credentials"]
    return result


def main():
    from ansible.module_utils.basic import AnsibleModule
    module = AnsibleModule(argument_spec={
        "action": {"required": True}, "project": {"required": True}, "host": {"required": True},
        "brokers": {"type": "list", "elements": "int", "default": []}, "broker": {"type": "int"},
        "credentials": {"type": "list", "elements": "str", "no_log": True}, "tls": {"type": "bool", "default": False},
        "data_dir": {"default": ""}, "base": {"default": ""},
        "throttle": {"type": "int", "default": 50000000}, "timeout": {"type": "int", "default": 300}})
    p = module.params
    try:
        cluster = Cluster(p["project"], p["host"], p["brokers"])
        action, changed, extra = p["action"], False, {}
        if action == "inspect":
            extra = inspect(cluster, p["data_dir"], p["base"], {"credentials": p["credentials"], "tls": p["tls"]})
        elif action in ("in_sync", "may_stop", "may_shrink"):
            wait(getattr(cluster, action), p["timeout"])
        elif action in ("drain", "rebalance"):
            changed = cluster.spread(p["throttle"], p["timeout"], only_if_empty=action == "rebalance")
        elif action == "unregister":
            changed = cluster.unregister(p["broker"])
        elif action == "set_credentials":
            changed = cluster.set_credentials(p["credentials"])
        else:
            raise Failed(f"unknown action {action}")
    except (Failed, subprocess.TimeoutExpired) as error:
        # A timeout prints the command, which never contains a password: they go through stdin.
        module.fail_json(msg=str(error))
    module.exit_json(changed=changed, msg="; ".join(filter(None, cluster.messages)), **extra)


if __name__ == "__main__":
    main()
