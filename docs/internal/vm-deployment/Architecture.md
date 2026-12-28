# Architecture

## What runs

Kafka 4 runs in KRaft mode on three or more Linux VMs, one container per VM. The
first three are broker and controller, all others only broker. The images are the
same as on Kubernetes.

```mermaid
flowchart TB
    I["deploy.py · archive, Docker image or GitLab"] -->|SSH and Compose| K
    subgraph K["Three VMs"]
        B1["Kafka 1"] <-->|9093, 9096| B2["Kafka 2"]
        B2 <-->|9093, 9096| B3["Kafka 3"]
        B1 <-->|9093, 9096| B3
    end
    C["Clients"] -->|9092| K
    UI["AKHQ · 8081"] -->|9092| K
    M["Monitoring · 8096"] -->|9092, 8080| K
    P["External Prometheus"] -->|8080| K
    P -->|8096| M
```

AKHQ and Monitoring run on any VM, together with Kafka or alone. After the
installation the cluster needs nothing but Docker.

## How the deployment works

```mermaid
flowchart LR
    V["values.yaml"] --> D["deploy.py<br/>check the values,<br/>who runs what"]
    D --> P["plan.yml<br/>look at the VMs,<br/>compare, decide"]
    P --> A["apply.yml<br/>runs steps/ in order"]
    A --> F["verify.yml<br/>check the result"]
    M["kafka_cluster.py<br/>ask and change<br/>the running cluster"] --- P
    M --- A
```

| In [vm](../../../vm) | Content |
| --- | --- |
| `product.yaml` | For the pipeline: which images of the descriptor Kafka needs, which commands it has |
| `values.example.yaml` | What you fill in |
| `config/` | All defaults and the check of the values |
| `components/` | `kafka`, `akhq`, `monitoring`: Compose file, configuration and secrets of each container |
| `playbooks/` | What happens on the VMs. [apply.yml](../../../vm/playbooks/apply.yml) is the list of steps, `steps/` has one file per step |
| `playbooks/library/kafka_cluster.py` | Ansible module: is the cluster in sync, move replicas, change passwords |
| `deploy.py` | Checks the values, writes the Ansible inventory, starts a playbook |
| `common/` | The part without Kafka: SSH, upload, comparison. Consul uses a copy |
| `dev-kit/`, `tests/` | Try a change on your own VMs, build the ZIP, unit tests and smoke test |

**To add your own step**, add a file to `playbooks/steps/` and a line to `apply.yml`. For
something before or after each broker, use the marked place in `steps/replace-brokers.yml`.

## What `apply` does

1. Read every VM and show the plan.
2. If passwords or TLS change: set the passwords, stop all brokers, start them together.
3. Start missing and broken brokers. This is also the first installation.
4. Replace the others one at a time. Before each: all replicas are in sync and no
   topic depends on this broker. After each: the broker has caught up.
5. Remove brokers that left the values, after moving their data away.
6. Move partitions to new brokers.
7. Update AKHQ and Monitoring, then compare everything again.

## Decisions

- **Host network.** Clients connect to the VM addresses directly.
- **A release is a directory named by its content.** The container carries the same
  name in a label. This shows every difference between a VM and the values.
- **The cluster ID comes from the data on disk.** Only a cluster without any data gets
  a new one. An existing cluster is never formatted again.
- **A marker file on the data disk is mounted into the container.** Docker cannot
  start Kafka if the disk is missing.
- **Three controllers.** Additional brokers never change the quorum, so they can be
  added and removed at any time.
- **Passwords and TLS change with a full restart.** Brokers with different
  passwords or protocols cannot talk to each other.
