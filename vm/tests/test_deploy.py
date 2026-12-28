"""Everything that needs no VM: values, inventory, rendered files and the assignment of replicas."""

import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

VM = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(VM), str(VM / "playbooks/library")]

from common import deploy as common     # noqa: E402
import deploy                           # noqa: E402
import kafka_cluster                    # noqa: E402

HELM = VM.parent / "operator/charts/helm"
PASSWORDS = {n: f"{n.lower().replace('_', '-')}-1" for n in ("KAFKA_ADMIN_PASSWORD", "KAFKA_CLIENT_PASSWORD", "AKHQ_PASSWORD")}


class DeployTest(unittest.TestCase):
    def setUp(self):
        environment = patch.dict(os.environ, PASSWORDS)
        environment.start()
        self.addCleanup(environment.stop)
        self.site = common.read(VM / "values.example.yaml")
        self.parameters = self.site["parameters"]
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def inventory(self):
        path = self.directory / "values.yaml"
        path.write_text(yaml.safe_dump(self.site))
        return deploy.build_inventory(common.load(path))

    def refused(self, text):
        with self.assertRaises(common.Refused) as caught:
            self.inventory()
        self.assertIn(text, str(caught.exception))
        for password in PASSWORDS.values():
            self.assertNotIn(password, str(caught.exception))

    def render(self):
        """{node: {component: {release, files}}} from the real Ansible tasks."""
        inventory = self.inventory()
        inventory["all"]["vars"].update(home=str(VM), output=str(self.directory), ansible_python_interpreter=sys.executable)
        file = self.directory / "inventory.json"
        file.write_text(json.dumps(inventory))
        done = subprocess.run(["ansible-playbook", "-i", str(file), str(VM / "tests/render.yml")], text=True,
                              capture_output=True, env={**os.environ, "ANSIBLE_CONFIG": str(VM / "playbooks/ansible.cfg")})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return {n: json.loads((self.directory / f"{n}.json").read_text()) for n in inventory["all"]["hosts"]}

    @staticmethod
    def service(rendered, component):
        return yaml.safe_load(rendered[component]["files"]["compose.yaml"])["services"][component]

    def test_placement(self):
        children = self.inventory()["all"]["children"]
        self.assertEqual(children["kafka"]["hosts"]["node3"], {"broker_id": 3, "data_dir": "/var/opt/kafka"})
        self.assertEqual(list(children["akhq"]["hosts"]), ["node2"])
        self.parameters["akhq"]["install"] = False
        self.assertEqual(self.inventory()["all"]["children"]["akhq"]["hosts"], {})

    def test_refusals(self):
        self.parameters["kafka"]["replicas"] = 4
        self.refused("there are 3 nodes")
        self.parameters["kafka"]["replicas"] = 2
        self.refused("must be 3 or more")
        self.parameters["kafka"] = {"storage": {"path": "/"}}
        self.refused("dedicated absolute directory")
        self.parameters["kafka"] = {"heapsize": 1, "storage": {"path": "/var/opt/kafka"}}
        self.refused("unknown heapsize")
        del self.parameters["kafka"]["heapsize"]
        self.parameters["akhq"]["node"] = "node9"
        self.refused("unknown node node9")
        self.parameters["akhq"]["node"] = "node1"
        self.parameters["global"]["tls"] = {"enabled": True}
        self.refused("is required with TLS")
        self.parameters["global"]["secrets"]["kafka"]["adminPassword"] = "${MISSING}"
        self.refused("MISSING is not set")

    def test_limits(self):
        settings = {"resources": {"limits": {"cpu": "500m", "memory": "2Gi"}}}
        self.assertEqual(common.limits("x", settings), {"mem_limit": 2**31, "cpus": 0.5})
        with self.assertRaises(common.Refused):
            common.limits("x", {"resources": {"limits": {"memory": "2 GB"}}})

    def test_rendered_files(self):
        self.parameters["kafka"]["config"] = {"log.retention.hours": "72", "unclean.leader.election.enable": False}
        self.parameters["kafka"]["environmentVariables"] = ["REPLICATION_FACTOR=2", "PRICE=5$"]
        nodes = self.render()
        kafka = self.service(nodes["node1"], "kafka")
        env = kafka["environment"]
        self.assertEqual(env["VOTERS"], "1@10.0.0.1:9096,2@10.0.0.2:9096,3@10.0.0.3:9096")
        self.assertEqual((env["BROKER_ID"], env["KRAFT_CLUSTER_ID"], env["ENABLE_SSL"]), ("1", "CLUSTER", "false"))
        self.assertEqual((env["CONF_KAFKA_UNCLEAN_LEADER_ELECTION_ENABLE"], env["CONF_KAFKA_LOG_RETENTION_HOURS"]), ("false", "72"))
        self.assertEqual((env["REPLICATION_FACTOR"], env["PRICE"]), ("2", "5$$"))
        self.assertTrue(all(isinstance(v, str) for v in env.values()), env)
        self.assertEqual((kafka["mem_limit"], kafka["cpus"]), (2**31, 1.5))
        self.assertEqual(kafka["labels"]["qubership.release"], nodes["node1"]["kafka"]["release"])
        for node in nodes.values():
            for component, release in node.items():
                self.assertEqual([p for p in PASSWORDS.values() if p in release["files"]["compose.yaml"]], [], component)
        self.assertEqual(self.service(nodes["node2"], "akhq")["environment"]["BOOTSTRAP_SERVERS"],
                         "10.0.0.1:9092,10.0.0.2:9092,10.0.0.3:9092")
        self.assertIn('listen = ":8096"', nodes["node2"]["monitoring"]["files"]["config/telegraf.conf"])
        self.assertEqual(self.render(), nodes)      # the same values always give the same release

    def test_additional_brokers_stay_out_of_the_quorum(self):
        first = self.render()
        self.site["nodes"].append({"name": "node4", "host": "10.0.0.4"})
        self.parameters["kafka"]["replicas"] = 4
        second = self.render()
        self.assertEqual(second["node1"]["kafka"], first["node1"]["kafka"])
        env = self.service(second["node4"], "kafka")["environment"]
        self.assertEqual((env["PROCESS_ROLES"], env["BROKER_ID"]), ("broker", "4"))

    def test_tls(self):
        encoded = base64.b64encode(b"PEM\nEND\n").decode()
        self.parameters["global"]["tls"] = {"enabled": True}
        self.parameters["kafka"]["tls"] = {"certificates": {"crt": encoded, "key": encoded, "ca": encoded}}
        nodes = self.render()
        self.assertEqual(nodes["node1"]["kafka"]["files"]["secrets/tls/tls.key"], "PEM\nEND\n")
        self.assertIn("./secrets/tls:/opt/kafka/tls:ro", self.service(nodes["node1"], "kafka")["volumes"])
        self.assertEqual(self.service(nodes["node2"], "akhq")["environment"]["KAFKA_ENABLE_SSL"], "true")
        self.assertNotIn("secrets/tls/tls.key", nodes["node2"]["akhq"]["files"])

    def test_assignment(self):
        partitions = {("t", n): [1 + (n + r) % 3 for r in range(3)] for n in range(40)}
        for brokers in ([1, 2, 3, 4], [1, 2, 3, 4, 5]):
            wider = kafka_cluster.assign(partitions, brokers)
            load = [sum(b in r for r in wider.values()) for b in brokers]
            self.assertLessEqual(max(load) - min(load), 1)
            self.assertTrue(all(len(set(r)) == 3 for r in wider.values()))
            self.assertEqual(sum(len(set(r) - set(partitions[k])) for k, r in wider.items()), sum(load[3:]))
            back = kafka_cluster.assign(wider, [1, 2, 3])
            self.assertTrue(all(set(r) == {1, 2, 3} for r in back.values()))
        self.assertEqual(kafka_cluster.assign(partitions, [1, 2, 3]), partitions)

    def test_names_match_helm(self):
        """The same parameter must have the same name on Kubernetes and on VMs."""
        charts = {"kafka": "kafka", "akhq": "kafka-service", "monitoring": "kafka-service"}
        if not HELM.is_dir():
            self.skipTest("no Helm charts next to vm/")
        for component, chart in charts.items():
            known = set(common.read(HELM / chart / "values.yaml")[component]) | {"environmentVariables", "rebalance"}
            self.assertEqual(set(common.read(VM / "config/defaults.yaml")["parameters"][component]) - known, set(), component)

    def test_images_have_one_set_of_names(self):
        """product.yaml is the only place that knows the names in the descriptor."""
        images = common.read(VM / "product.yaml")["images"]
        self.assertEqual(set(images), set(deploy.COMPONENTS))
        self.assertEqual(set(images), set(common.read(VM / "config/defaults.yaml")["images"]))

    def test_image_takes_files_by_name(self):
        """This directory holds private keys on developer machines."""
        copied = [w for line in (VM / "Dockerfile").read_text().splitlines() if line.startswith("COPY ") for w in line.split()[1:-1]]
        self.assertFalse({".", "dev-kit", "tests"} & set(copied))
        for name in copied:
            self.assertTrue((VM / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
