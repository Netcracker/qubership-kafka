# PoC deployment parameters and first installation

## Example values.yaml

Copy this example into a local values.yaml for the [installer](../../../vm/README.md).
It follows the [Kafka chart values](../../../operator/charts/helm/kafka/values.yaml)
where practical. It is a VM input example, not a Helm override.
Replace the addresses, SSH key path and sample passwords.

```yaml
vm:
  user: deploy
  sshKey: /home/deploy/.ssh/id_ed25519
  hosts:
    - k1.lab.example
    - k2.lab.example
    - k3.lab.example

global:
  secrets:
    kafka:
      disableSecurity: false
      adminUsername: poc-admin
      adminPassword: PocAdmin123
      clientUsername: poc-client
      clientPassword: PocClient123

kafka:
  dockerImage: ghcr.io/netcracker/qubership-docker-kafka-4:main
  heapSize: 1024
  storage:
    path: /var/mounts/kafka
  kraft:
    enabled: true
  tls:
    enabled: false
  enableAuthorization: true
```

* vm.hosts is the VM pool. The default broker list is the first three.
  kafka.hosts sets the ordered mapping to broker IDs 1, 2 and 3. Keep
  that mapping and each data path stable after initialization.
* heapSize is in MiB. Use RF 3 and minimum ISR 2 for this profile.
* The image name comes from the [demo](../../../demo/docker-compose.yml).
  The PoC reuses cached images and compares the three image IDs.
  Pin a digest for reproducible installs. Select a different explicit digest
  for an upgrade. A moving tag alone cannot reproduce a test.
* vm, kafka.dockerImage and kafka.storage.path are VM installer inputs. Passwords
  are literal strings. Keep the file local and restrict access. In CI use
  a file variable named KAFKA_VALUES containing this same text. The SSH
  private key stays in a file accessible to the runner. Only its path goes
  in values. Omit credentials from logs and artifacts.

## Five VMs

Use the following VM and component blocks. Replace the sample credentials. The first broker has a different
mount. The other two use the common directory. No disk ID is required.

```yaml
vm:
  user: ubuntu
  hosts: [ui, k1, k2, k3, metrics]
global:
  secrets:
    kafka:
      adminUsername: poc-admin
      adminPassword: changeMeAdmin
      clientUsername: poc-client
      clientPassword: changeMeClient
    akhq:
      defaultUsername: lab-admin
      defaultPassword: changeMePlease
kafka:
  replicas: 3
  hosts: [k1, k2, k3]
  dockerImage: ghcr.io/netcracker/qubership-docker-kafka-4:main
  storage:
    path: /var/mounts/kafka
    nodes:
      k1: /data/kafka
akhq:
  host: ui
  dockerImage: ghcr.io/netcracker/qubership-docker-akhq:main
monitoring:
  host: metrics
  dockerImage: ghcr.io/netcracker/qubership-kafka-monitoring:main
```

