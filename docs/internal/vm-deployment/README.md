# Qubership Kafka on virtual machines

See the [task description and PoC status](Task.md) for the scope, repository responsibilities and remaining work.

Start with [Architecture and diagrams](Architecture.md), then use the
[example values.yaml](../../../vm/values.example.yaml) to prepare the lab.
Follow the [PoC commands](../../../vm/README.md) for the implemented subset.
This directory also describes target behavior for future release qualification.

## First PoC

Run three Kafka 4 KRaft nodes on three prepared Linux VMs. Place AKHQ
and Monitoring alongside them or on [separate VMs](install.md#five-vms).
Use the [Windows dev-kit](../../../vm/README.md#windows-dev-kit) to run
the installer locally. GSF delivers the same installer via GitLab.

| Step | Read | Outcome |
| --- | --- | --- |
| 1 | [Installation and clients](install.md) | Three hosts, plain values, mounted directories and a working client |
| 2 | [Monitoring](monitoring.md) | External Prometheus scrapes all three nodes and Grafana displays a copy of the dashboard |
| 3 | [Operations](operations.md) | Repeat install, restart one node, roll an image and recover from a failed update |
| 4 | [Delivery and CI](delivery.md) | Publish the installer once and use GSF to install the GitLab pipeline |

## Ready to start when

- [ ] Three VMs have reachable names, SSH access, Docker Compose v2 and Python.
- [ ] Each broker VM has its own writable /var/mounts/kafka directory.
- [ ] The runner and client can reach all brokers. The VMs can pull the image.
- [ ] Two tested broker image versions are available for the upgrade exercise.
- [ ] The monitoring team can add targets and import a Grafana dashboard.

The first successful milestone is an external client reading its record
after a broker restart, with all three replicas back in sync. Then verify
that a second install causes no restarts and that an upgrade stops safely
if the first broker fails.

Use a private lab with disposable passwords and data. The PoC keeps SCRAM
authentication, disables TLS and accepts cleartext configuration. Combined
broker and controller roles simplify the test. For critical installations
review [Apache's KRaft guidance](https://kafka.apache.org/43/operations/kraft/)
and qualify dedicated controllers, protected credentials, encrypted
connections, guarded automatic startup and recovery separately.
