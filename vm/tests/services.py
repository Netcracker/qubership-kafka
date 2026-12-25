"""Client-side checks for the optional Kafka VM services."""

import json
from pathlib import Path
import re
import socket
import sys
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

from robot.api import SkipExecution
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deploy import broker_hosts, service_settings


def check_cluster_services(values_path):
    values = yaml.safe_load(Path(values_path).read_text())
    settings = service_settings(values, broker_hosts(values))
    if not settings:
        raise SkipExecution("No services configured")
    http = build_opener(ProxyHandler({}), HTTPCookieProcessor())
    for name, port in (("akhq", 8081), ("monitoring", 8096)):
        host = settings["targets"].get(name)
        if host and name == "akhq":
            check_ui(http, host, settings)
        if host and name == "monitoring":
            check_metrics(http, host)
        for standby in set(values["vm"]["hosts"]) - {host}:
            with socket.socket() as probe:
                probe.settimeout(3)
                assert probe.connect_ex((standby, port)) != 0, f"Unexpected listener on {standby}:{port}"


def check_ui(http, host, settings):
    url = f"http://{host}:8081"
    with http.open(url + "/", timeout=8) as response:
        assert "akhq" in response.read().decode().lower()
    try:
        with http.open(url + "/api/kafka/node", timeout=8):
            raise AssertionError("AKHQ allows anonymous access to Kafka metadata")
    except HTTPError as error:
        assert error.code == 401
    payload = {key: settings[key] for key in ("username", "password")}
    login = Request(url + "/login", data=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"})
    with http.open(login, timeout=10):
        pass
    with http.open(url + "/api/kafka/node", timeout=10) as response:
        assert len(json.load(response)["nodes"]) == 3


def check_metrics(http, host):
    with http.open(f"http://{host}:8096/metrics", timeout=8) as response:
        metrics = response.read().decode()
    for name, expected in (("size", 3), ("status", 0)):
        pattern = rf"^kafka_cluster_{name}(?:\{{.*\}})? {expected}(?:\.0+)?$"
        assert re.search(pattern, metrics, re.MULTILINE), f"Unexpected cluster {name}"