Clients use k1:9092,k2:9092,k3:9092. Only these three addresses appear
in Kafka metadata. The UI is at http://ui:8081. Prometheus scrapes
metrics:8096/metrics and the three broker exporters on 8080. Each omitted
component host defaults to vm.hosts[0], even when it is a service-only VM.
Only broker hosts need Kafka storage. Every managed VM needs SSH, sudo,
Python and Docker Compose. Use the [Windows dev-kit](../../../vm/README.md#windows-dev-kit)
or the same installer from Linux.

## What to request from infrastructure

| Item | Example for the lab |
| --- | --- |
| Compute | Three Linux VMs with Python 3, Docker Engine and Compose v2. Start with 2 vCPU and 4 GiB RAM per VM for a small functional test |
| Access | SSH on 22, known host keys, deploy user with permission to manage Docker and write configuration |
| Storage | A separate writable directory on each broker VM, already mounted at /var/mounts/kafka. Allow container UID 1000 and GID 0 to write |
| Network | All hosts resolve each other. Runner and client can resolve and reach all three names. Each VM can pull the image |
| Ports | Client and admin 9092, Kafka peers 9093 and 9096, Prometheus 8080 and 8096, AKHQ 8081. Use a private lab network |

## One VM after rendering

The installer writes /opt/qubership-kafka/compose.yaml on each broker host.
Use Linux host networking and the same project name on every run.
The following fragment illustrates the mount in the Kafka service.

```yaml
network_mode: host
read_only: true
tmpfs:
  - /tmp
volumes:
  - type: bind
    source: /var/mounts/kafka
    target: /var/opt/kafka/data
    bind:
      create_host_path: false
```

The infrastructure team owns mounting and formatting. The installer checks
that the directory exists and is writable. For the example where the supplied
path is itself a mount point, check it with mountpoint before starting.
For a subdirectory, confirm the expected parent mount with the VM owner.
An empty fallback directory on the root filesystem can pass a write test.
Never create the source automatically or run disk provisioning commands.

There are two **Kafka** identifiers generated internally. The installer
assigns the node number from host order and generates one KRaft cluster ID
with kafka-storage.sh random-uuid on first install. Save the same ID and
host mapping on all three hosts under /opt/qubership-kafka before starting.
Recover this information on retries and compare with existing meta.properties.
Stop on conflicting identities or missing data on a previously installed node.
Neither identifier describes the disk.

Selected environment settings for k2 follow. The installer also maps the four
credential values directly to ADMIN_USERNAME, ADMIN_PASSWORD, CLIENT_USERNAME
and CLIENT_PASSWORD. Reject empty credentials before calling Compose.

```dotenv
KRAFT_ENABLED=true
KRAFT_CLUSTER_ID=<generated-once>
PROCESS_ROLES=broker,controller
BROKER_ID=2
HOST_NAME=k2.lab.example
BROKER_HOST_NAME=k2.lab.example
VOTERS=1@k1.lab.example:9096,2@k2.lab.example:9096,3@k3.lab.example:9096
CONF_KAFKA_CONTROLLER_QUORUM_BOOTSTRAP_SERVERS=k1.lab.example:9096,k2.lab.example:9096,k3.lab.example:9096
HEAP_OPTS=-Xms1024m -Xmx1024m
REPLICATION_FACTOR=3
CONF_KAFKA_MIN_INSYNC_REPLICAS=2
DISABLE_SECURITY=false
ENABLE_SSL=false
ENABLE_AUTHORIZATION=true
```

Restrict the rendered file to the deployment account. Docker administrators
can see container environment values. The [entrypoint](../../../docker-kafka/4/docker-entrypoint.sh)
creates /var/opt/kafka/data/2 inside the container. On k2 the same records
appear under /var/mounts/kafka/2. Keep /tmp disposable.

## First run and client test

1. Validate the values and infrastructure on all hosts. Resolve the image,
   pull it everywhere and check Compose configuration without logging values.
2. Save cluster identity and render all three projects. Start all three with
   Compose in detached mode before waiting for the first leader.
3. Confirm three voters, one elected controller and three brokers. Create
   orders.created with three partitions and replication factor three.
4. Run a producer and consumer from a separate machine. Repeat install and
   verify that container IDs and stored records remain unchanged.

Java client properties for the isolated smoke test follow.

```properties
bootstrap.servers=k1.lab.example:9092,k2.lab.example:9092,k3.lab.example:9092
security.protocol=SASL_PLAINTEXT
sasl.mechanism=SCRAM-SHA-512
sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required username="poc-client" password="PocClient123";
```

Use acks=all on the producer. Give the consumer group.id=orders-test and
auto.offset.reset=earliest for its first read. Produce order-001 and verify
the consumer receives it. Repeat with a wrong password and expect rejection.
Both built-in accounts have superuser access in this image. Use poc-client
only for the lab. Application ACL testing needs a separate limited user.

A client that reaches k1 but cannot resolve k2 may fail only when a partition
leader moves. Inspect returned metadata and check all three advertised
addresses from the client machine. No load balancer is required.
