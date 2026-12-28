"""Client-side checks for the optional Kafka VM services."""

import json
import re
import socket
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

from site_values import Site

PORTS = {"akhq": 8081, "monitoring": 8096}


def check_cluster_services(values_path):
    site = Site(values_path)
    brokers = len(site.brokers)
    http = build_opener(ProxyHandler({}), HTTPCookieProcessor())
    for name, port in PORTS.items():
        host = site.service_host(name)
        if host and name == "akhq":
            check_ui(http, host, site.secrets["akhq"], brokers)
        if host and name == "monitoring":
            check_metrics(http, host, brokers)
        for standby in set(site.addresses.values()) - {host}:
            with socket.socket() as probe:
                probe.settimeout(3)
                assert probe.connect_ex((standby, port)) != 0, f"Unexpected listener on {standby}:{port}"


def check_ui(http, host, credentials, brokers):
    url = f"http://{host}:8081"
    with http.open(url + "/", timeout=8) as response:
        assert "akhq" in response.read().decode().lower()
    try:
        with http.open(url + "/api/kafka/node", timeout=8):
            raise AssertionError("AKHQ allows anonymous access to Kafka metadata")
    except HTTPError as error:
        assert error.code == 401
    payload = {"username": credentials["defaultUsername"], "password": credentials["defaultPassword"]}
    login = Request(url + "/login", data=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json"})
    with http.open(login, timeout=10):
        pass
    with http.open(url + "/api/kafka/node", timeout=10) as response:
        assert len(json.load(response)["nodes"]) == brokers


def check_metrics(http, host, brokers):
    with http.open(f"http://{host}:8096/metrics", timeout=8) as response:
        metrics = response.read().decode()
    for name, expected in (("size", brokers), ("status", 0)):
        pattern = rf"^kafka_cluster_{name}(?:\{{.*\}})? {expected}(?:\.0+)?$"
        assert re.search(pattern, metrics, re.MULTILINE), f"Unexpected cluster {name}"
