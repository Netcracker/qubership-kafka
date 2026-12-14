# Spec Delta

## Purpose

Topic configuration (partitions, replication factor, topic properties) and ACLs are operational state that is not
kept anywhere else, so losing a topic means losing how it was set up. The Kafka backup daemon saves that
configuration as snapshots and restores topics and ACLs from them. Messages are not backed up.

## ADDED Requirements

### Requirement: Topic configuration backup

A backup SHALL store, for each selected topic, its name, partition count, replication factor and topic
configuration; it SHALL NOT store messages. `POST /backup` without a body SHALL back up all topics. A body with
`dbs` SHALL back up only the listed topics, and a body with `topic_regex` SHALL back up only topics whose names match
the expression from their start. A backup SHALL fail when a topic listed in `dbs` does not exist. The response SHALL
be the backup ID, a timestamp folder name such as `20190321T080000`.

#### Scenario: Full backup captures all topics

- **WHEN** a full backup is requested
- **THEN** the backup completes without failure and contains every topic of the cluster

#### Scenario: Granular backup of listed topics

- **WHEN** a backup is requested with `dbs` naming some topics
- **THEN** only those topics are in the backup

#### Scenario: Granular backup by topic regex

- **WHEN** a backup is requested with a `topic_regex`
- **THEN** only topics whose names match the expression are in the backup

#### Scenario: Backup of a missing topic fails

- **WHEN** a backup is requested with `dbs` naming a topic that does not exist
- **THEN** the backup is reported as failed

#### Scenario: Regex matching no topic produces an empty backup

- **WHEN** a backup is requested with a `topic_regex` that matches no topic
- **THEN** the backup completes without failure and contains no topic

### Requirement: Topic restore

`POST /restore` SHALL restore the backup named by `vault`, or, when only `ts` is given, the first backup with an
equal or newer timestamp. A restored topic SHALL be created with the partition count, replication factor and
configuration stored in the backup. Without `dbs`, topics that already exist SHALL be skipped and the others
created; `topic_regex` SHALL limit the restored topics to matching names. The response SHALL be a task ID whose
status `GET /jobstatus/<task_id>` reports.

#### Scenario: Deleted topic is restored with its configuration

- **WHEN** a backed-up topic is deleted and the backup is restored
- **THEN** the topic exists again with the stored partition count and configuration

#### Scenario: Restore by timestamp

- **WHEN** a restore is requested with the timestamp of a backup and no `vault`
- **THEN** that backup is restored

#### Scenario: Restore by topic regex

- **WHEN** a restore is requested with a `vault` and a `topic_regex`
- **THEN** only the matching topics are restored

#### Scenario: Full restore skips existing topics

- **WHEN** a restore without `dbs` is run while some backed-up topics exist
- **THEN** the missing topics are created and the existing ones are left unchanged

#### Scenario: Restore of an unknown backup fails

- **WHEN** a restore is requested with a `vault` that does not exist
- **THEN** the task is reported as failed and no topic is created

### Requirement: Granular restore is all or nothing

With `dbs`, the listed topics SHALL be created together: when any of them already exists or cannot be created,
none SHALL be created.

#### Scenario: Granular restore with an existing topic creates nothing

- **WHEN** a restore with `dbs` lists a topic that already exists
- **THEN** the restore fails and none of the listed topics is created

### Requirement: ACL backup and restore

With `"mode":"acl"`, a backup SHALL also store all ACLs of the cluster, and a restore SHALL also create all ACLs
stored in the backup, whatever topics are selected. ACL backup and restore require Kafka authorization to be
enabled (see `security/authorization`).

#### Scenario: ACLs are restored with topics

- **WHEN** topics and their allow and deny ACLs are backed up with `mode` `acl`, deleted, and restored with `mode`
  `acl`
- **THEN** the topics and the same ACLs exist again

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The ACL backup does not store the resource pattern type, and the restore recreates every ACL as `LITERAL`. A
  `PREFIXED` ACL therefore comes back as a literal ACL for the prefix string, silently changing which resources it
  covers. No pattern-type behaviour is specified until this is fixed.
- `docs/public/backup-daemon.md` states that a restore cannot run without `dbs`, and calls the regex parameter
  `topic-regex`. The API accepts a restore without `dbs` and the parameter is `topic_regex`.
