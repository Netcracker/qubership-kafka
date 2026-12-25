import unittest
from pathlib import Path

import yaml
from jinja2 import StrictUndefined, Template

from deploy import inventory


class InventoryTest(unittest.TestCase):
    def setUp(self):
        self.values = yaml.safe_load((Path(__file__).parents[1] / "values.example.yaml").read_text())

    def test_stable_mapping(self):
        brokers = inventory(self.values, "install")["all"]
        self.assertEqual(brokers["children"]["brokers"]["hosts"]["broker2"], {"ansible_host": "k2.lab.example", "node": 2, "data_dir": "/var/opt/kafka"})
        self.assertEqual(brokers["vars"]["voters"],
                         "1@k1.lab.example:9096,2@k2.lab.example:9096,3@k3.lab.example:9096")
        self.assertEqual(len(brokers["vars"]["candidate_id"]), 22)

    def test_reject_duplicates(self):
        self.values["vm"]["hosts"] = ["one", "one", "two"]
        with self.assertRaises(ValueError):
            inventory(self.values, "install")

    def test_reject_invalid_settings(self):
        for section, key, value in [
            ("kafka", "storage", {"path": "/"}),
            ("kafka", "tls", {"enabled": True}),
            ("kafka", "dockerImage", "image;ls"),
            ("vm", "hosts", ["one", "two"]),
        ]:
            with self.subTest(key=key):
                self.setUp()
                self.values[section][key] = value
                with self.assertRaises(ValueError):
                    inventory(self.values, "install")

    def test_no_empty_password(self):
        self.values["global"]["secrets"]["kafka"]["clientPassword"] = ""
        with self.assertRaises(ValueError):
            inventory(self.values, "install")

    def test_optional_services(self):
        del self.values["akhq"], self.values["monitoring"]
        self.assertEqual(inventory(self.values, "install")["all"]["vars"]["auxiliary"], {})
        with self.assertRaises(ValueError):
            inventory(self.values, "services")
        self.values["services"] = {"host": "outside", "akhqPassword": "examplePassword"}
        with self.assertRaises(ValueError):
            inventory(self.values, "install")

    def test_legacy_services_credentials(self):
        del self.values["akhq"], self.values["monitoring"]
        del self.values["global"]["secrets"]["akhq"]
        self.values["services"] = {"host": "k2.lab.example", "akhqPassword": "examplePassword"}
        settings = inventory(self.values, "services")["all"]["vars"]["auxiliary"]
        self.assertEqual((settings["username"], settings["password"]), ("admin", "examplePassword"))

    def test_empty_akhq_username(self):
        self.values["global"]["secrets"]["akhq"]["defaultUsername"] = ""
        with self.assertRaises(ValueError):
            inventory(self.values, "services")

    def test_services_project(self):
        self.values["global"]["secrets"]["akhq"]["defaultUsername"] = "lab-user"
        config = inventory(self.values, "services")["all"]
        settings = config["vars"]["auxiliary"]
        self.assertEqual(settings["targets"], dict.fromkeys(["akhq", "monitoring"], "k2.lab.example"))
        path = Path(__file__).parents[1] / "ansible/roles/services/templates/services.yaml.j2"
        rendered = Template(path.read_text(), undefined=StrictUndefined).render(
            **config["vars"], collector={"checksum": "test"}
        )
        services = yaml.safe_load(rendered)["services"]
        self.assertEqual(set(services), {"akhq", "monitoring"})
        self.assertEqual(services["akhq"]["environment"]["AKHQ_DEFAULT_USER"], "lab-user")
        self.assertEqual(services["akhq"]["environment"]["AKHQ_DEFAULT_PASSWORD"], "changeThisPassword")
        expected = ",".join(h + ":9092" for h in self.values["vm"]["hosts"])
        self.assertEqual(services["akhq"]["environment"]["BOOTSTRAP_SERVERS"], expected)
        self.assertEqual(services["monitoring"]["environment"]["KAFKA_ADDRESSES"], expected)

    def test_pool_and_overrides(self):
        pool = self.values["vm"]["hosts"] = ["ui", "metrics", "one", "two", "three"]
        self.values["kafka"].update(hosts=pool[2:], storage={"path": "/data/k", "nodes": {"two": "/mnt/k"}})
        self.values["akhq"] = {}
        self.values["monitoring"] = {"host": "metrics"}
        result = inventory(self.values, "install")["all"]
        brokers = result["children"]["brokers"]["hosts"]
        self.assertEqual(brokers["broker2"]["data_dir"], "/mnt/k")
        self.assertEqual(brokers["broker1"]["data_dir"], "/data/k")
        self.assertEqual(len(result["children"]["extras"]["hosts"]), 2)
        aux = result["vars"]["auxiliary"]
        self.assertEqual(aux["targets"], {"akhq": "ui", "monitoring": "metrics"})
        self.assertEqual(aux["bootstrap"], "one:9092,two:9092,three:9092")

    def test_invalid_topology(self):
        for change in ({"hosts": ["a", "b", "c"]}, {"replicas": 5},
                       {"storage": {"nodes": {"bad": "/mnt/x"}, "path": "/mnt/data"}}):
            self.setUp()
            self.values["kafka"].update(change)
            with self.assertRaises(ValueError):
                inventory(self.values, "install")

    def test_release_and_monitoring_only(self):
        from unittest.mock import patch
        self.values["vm"]["hosts"].append("four")
        self.values["akhq"] = {"install": False}
        del self.values["global"]["secrets"]["akhq"]
        del self.values["kafka"]["dockerImage"]
        self.values["monitoring"] = {}
        with patch.dict("os.environ", KAFKA_VM_KAFKA_IMAGE="site/b:1", KAFKA_VM_MONITORING_IMAGE="site/m:2"):
            config = inventory(self.values, "install")["all"]["vars"]
        self.assertEqual(config["broker_image"], "site/b:1")
        self.assertEqual(config["auxiliary"]["images"], {"monitoring": "site/m:2"})
        self.assertEqual(config["auxiliary"]["targets"], {"monitoring": "k1.lab.example"})
        self.assertNotIn("four", config["controllers"])

    def test_healthchecks_and_independent_services(self):
        root = Path(__file__).parents[1] / "ansible/roles"
        project = Template((root / "services/templates/services.yaml.j2").read_text(),
                           undefined=StrictUndefined)
        for component in ("akhq", "monitoring"):
            self.setUp()
            del self.values[component]
            config = inventory(self.values, "install")["all"]
            services = yaml.safe_load(project.render(**config["vars"], collector={"checksum": "abc"}))
            self.assertEqual(set(services["services"]), {"akhq", "monitoring"} - {component})
            for service in services["services"].values():
                self.assertEqual(service["healthcheck"]["test"][0], "CMD")
        broker = Template((root / "kafka/templates/compose.yaml.j2").read_text(),
                          undefined=StrictUndefined)
        node = config["children"]["brokers"]["hosts"]["broker1"]
        rendered = broker.render(**node, **config["vars"], cluster_id="example")
        check = yaml.safe_load(rendered)["services"]["kafka"]["healthcheck"]
        self.assertIn("k1.lab.example/9092", check["test"][-1])

    def test_both_disabled_and_legacy_image(self):
        self.values["kafka"]["image"] = self.values["kafka"].pop("dockerImage")
        self.values["akhq"] = self.values["monitoring"] = {"install": False}
        settings = inventory(self.values, "services")["all"]["vars"]
        self.assertEqual(settings["auxiliary"]["targets"], {})
        self.assertEqual(settings["broker_image"], self.values["kafka"]["image"])
