# Kafka on virtual machines

Installs and updates Kafka, AKHQ and Monitoring on your Linux VMs. It connects
by SSH and runs the containers with Docker Compose. Kubernetes is not needed.

You can start it in three ways. The files and the result are always the same.

| Way | You need | For |
| --- | --- | --- |
| [Archive](#install-from-the-archive) | Linux, Python, SSH client | An installation by hand |
| [Docker image](#install-with-docker) | Docker | The same without Python |
| GitLab pipeline of `vm-installer` | An environment in Git | Regular deliveries to a site |

## Prepare the VMs

| Item | Requirement |
| --- | --- |
| VMs | Three or more for Kafka. AKHQ and Monitoring can share them |
| Size | 2 vCPU and 4 GiB of memory are enough for a functional test |
| Software | Linux, Docker Engine with Compose v2, Python 3.8 or later |
| Access | SSH with a key, a user with passwordless sudo |
| Storage | One mounted directory per broker, writable for UID 1000, at least 3 GiB free |
| Images | The VMs can pull the images listed under `images` |

Open these ports:

| Port | From | To |
| --- | --- | --- |
| 9092 | Clients, AKHQ, Monitoring | Kafka |
| 9093, 9096 | Kafka | Kafka |
| 8080 | Prometheus, Monitoring | Kafka metrics |
| 8081 | Administrators | AKHQ |
| 8096 | Prometheus | Monitoring |

## Install from the archive

Use any Linux machine that reaches the VMs by SSH, for example one of them. It
needs Python 3.10 or later and the OpenSSH client, but no Docker.

1. Unpack the archive and install Ansible:

   ```sh
   unzip qubership-kafka-vm-<version>.zip
   cd qubership-kafka-vm-<version>
   python3 -m venv ~/kafka-vm && . ~/kafka-vm/bin/activate
   pip install -r requirements.txt
   ```

2. Copy `values.example.yaml` to `values.yaml`. Enter the VMs, the SSH key, the
   data directory and the passwords. Keep this file private if it contains
   passwords, or set them as environment variables and write `${NAME}`.
3. Look at what will happen, then install:

   ```sh
   ./deploy.py plan
   ./deploy.py apply
   ./deploy.py verify
   ```

## Install with Docker

Put `values.yaml` and the key into one directory:

```sh
docker run --rm -v "$PWD:/site" \
  ghcr.io/netcracker/qubership-kafka-vm:<version> apply --values /site/values.yaml
```

Pass passwords written as `${NAME}` with `-e NAME` or `--env-file`.

## Commands

| Command | What it does | Changes the VMs |
| --- | --- | --- |
| `plan` | Shows for every VM what `apply` would do | no |
| `apply` | Installs, updates, repairs, adds and removes brokers | yes |
| `verify` | Fails if something is unhealthy or differs from the values | no |

There is no separate update command. Change `values.yaml` and run `apply` again.
It touches only what differs, one broker at a time. If a step fails, it stops.
Correct the cause and run `apply` again, it continues from there.

| Option | Meaning |
| --- | --- |
| `--values FILE` | Another file than `values.yaml` |
| `--replace-node NAME` | Rebuild a broker whose data disk is lost |
| `-v`, `--diff` and other options | Passed to `ansible-playbook` |

## Parameters

All defaults are in [config/defaults.yaml](config/defaults.yaml). An unknown name is an error.
Names under `parameters` match the Helm charts of Kafka.

| Parameter | Default | Description |
| --- | --- | --- |
| `nodes` | required | `name` and `host` of all VMs. The host must be reachable for clients too |
| `ssh.user`, `.port`, `.keyFile`, `.knownHostsFile` | `ubuntu`, `22`, none, none | SSH access. Relative paths start at `values.yaml` |
| `images.kafka`, `.akhq`, `.monitoring` | this release on ghcr.io | Full image names |
| `registryAuth.<registry>` | none | `username` and `password` for the pull |

The following names start with `parameters.`:

| Parameter | Default | Description |
| --- | --- | --- |
| `global.secrets.kafka` | required | Administrator and client user with passwords |
| `global.secrets.akhq` | required | Login for AKHQ |
| `global.tls.enabled` | `false` | TLS for clients and between brokers |
| `kafka.replicas` | `3` | Number of brokers, 3 or more. The first three are also controllers |
| `kafka.nodes` | the first `replicas` nodes | Names of the Kafka VMs. The order defines the broker IDs |
| `kafka.storage.path` | required | Data directory on every broker |
| `kafka.storage.nodes.<name>` | none | Another data directory on one broker |
| `kafka.heapSize` | `768` | Java heap in MiB |
| `kafka.resources.limits` | `1.5` CPU, `2048Mi` | Container limits |
| `kafka.config` | none | Broker properties, for example `log.retention.hours: "72"` |
| `kafka.environmentVariables` | topic creation off | Variables of the image, `NAME=value`. They win over `config` |
| `kafka.tls.certificates` | none | `crt`, `key` and `ca` in base64. The certificate must cover all brokers |
| `kafka.rebalance.enabled`, `.throttle` | `true`, 50 MB/s | Move partitions to new brokers, bytes per second |
| `akhq.install`, `monitoring.install` | `true` | Switch a component off |
| `akhq.node`, `monitoring.node` | the first node | Where it runs |

Kafka keeps data for seven days without a size limit. Set `log.retention.hours`
and `log.retention.bytes` to fit your disk. The size limit applies to each
partition.

Use IP addresses or names that DNS resolves. Containers do not see `/etc/hosts`
of a VM.

## Connect a client

```properties
bootstrap.servers=10.0.0.1:9092,10.0.0.2:9092,10.0.0.3:9092
security.protocol=SASL_PLAINTEXT
sasl.mechanism=SCRAM-SHA-512
sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required username="kafka-client" password="...";
```

With TLS use `SASL_SSL` and trust the CA. A client must reach **every** broker,
not only the first one. Both built-in users are administrators. Create separate
users with ACLs for applications.

## What is in this directory

| Path | Content |
| --- | --- |
| `values.example.yaml` | Copy it to `values.yaml` and fill it in. You need nothing else |
| `deploy.py` | The command that you start |
| `config/` | Defaults and the check of the values |
| `components/` | Compose file and configuration of Kafka, AKHQ and Monitoring, and the Grafana dashboard |
| `playbooks/` | The steps. `apply.yml` lists them in order |
| `common/` | Parts that do not depend on Kafka |
| `product.yaml` | Used only by the GitLab pipeline |

## What is on a VM

| Path | Content |
| --- | --- |
| `/opt/qubership-kafka/<component>/current` | Compose file, configuration and secrets of the running release |
| `/opt/qubership-kafka/<component>/releases` | The current and the previous release |
| `kafka.storage.path` | Data. `apply` never deletes it |

The containers start again after a reboot. The installer is not needed for that.
If the data disk is not mounted, Kafka stays down on purpose.
