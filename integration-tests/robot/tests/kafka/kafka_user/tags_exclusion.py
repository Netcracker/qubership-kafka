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

def _is_true(value) -> bool:
    return str(value).strip().lower() in ('yes', 'true', 't', '1')


def get_excluded_tags(environ) -> list:
    # KafkaUser CRs are processed only by the operator with enabled KafkaUser configurator that watches
    # the namespace of integration tests. SCRAM users and ACLs require Kafka security to be enabled.
    if not _is_true(environ.get('KAFKA_USER_CONFIGURATOR_ENABLED', 'false')) \
            or _is_true(environ.get('KAFKA_DISABLE_SECURITY', 'false')):
        return ['kafka_user']
    return []
