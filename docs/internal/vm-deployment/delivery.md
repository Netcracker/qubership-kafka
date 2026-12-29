# Delivery

A GitHub release produces the same installer twice.

```mermaid
flowchart LR
    G["GitHub release"] --> Z["ZIP on the release page"]
    G --> R["Images on ghcr.io"]
    Z -->|by hand| K["Kafka VMs"]
    R -->|registry proxy| D["Descriptor kafka-vm"]
    D -->|link in version.yaml| J["GitLab project of the site"]
    J -->|runs the image| K
```

| Artifact | Built by |
| --- | --- |
| `qubership-kafka-vm-<version>.zip` | [vm/dev-kit/package.sh](../../../vm/dev-kit/package.sh) in the release workflow |
| `ghcr.io/netcracker/qubership-kafka-vm:<version>` | [vm/Dockerfile](../../../vm/Dockerfile) with the other images |
| Descriptor `kafka-vm` | `kafka-service`, job `build kafka vm manifest` |

The descriptor is separate from the ones for Kubernetes and contains only what the
VMs need:

| `deploy_param` | Image | Name in `values.yaml` |
| --- | --- | --- |
| `vmDeployer` | `qubership-kafka-vm`, installs everything else | none |
| `dockerKafka` | `qubership-docker-kafka-4` | `images.kafka` |
| `dockerAkhq` | `qubership-docker-akhq` | `images.akhq` |
| `kafkaMonitoring` | `qubership-kafka-monitoring` | `images.monitoring` |

[product.yaml](../../../vm/product.yaml) connects the first and the last column.

## Release checklist

1. The ZIP is on the release page. Its `config/defaults.yaml` names the images of this release.
2. The job `build kafka vm manifest` in the tag pipeline of `kafka-service` is green. It fails
   if one of the four images has no release tag. Its log and `kafka-vm.properties` name the
   version of the descriptor.
3. On the site, put the link to the descriptor into
   `environments/<environment>/applications/kafka/version.yaml` and run the pipeline.

## Try a change before a release

[dev-kit/deploy.sh](../../../vm/dev-kit/deploy.sh) builds the image from the working
copy and runs it. Create `vm/dev-kit/site/` with `values.yaml` and the SSH key, Git
ignores it. Passwords written as `${NAME}` go to `.env`.

```sh
cd vm/dev-kit
./deploy.sh plan
./deploy.sh apply
./deploy.sh smoke
```

`smoke` writes to the topic `qubership.vm.smoke` with a client outside the cluster
and checks AKHQ and Monitoring. The tests without VMs:

```sh
pip install -r vm/requirements.txt
python -m unittest discover -s vm/tests -p 'test_*.py'
```
