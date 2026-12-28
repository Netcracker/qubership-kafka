"""Read values.yaml like deploy.py does, without its defaults."""

import os
from pathlib import Path
import re

import yaml


class Site:
    def __init__(self, path):
        text = re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m[1], m[0]), Path(path).read_text(encoding="utf-8"))
        document = yaml.safe_load(text)
        self.parameters = document["parameters"]
        self.addresses = {n["name"]: n["host"] for n in document["nodes"]}
        kafka = self.parameters["kafka"]
        names = kafka.get("nodes") or list(self.addresses)[:kafka.get("replicas", 3)]
        self.brokers = [self.addresses[n] for n in names]
        self.secrets = self.parameters["global"]["secrets"]
        self.tls = bool((self.parameters["global"].get("tls") or {}).get("enabled")) and \
            (kafka.get("tls") or {}).get("enabled", True)

    def service_host(self, name):
        """None if the component is switched off."""
        settings = self.parameters.get(name) or {}
        if not settings.get("install", True):
            return None
        return self.addresses[settings.get("node") or next(iter(self.addresses))]
