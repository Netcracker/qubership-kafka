This section describes using integration tests based on [Robot Framework](http://robotframework.org).

Base docker image for Integration Tests: [qubership-docker-integration-tests](https://github.com/Netcracker/qubership-docker-integration-tests).

Test case IDs, tags and links to OpenSpec specs follow [CONVENTIONS.md](CONVENTIONS.md).

# Run Tests Locally

For the full local setup (Docker Compose stack, build instructions, and test commands) see [How to run demo](../demo/README.md).

# Test Suites

Suites are grouped by OpenSpec domain (see `openspec/config.yaml`): `robot/tests/<domain>/` (suites with their own prerequisites or helpers may sit in a subfolder). Shared keywords and libraries are in `robot/tests/shared/`.

Tags are set per test case. The table lists each suite's tags, and the `kafka` tag is on most test cases as well.
Every test case also carries its domain as a `domain:<domain>` tag (`domain:availability`, `domain:backup`,
`domain:configuration`, `domain:lifecycle`, `domain:messaging`, `domain:monitoring`, `domain:replication`,
`domain:security`, `domain:topic-management`), so a whole domain can be run with `robot -i domain:<domain>`.
Run a subset with `robot -i <tag>`.

| Suite | Tags | What it covers | Runs when |
| --- | --- | --- | --- |
| `topic-management/crud/topic_tests.robot` | `kafka_crud` | Topic creation, change, and deletion | Always (no exclusion rules) |
| `messaging/consumer_producer_tests.robot` | `kafka_consumer_producer` | Produce and consume a message end-to-end | Always (no exclusion rules) |
| `configuration/native_config/native_config_tests.robot` | `kafka_crud`, `native_config` | Kafka CR `config` and `CONF_KAFKA_*` `environmentVariables` are applied to all brokers | Kafka is managed by the operator (`KAFKA_IS_MANAGED_BY_OPERATOR` is not `false`) and `EXTERNAL_KAFKA` is not defined |
| `backup/topics/backup.robot` | `domain:backup`, `backup`, `full_backup`, `full_restore`, `granular_backup`, `granular_restore`, `find_backup`, `backup_deletion`, `unauthorized_access`, `not_evictable`, `restore_by_regex` | Full and granular backup and restore, restore from timestamp, backup lookup and deletion, unauthorized access, non-evictable backups, topic-regex restore | `BACKUP_DAEMON_HOST` and `BACKUP_DAEMON_PORT` are set. The `unauthorized_access` test also needs `BACKUP_DAEMON_USER` and `BACKUP_DAEMON_PASSWORD` |
| `backup/topics/backup_v2.robot` | `domain:backup`, `backup`, `backup_v2`, `backup_v2_aliases` | Backup v2 to the default S3 alias container, with restore and cleanup | `BACKUP_DAEMON_HOST` and `BACKUP_DAEMON_PORT` are set and `S3_ENABLED=true` |
| `backup/acl/acl_backup.robot` | `acl_backup` | Full backup and restore of ACLs | Identity provider settings (`IDENTITY_PROVIDER_URL`, `_USERNAME`, `_PASSWORD`, `_REGISTRATION_TOKEN`) are set, `BACKUP_DAEMON_HOST` and `BACKUP_DAEMON_PORT` are set, and `EXTERNAL_KAFKA` is not defined |
| `security/acl/acl_tests.robot` | `acl`, `acl_all_allow`, `acl_read_deny`, `acl_by_ip` | Produce and consume under allow-all ACL, read-deny ACL, and IP-based deny ACL | Identity provider settings are set and `EXTERNAL_KAFKA` is not defined |
| `monitoring/alerts.robot` | `prometheus`, `kafka_prometheus_alert`, `kafka_is_degraded_alert`, `kafka_is_down_alert` | `KafkaIsDegradedAlert` and `KafkaIsDownAlert` fire in Prometheus (retried up to 3 times) | `PROMETHEUS_URL` is set and `EXTERNAL_KAFKA` is not defined |
| `monitoring/metrics.robot` | `prometheus`, `jmx_metrics`, `unclean_leader_election_metric` | JMX metrics and the unclean leader election metric are exposed to Prometheus | `PROMETHEUS_URL` is set and `EXTERNAL_KAFKA` is not defined |
| `availability/ha_tests.robot` | `kafka_ha`, `kafka_ha_without_zookeeper`, `kafka_ha_without_kafka_master` | Produce and consume with ZooKeeper unavailable, and with the Kafka master unavailable | `OS_URL` is set and `EXTERNAL_KAFKA` is not defined. The without-ZooKeeper test also needs `ZOOKEEPER_HOST` |
| `security/hardening_tests.robot` | `kafka_container_hardening` | Container hardening checks for all Kafka and supplementary service pods | Always (no exclusion rules) |
| `lifecycle/image_tests/image_tests.robot` | `kafka_images` | Image tags of the resources listed in `MONITORED_IMAGES` match the expected tags | `MONITORED_IMAGES` is set |
| `security/password_change/password_change.robot` | `kafka_password_change` | Client password change | `OS_URL` is set, `EXTERNAL_KAFKA` is not defined, Kafka is managed by the operator, and `KAFKA_DISABLE_SECURITY` is not `true` |
| `topic-management/rebalance_topic/rebalance_topic.robot` | `rebalance` | Rebalance a topic's replicas | `EXTERNAL_KAFKA` is not defined. At run time the test passes without running if the cluster has fewer than 3 brokers |
| `security/kafka_user/kafka_user.robot` | `domain:security`, `kafka_user` | `KafkaUser` CR processing: generated and pre-created secret, SCRAM user, ACLs, produce/consume with generated credentials | The KafkaUser configurator is enabled and `KAFKA_DISABLE_SECURITY` is not `true` |

Each folder with a `tags_exclusion.py` defines which tags are excluded when prerequisites are missing.
For example, `acl` and `acl_backup` are excluded without identity provider settings, `domain:backup` without
`BACKUP_DAEMON_HOST`/`BACKUP_DAEMON_PORT`, `unauthorized_access` without backup daemon credentials,
`backup_v2` unless `S3_ENABLED=true`, and `acl`, `acl_backup`, `prometheus`, `kafka_ha`, `native_config`,
`kafka_password_change`, and `rebalance` are excluded when `EXTERNAL_KAFKA` is set.
Check the `tags_exclusion.py` in the suite's folder for the exact conditions.

# Library Unit Tests

Unit tests for `robot/tests/shared/lib` live in `unit-tests/` and need `kafka-python` and `robotframework`:

```bash
python -m unittest discover -s unit-tests
```

# Mandatory Test Coverage

Every change to the repository **must** be tested with at minimum:

- **Smoke tests** — topic CRUD and consumer/producer (`-i kafka_crud -i kafka_consumer_producer`)
- **Backup tests** — full backup/restore cycle (`-i domain:backup`)

Run from the `demo/` directory:

```bash
# Smoke tests
docker-compose exec integration-tests robot -i kafka_crud -i kafka_consumer_producer ./tests

# Backup tests
docker-compose exec integration-tests robot -i domain:backup ./tests

# Full suite
docker-compose exec integration-tests robot ./tests
```
