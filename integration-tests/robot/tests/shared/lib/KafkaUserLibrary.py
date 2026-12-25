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

import copy

from PlatformLibrary import PlatformLibrary
from robot.api import logger

BOOTSTRAP_SERVERS_ANNOTATION = 'kafka.netcracker.com/bootstrap.servers'


class KafkaUserLibrary(object):
    """
    Robot Framework library to manage `KafkaUser` custom resources.
    """

    def __init__(self, namespace: str, bootstrap_servers: str = ''):
        self.group = 'netcracker.com'
        self.version = 'v1'
        self.plural = 'kafkausers'
        self.namespace = namespace
        self.body_billet = {
            'apiVersion': f'{self.group}/{self.version}',
            'kind': 'KafkaUser',
            'metadata': {
                'namespace': self.namespace,
                'annotations': {}
            },
        }
        self.bootstrap_servers = bootstrap_servers
        self.k8s_lib = PlatformLibrary(managed_by_operator='true')

    def __configure_resource_body(self, name: str, config: dict) -> dict:
        body = self.body_billet.copy()
        body['metadata']['name'] = name
        body['spec'] = config
        if self.bootstrap_servers:
            body['metadata']['annotations'][BOOTSTRAP_SERVERS_ANNOTATION] = self.bootstrap_servers
        return body

    def get_kafka_user(self, name: str) -> dict:
        """Receives KafkaUser custom resource with specified name.

        :param name: custom resource name to find

        Example:
        | Get Kafka User | kafka-user-abcde |
        """
        return self.k8s_lib.get_namespaced_custom_object(group=self.group, version=self.version,
                                                         namespace=self.namespace, plural=self.plural, name=name)

    def create_kafka_user(self, name: str, config: dict) -> dict:
        """Creates `KafkaUser` custom resource with specified name and `spec`.

        :param name: custom resource name to create
        :param config: `spec` of custom resource

        Example:
        | Create Kafka User | kafka-user-abcde | ${config} |
        | Create Kafka User | kafka-user-abcde | ${config} |
        """
        body = self.__configure_resource_body(name, config)
        logger.info(f'Creating KafkaUser: {body}')
        return self.k8s_lib.create_namespaced_custom_object(group=self.group, version=self.version,
                                                            namespace=self.namespace, plural=self.plural,
                                                            body=body)

    def get_kafka_user_status(self, name: str) -> dict:
        """Receives status of `KafkaUser` custom resource with specified name.

        :param name: custom resource name to find
        :return: `status` field of found custom resource

        Example:
        | Get Kafka User Status | kafka-user-abcde |
        """
        resource = self.k8s_lib.get_namespaced_custom_object_status(group=self.group, version=self.version,
                                                                    namespace=self.namespace, plural=self.plural,
                                                                    name=name)
        status = resource.get('status') or {}
        logger.info(f'KafkaUser [{name}] status: {status}')
        return status

    def delete_kafka_user(self, name: str):
        """Removes `KafkaUser` custom resource with specified name.

        :param name: custom resource name to delete

        Example:
        | Delete Kafka User | kafka-user-abcde |
        """
        return self.k8s_lib.delete_namespaced_custom_object(group=self.group, version=self.version,
                                                            namespace=self.namespace, plural=self.plural, name=name)
