# PoC runbook

Use the same [values file](install.md#example-valuesyaml) for install,
verify and upgrade. Run one operation per cluster at a time. Use a single control path during maintenance. The GitLab resource group
serializes jobs within one project. It cannot lock a separate laptop run.

## Health and readiness

Docker Compose has one healthcheck per container. Kafka probes the local
client listener and metrics endpoint. AKHQ checks its HTTP root. Monitoring
checks /metrics. After the startup grace period three failed checks at
30-second intervals mark a container unhealthy. Inspect with
`docker compose ps` or `docker compose -f services.yaml ps` in /opt/qubership-kafka.
Docker does not restart a live unhealthy process or withdraw broker
addresses. There is no Kubernetes-style readiness routing. Recovery after
a VM reboot or process exit is manual in this lab.

Ansible applies a stronger gate during deployment. It checks Kafka through
authenticated CLI calls, requires a controller leader, zero follower lag,
three broker API responses and no under-replicated partitions. It also
checks local metrics and Docker health where available. AKHQ must serve
the UI and Monitoring must report three brokers. Run smoke to test real
client traffic and authenticated AKHQ access. External monitoring continues
after the runner exits.

## First acceptance test

| Action | Expected result |
| --- | --- |
| Install on three prepared VMs | One combined node on each host, one elected controller and three registered brokers |
| Produce order-001 from outside Docker | Consumer reads the same record from orders.created |
| Repeat install with identical inputs | No container replacement, same Kafka cluster ID, previous record available to a new group |
| Stop k2, then produce order-002 with acks=all | After any leader election, writes succeed with two in-sync replicas. No other broker is stopped |
| Start k2 using the same directory | Three brokers recover, ISR returns to three, consumer sees both records |
| Change a hostname or reorder hosts | Installer rejects the changed node mapping before any restart |
| Try a nonexistent data path | Preflight fails before Compose creates a directory |

Use the Kafka CLI in /opt/kafka on a running broker for diagnosis. The image
generates bin/adminclient.properties with the lab credentials.

```sh
bin/kafka-metadata-quorum.sh --bootstrap-server k1.lab.example:9092 \
  --command-config bin/adminclient.properties describe --status
bin/kafka-topics.sh --bootstrap-server k1.lab.example:9092 \
  --command-config bin/adminclient.properties --describe --topic orders.created
bin/kafka-topics.sh --bootstrap-server k1.lab.example:9092 \
  --command-config bin/adminclient.properties --describe --under-replicated-partitions
```

## Patch example — Kafka 4.3.0 to 4.3.1

Use two actual image digests verified to contain these versions. The example
does not assume matching registry tags. Save the running digest and Compose
file before changing kafka.dockerImage. Leave hosts, directory and credentials
unchanged. Do not change feature levels in a patch test.

1. **Preflight.** Confirm all brokers and voters are healthy, a leader
   exists, no reassignment is running and no partitions are offline or
   under-replicated. For every affected partition, including internal topics,
   verify that removing the chosen broker leaves at least its configured
   minimum ISR. Refuse to start if k3 is already down.
2. **Stage.** Pull the new image on all hosts before stopping anything.
   Run a continuous producer with numbered records and a consumer. Record
   acknowledged IDs and latency.
3. **Roll** in kafka.hosts order, one broker at a time. The controller
   may move. Before each stop the upgrade checks cluster health, rejects
   active reassignments and checks for RF 3 and compatible topic minimum
   ISR. Compose uses a 90 second stop grace period. Ansible copies the old
   definition to previous.yaml when it changes and checks the new image ID.
4. **Wait** for the health gate on that broker. Failed checks retry up to
   12 times with a five-second delay plus CLI runtime. A failure stops the
   play. Repeat for brokers 2 and 3. Check all three again before applying
   auxiliary services. Compare acknowledged and consumed IDs and run smoke.
5. For older PoC installations the first upgrade can add the built-in
   healthcheck with the same image. Run upgrade before repeating install
   on those installations. Arbitrary Compose changes are rejected.

## Interrupted or failed upgrade

If k1 fails to start, keep k2 and k3 running. Check the container log, free
space, data mount, ownership and settings. Restore the previous Compose file
and digest on k1 only if the version pair permits rollback at the current
feature levels. Otherwise fix forward. Never overwrite data with an earlier
directory to roll back an image.

If the runner disappears, verify the live digest and health of each host
before resuming. Skip healthy upgraded nodes. Never start the next restart
while another broker is unavailable.

## Reboot and storage loss

For the first test use manual starts through Ansible after host reboots.
Leave Docker automatic restart disabled. Confirm the mount and existing
Kafka metadata before starting. If k2 loses its mount, restore the original
mount first. If its data is lost, stop the experiment and use a separate
recovery procedure or explicitly provision a fresh disposable lab.

The [current entrypoint](../../../docker-kafka/4/docker-entrypoint.sh)
runs storage format with --ignore-formatted and removes quorum-state and
.lock on specific paths. A direct start against empty storage can initialize
a new directory. Use disposable data. Before unattended operation, qualify
a guarded start in the shared image and a systemd unit that checks mounts
on every boot. Preserve the existing Kubernetes defaults.

## Beyond the PoC

For a 4.2 to 4.3 upgrade, roll the binaries first, verify stability and
finalize features in a separate approved operation following the
[Apache upgrade guide](https://kafka.apache.org/43/getting-started/upgrade/).
Metadata downgrade across that change is unsupported. Treat it as a forward
recovery boundary. Test disk replacement, dedicated controllers, certificate
rotation and disaster recovery separately before a production rollout.
