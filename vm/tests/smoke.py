"""External SCRAM round trip. Run only on the disposable VM lab."""

import base64
import sys
import time
import uuid

from site_values import Site
from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic


def smoke(site):
    credentials = site.secrets["kafka"]
    servers = [f"{h}:9092" for h in site.brokers]
    config = {
        "bootstrap.servers": ",".join(servers),
        "security.protocol": "SASL_PLAINTEXT",
        "sasl.mechanism": "SCRAM-SHA-512",
        "sasl.username": credentials["clientUsername"],
        "sasl.password": credentials["clientPassword"],
    }
    if site.tls:
        ca = base64.b64decode(site.parameters["kafka"]["tls"]["certificates"]["ca"]).decode()
        config.update({"security.protocol": "SASL_SSL", "ssl.ca.pem": ca})
    admin = AdminClient(config)
    metadata = admin.list_topics(timeout=10)
    assert {f"{b.host}:{b.port}" for b in metadata.brokers.values()} == set(servers)
    for server in servers:
        direct = AdminClient({**config, "bootstrap.servers": server})
        assert len(direct.list_topics(timeout=8).brokers) == len(servers)
    topic = "qubership.vm.smoke"
    if topic not in metadata.topics:
        admin.create_topics([NewTopic(topic, 3, 3)], request_timeout=15)[topic].result()
    producer = Producer({**config, "acks": "all", "message.timeout.ms": 15000})
    offsets = []
    token = uuid.uuid4().hex.encode()

    def delivered(error, message):
        if error:
            raise KafkaException(error)
        offsets.append(TopicPartition(topic, message.partition(), message.offset()))

    for partition in range(3):
        producer.produce(topic, token, partition=partition, on_delivery=delivered)
    assert producer.flush(20) == 0 and len(offsets) == 3
    consumer = Consumer({**config, "group.id": "vm-smoke", "enable.auto.commit": False})
    try:
        consumer.assign(offsets)
        seen = set()
        deadline = time.monotonic() + 20
        while len(seen) < 3 and time.monotonic() < deadline:
            msg = consumer.poll(1)
            if msg is not None:
                if msg.error():
                    raise KafkaException(msg.error())
                if msg.value() == token:
                    seen.add(msg.partition())
        assert seen == {0, 1, 2}, seen
        partitions = admin.list_topics(topic, timeout=10).topics[topic].partitions
        assert all(len(p.isrs) == 3 for p in partitions.values())
        print("Verified advertised addresses, three partitions and ISR 3")
    finally:
        consumer.close()


if __name__ == "__main__":
    smoke(Site(sys.argv[1]))
