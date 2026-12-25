# Kafka on VMs — high-level architecture

The proof of concept runs the existing Kafka 4 image on three Linux VMs.
Ansible reads one values file and drives Docker Compose over SSH. Each broker VM
runs one combined KRaft broker and controller. The cluster continues working
when the installer exits. No Kubernetes components are required.

## Runtime and installation

```mermaid
flowchart TB
    V["values.yaml"] --> A["Ansible on a laptop or CI runner"]
    R["Docker registry"] -->|image pull| D["Docker Engine on each VM"]
    A -->|SSH and Compose v2| D
    subgraph K["Three VMs on a private network"]
        B1["VM 1 · k1 · Kafka 1"] <-->|9093 and 9096| B2["VM 2 · k2 · Kafka 2"]
        B2 <-->|9093 and 9096| B3["VM 3 · k3 · Kafka 3"]
        B1 <-->|9093 and 9096| B3
        B1 --> F1["Local /var/mounts/kafka/1"]
        B2 --> F2["Local /var/mounts/kafka/2"]
        B3 --> F3["Local /var/mounts/kafka/3"]
    end
    D --> B1
    D --> B2
    D --> B3
    C["Applications · SASL_PLAINTEXT"] -->|9092| B1
    C -->|9092| B2
    C -->|9092| B3
    P["External Prometheus"] -->|8080| B1
    P -->|8080| B2
    P -->|8080| B3
    UI["AKHQ on VM 4 · 8081"] -->|9092| K
    M["Monitoring on VM 5"] -->|9092| K
    D --> UI
    D --> M
    P -->|8096| M
    G["External Grafana · copied VM dashboard"] -->|PromQL| P
```

Each VM has its own Docker Engine and its own filesystem. The infrastructure
team provides an already mounted directory on each broker VM, with optional per-host paths.
Compose binds that directory to /var/opt/kafka/data. Kafka creates the
numbered subdirectory. Nobody has to provide a disk identifier.

1. Fill in [values.yaml](install.md#example-valuesyaml) and provide an SSH
   key available to the runner. The initial run can start from a laptop.
2. Ansible validates all three hosts, renders one Compose project per VM
   and starts all three before waiting for quorum. No central Compose host
   or cross-host Docker network is involved.
3. Kafka elects a controller and replicates partitions. With three replicas
   in sync and minimum ISR 2, one broker can be restarted while writes
   continue. Clients should handle transient retries.
4. Applications bootstrap through the three VM names and connect directly
   to the leaders returned in Kafka metadata. Monitoring uses the same VM
   names on a separate port.
5. On an image change Ansible replaces one container at a time, waits for
   recovery and keeps all three data directories in place.

The diagram shows the [five-VM option](install.md#five-vms). Set akhq.host
and monitoring.host independently or let each default to the first VM.
Each managed VM gets services.yaml. Only selected components start there.
Changing placement requires an explicit services run and a short outage.
Update the Prometheus target and AKHQ URL after moving the services.

Authentication stays enabled. Traffic is unencrypted and passwords are
plain values. Use disposable credentials and isolated test data.

## How delivery fits in

```mermaid
flowchart LR
    Q["qubership-kafka · image and installer"] --> S["kafka-service · package release"]
    S --> DD["Pipeline DD · Gear, runner, Kafka, AKHQ and Monitoring"]
    DD --> M["GitLab maintenance pipeline"]
    M -->|GSF install or update| T["kafka-vm-pipeline project"]
    V["Site values.yaml"] --> J["Manual install, verify or upgrade"]
    T --> J
    J --> A["Runner image runs Ansible"]
    A -->|SSH| K["Three Kafka VMs"]
```

The first action delivers the GitLab pipeline. The second action runs it
against a site. Updating the Gear must never restart a broker. The first
PoC can skip the entire publication step and call the same Ansible entry
point directly. See [delivery and CI](delivery.md) for the working GitLab
pattern and the Kafka implementation.
