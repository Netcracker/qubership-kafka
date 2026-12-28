# Operations

`plan` shows what will change, `apply` does it, `verify` checks the cluster and
fails if a VM differs from the values.

## What healthy means

The `healthcheck` in the Compose template decides whether a container runs. The
cluster is healthy when:

- all brokers are registered, the quorum has a leader and no follower lags;
- no partition is under-replicated.

`verify` and every step of an update check this. Before a broker goes down, `apply` also requires that no reassignment is
active and that every partition keeps enough replicas without this broker.

**A topic with replication factor 1 blocks the update.** The output lists its
partitions. Raise the replication factor, or delete the topic.

## Update

Use the archive or the image of the new release with your old `values.yaml`. In
GitLab, put the new descriptor into `version.yaml`. Then run `plan` and `apply`.
One broker is down at a time. Use `acks=all` and retries in producers.

Changes of `heapSize`, `resources`, `config` and `environmentVariables` work in
the same way.

A new Kafka feature level is not enabled automatically. Finalize it separately
after the update, see the [Apache guide](https://kafka.apache.org/43/getting-started/upgrade/).
You cannot return to an older Kafka version after that.

## Add or remove brokers

Add the VM at the end of `nodes` and raise `kafka.replicas`, or lower
`kafka.replicas`. The first three brokers stay. Then run `plan` and `apply`. Keep
a removed VM in `nodes` until `apply` is done.

- A new broker starts and receives its share of the existing partitions.
- A broker that leaves first hands its partitions over, then stops.

`kafka.rebalance.throttle` limits the traffic, 50 MB/s by default. Set
`kafka.rebalance.enabled: false` to move partitions later yourself. If `apply` is
interrupted, wait until the running reassignment ends and start it again.

## Change passwords or TLS

Change `parameters.global.secrets.kafka` or `parameters.global.tls.enabled` and run `apply`. This is
**not** a rolling update: all brokers stop and start together, which takes a few
minutes. Clients need the new settings afterwards.

- Passwords can be changed only while the cluster is running.
- User names may change as well. The old built-in user stays with
  a random password and without administrator rights.
- **Do not delete SCRAM users** with `--delete-config`. In our tests with Kafka 4 a
  restart after that locked out all users. Overwrite the password instead.
- If `apply` fails in between, run it again with the same values.

## An update failed

`apply` stops at the first broker that does not recover. The others keep running.

1. Look at the log on the VM from the output:
   `sudo docker logs --tail 100 qubership-kafka-kafka-1`.
2. Correct the values, or return to the previous release.
3. Run `apply` again. It repairs the broken broker first, then continues.

## A VM was rebooted

Containers start on their own. If the data disk is not mounted, Kafka stays
down on purpose. Mount the disk and run `apply`.

## A data disk is lost

1. Mount an empty disk at the same path, owned by UID 1000.
2. Check that the other brokers are healthy.
3. Run `apply --replace-node <name>`. The broker joins empty and copies its
   replicas. Topics with replication factor 1 on this disk are lost.

Never replace two brokers at once. With three brokers this loses the quorum.

## Take over a PoC installation

`apply` recognizes a cluster of an earlier installer by its data and replaces
its brokers one at a time. The cluster ID, records and passwords stay.

1. Write new values from [values.example.yaml](../../../vm/values.example.yaml).
   The PoC limited retention to 6 hours and 64 MiB per partition. Keep that if
   the disk is small:

   ```yaml
   parameters:
     kafka:
       config:
         log.retention.hours: "6"
         log.retention.bytes: "67108864"
         log.segment.bytes: "16777216"
   ```

2. Run `plan`. All nodes must be reported as taken over.
3. Run `apply`, then `verify`.
4. Delete the old files on every VM, they contain passwords:
   - the directory `/opt/vm-installer/kafka`;
   - the **files** directly in `/opt/qubership-kafka`. Keep its directories `kafka`,
     `akhq` and `monitoring`, the new release is there.

## Diagnose

```sh
sudo docker exec -it qubership-kafka-kafka-1 bash
bin/kafka-metadata-quorum.sh --bootstrap-server <host>:9092 \
  --command-config bin/adminclient.properties describe --status
bin/kafka-topics.sh --bootstrap-server <host>:9092 \
  --command-config bin/adminclient.properties --describe --under-replicated-partitions
```
