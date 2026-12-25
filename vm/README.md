# Three-VM Kafka lab

This PoC runs three combined Kafka 4 KRaft nodes with SASL_PLAINTEXT and
SCRAM-SHA-512. Use disposable credentials on a private network. Both built-in
users are privileged. The values file and rendered projects contain passwords.

## Windows dev-kit

Open Git Bash in the repository root with Docker running Linux containers.
The [dev-kit wrapper](dev-kit/deploy.sh) runs [deploy.py](deploy.py) inside Docker.
Keep two local files in vm/dev-kit/ and restrict access to your account.

- `values.yaml` contains the site configuration. Start with [values.example.yaml](values.example.yaml). Omit vm.sshKey.
- `key` contains the OpenSSH private key. Export a PuTTY PPK with PuTTYgen first.

```bash
cd vm/dev-kit
./deploy.sh verify
```

Choose one command at a time. Use install for a fresh cluster.

| Command | Action |
| --- | --- |
| `./deploy.sh install` | Install the cluster |
| `./deploy.sh upgrade` | Roll out an image change |
| `./deploy.sh services` | Apply AKHQ and Monitoring settings |
| `./deploy.sh verify` | Check the running cluster |
| `./deploy.sh smoke` | Run client tests and write results/report.html |
| `./deploy.sh test` | Run unit tests without site files |
| `./deploy.sh shell` | Open Bash in the runner |

Docker builds the runner on demand and mounts the inputs read-only.
The script remembers new SSH host keys in vm/dev-kit/known_hosts and rejects changed
keys. To verify hosts on the first connection, supply trusted entries in
that file before running. Git ignores all three local files. The Docker
network needs access to SSH and the client ports.

## Run from Linux or WSL

Prepare Docker, Compose v2, curl, ss, Python 3 and passwordless sudo on
three hosts. Verify their SSH keys in known_hosts. Provide a dedicated
directory writable by UID 1000 on each host. The installer checks the path
and requires more than 3 GiB free there. It never partitions disks.
Allow 9092 from clients, 9093 and 9096 between nodes and 8080 from Prometheus.
Leave enough disk for images, metadata and logs. Kafka retention is per
partition and provides no filesystem quota.

From this directory run the following with Python 3.12.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install ansible-core==2.19.4 robotframework confluent-kafka
install -m 600 values.example.yaml values.yaml
# Edit hosts, storage, passwords and image. Set vm.sshKey if the key is outside ~/.ssh/id_ed25519.
python -m unittest
python deploy.py install values.yaml
python deploy.py verify values.yaml
robot -v VALUES:values.yaml tests/smoke.robot
```

Keep the host order fixed. Node numbers follow that order. The installer
generates one cluster ID and writes it into /opt/qubership-kafka/identity
with the node mapping. It validates stored Kafka metadata on later runs.
An interrupted first run with inconsistent identities requires manual
inspection. Never delete existing Kafka metadata to bypass the check.

The image must exist locally on each host or be accessible to root's Docker
client. To preload it on disconnected VMs, run the following for each host
using the corresponding SSH key and username.

```sh
image=ghcr.io/netcracker/qubership-docker-kafka-4:main
docker pull "$image"
docker save "$image" | gzip -1 | ssh ubuntu@k1.lab.example 'sudo docker load'
```

A cached tag is reused. Use a new immutable reference for a release.
The installer compares image IDs across hosts. A repeat install rejects a
changed Compose definition. After a reboot, confirm the disk is mounted and
rerun install. Automatic restarts are disabled.

## Placement

vm.hosts lists all eligible VMs. By default Kafka uses the first three.
kafka.hosts overrides their selection and order. Each broker uses its own
kafka.storage.nodes entry or falls back to kafka.storage.path. Only three
combined nodes are supported in this PoC. See the [five-VM example](../docs/internal/vm-deployment/install.md#five-vms).

AKHQ and Monitoring have independent host and dockerImage fields. An empty
section such as `akhq: {}` selects the first VM. Supply the AKHQ credentials
under global.secrets.akhq. When managing either service, specify the full
desired set. To turn both off, set install to false in both blocks.
Omitting both blocks leaves installed services alone. Old services.host
values still work when both new blocks are absent.

Run `python deploy.py services values.yaml` after changing placement.
Keep the old destination in vm.hosts until the move has completed.
Every VM gets services.yaml for enabled services. Only destination hosts
pull and run their assigned images. A move briefly interrupts that service.
Update the UI URL or Prometheus target after a move.

Open http://k2.lab.example:8081 with the credentials under global.secrets.akhq.
Older files using only services.akhqPassword retain the admin login. This is an
administrative HTTP interface. Use only on an isolated network. Scrape
http://k2.lab.example:8096/metrics for cluster metrics and keep scraping
each broker on port 8080. The collector uses the existing Kafka monitoring
image and Telegraf. Grafana and Prometheus stay external.

For offline hosts, preload the two images on the selected host using the
same docker save procedure as Kafka. The default images are
ghcr.io/netcracker/qubership-docker-akhq:main and
ghcr.io/netcracker/qubership-kafka-monitoring:main. Override them with
akhq.dockerImage and monitoring.dockerImage to pin a release.

## Where to change the installer

[deploy.py](deploy.py) validates values and builds the inventory.
[cluster.yml](ansible/cluster.yml) coordinates the three hosts. It runs
preparation in parallel, upgrades one broker at a time and verifies all
brokers before marking the installation complete.

The [Kafka role](ansible/roles/kafka/tasks/main.yml) checks host and storage
identity, then selects the tasks for the requested operation.

| File | Responsibility |
| --- | --- |
| [prepare.yml](ansible/roles/kafka/tasks/prepare.yml) | Compare image IDs and render the [Compose template](ansible/roles/kafka/templates/compose.yaml.j2) |
| [install.yml](ansible/roles/kafka/tasks/install.yml) | Check for configuration changes and start brokers |
| [upgrade.yml](ansible/roles/kafka/tasks/upgrade.yml) | Replace one broker between health checks |
| [health.yml](ansible/roles/kafka/tasks/health.yml) | Check metrics, quorum and partition replication |

## Operations

- **install** stages the Compose projects, starts all three nodes and waits
  for the broker APIs, controller leader, zero follower lag, full replication
  and exporter responses.
- **verify** only inspects the running cluster. Run tests/smoke.robot separately
  from the client network. It creates qubership.vm.smoke if absent and sends
  a unique record to each partition.
- **upgrade** accepts an image change with the same settings and
  the initial addition of the Compose healthcheck on older installations. Before
  using it, check source and target compatibility, the effective minimum ISR
  of every topic, the health of all voters and that no reassignment is active.
  Use `python deploy.py upgrade values.yaml` only in a disposable lab.
  It replaces one node at a time, retains previous.yaml and stops on failure.
  It does not manage feature levels or automatic rollback. Inspect a failed
  broker before resuming. Never start concurrent deployments.
- **Monitoring** uses [this dashboard](monitoring/kafka-vm-dashboard.json)
  with the [Prometheus example](../docs/internal/vm-deployment/monitoring.md).

The runner image is built with `docker build -t kafka-vm-runner:poc .`.
It contains the Ansible installer. Robot and its client dependency run
in the dev-kit or on the management host. See the [design](../docs/internal/vm-deployment/Architecture.md)
for the relationship between the runner and the GSF Gear.
