# Copyright 2024-2026 NetCracker Technology Corporation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import sys
import time

from PlatformLibrary import PlatformLibrary

environ = os.environ
managed_by_operator = environ.get("KAFKA_IS_MANAGED_BY_OPERATOR")
external = environ.get("EXTERNAL_KAFKA") is not None
namespace = environ.get("KAFKA_OS_PROJECT")
kafka = environ.get("KAFKA_HOST")
kafka_cr_name = environ.get("KAFKA_CR_NAME") or kafka
kafka_api_group = environ.get("KAFKA_API_GROUP") or "netcracker.com"
backup_daemon = environ.get("BACKUP_DAEMON_HOST")
KRAFT_MIGRATION_FINISHED_STATUS = "Migration finished succesfully"
# Do not fail on a Failed condition from a previous reconcile cycle before the
# operator processes the updated Kafka CR and clears the old conditions.
FAILED_STATE_GRACE_SECONDS = 180


def get_timeout() -> int:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg.isdigit():
        return int(arg)
    return int(environ.get("SERVICE_CHECKER_SCRIPT_TIMEOUT", "600"))


timeout = get_timeout()
# Kafka can be updated by the operator node-by-node (rolling upgrade). During such an
# upgrade all deployments may momentarily report "ready" in the gap between two pods
# being rolled, so a single ready observation is not enough to assume the cluster is
# stable. Require several consecutive ready observations spaced apart in time before
# proceeding, so an in-progress rolling upgrade is reliably detected.
stability_checks = int(environ.get("READINESS_STABILITY_CHECKS", 3))
stability_retry_delay = int(environ.get("READINESS_STABILITY_RETRY_DELAY", 20))


def deployments_ready(k8s_lib) -> bool:
    deployments = k8s_lib.get_deployment_entities_count_for_service(namespace, kafka)
    ready_deployments = k8s_lib.get_active_deployment_entities_count_for_service(namespace, kafka)
    if backup_daemon:
        print(f'Adding Kafka Backup Daemon to check')
        deployments += k8s_lib.get_deployment_entities_count_for_service(namespace, backup_daemon, 'component')
        ready_deployments += k8s_lib.get_active_deployment_entities_count_for_service(namespace, backup_daemon, 'component')
    print(f'[Check status] deployments: {deployments}, ready deployments: {ready_deployments}')
    return deployments == ready_deployments and deployments != 0


def get_kafka_cr(k8s_lib, api_group: str, cr_namespace: str, cr_name: str):
    try:
        return k8s_lib.get_custom_resource(f"{api_group}/v1", "Kafka", cr_namespace, cr_name)
    except Exception as e:
        if getattr(e, "status", None) == 404:
            return None
        raise


def evaluate_kraft_migration(cr):
    if not cr:
        return "not_applicable", "Kafka CR not found"

    kraft = (cr.get("spec") or {}).get("kraft") or {}
    if not kraft.get("migration"):
        return "not_applicable", "KRaft migration is not configured"

    status = cr.get("status") or {}
    conditions = status.get("conditions") or []
    if any(condition.get("type") == "Failed" for condition in conditions):
        return "failed", "Kafka reconciliation failed during KRaft migration"

    migration_status = (status.get("kraftMigrationStatus") or {}).get("status", "")
    if migration_status != KRAFT_MIGRATION_FINISHED_STATUS:
        return "in_progress", f"KRaft migration status: {migration_status or 'not started'}"

    reconciliation_completed = any(
        condition.get("type") == "Successful" and str(condition.get("status")).lower() == "true"
        for condition in conditions
    )
    if not reconciliation_completed:
        return "in_progress", "KRaft migration finished, waiting for reconciliation cycle to complete"

    return "completed", "KRaft migration completed"


def get_effective_timeout(cr, base_timeout: int) -> int:
    kraft = ((cr or {}).get("spec") or {}).get("kraft") or {}
    if not kraft.get("migration"):
        return base_timeout
    # Migration has several sequential waits bounded by migrationTimeout.
    migration_timeout = int(kraft.get("migrationTimeout") or 600)
    return max(base_timeout, migration_timeout * 4)


if __name__ == '__main__':
    time.sleep(20)
    if external:
        if not backup_daemon:
            print(f'Kafka is external, there is no way to check its state')
            time.sleep(30)
            exit(0)
        else:
            print(f'Kafka is external, but Backup Daemon persist, checking its state')
    print("Checking Kafka deployments are ready")
    try:
        k8s_lib = PlatformLibrary(managed_by_operator)
    except Exception as e:
        print(e)
        exit(1)
    consecutive_ready = 0
    failed_since = None
    timeout_start = time.time()
    while time.time() < timeout_start + timeout:
        try:
            if not external:
                cr = get_kafka_cr(k8s_lib, kafka_api_group, namespace, kafka_cr_name)
                migration_state, migration_message = evaluate_kraft_migration(cr)
                if migration_state != "not_applicable":
                    timeout = get_effective_timeout(cr, timeout)
                    if migration_state == "failed":
                        if failed_since is None:
                            failed_since = time.time()
                        if time.time() - failed_since >= FAILED_STATE_GRACE_SECONDS:
                            print(migration_message)
                            exit(1)
                        print(f'[Check status] {migration_message} (waiting {FAILED_STATE_GRACE_SECONDS}s grace period)')
                        consecutive_ready = 0
                        time.sleep(10)
                        continue
                    failed_since = None
                    if migration_state != "completed":
                        print(f'[Check status] {migration_message}')
                        consecutive_ready = 0
                        time.sleep(10)
                        continue
            ready = deployments_ready(k8s_lib)
        except Exception as e:
            print(e)
            consecutive_ready = 0
            time.sleep(10)
            continue
        if ready:
            consecutive_ready += 1
            print(f'Kafka deployments are ready ({consecutive_ready}/{stability_checks} consecutive checks)')
            if consecutive_ready >= stability_checks:
                print("Kafka deployments are ready and stable")
                time.sleep(30)
                exit(0)
            time.sleep(stability_retry_delay)
        else:
            if consecutive_ready:
                print('Kafka deployments became not ready, resetting stability counter '
                      '(rolling upgrade may be in progress)')
            consecutive_ready = 0
            time.sleep(10)
    print(f'Kafka deployments are not ready and stable at least {timeout} seconds')
    exit(1)
