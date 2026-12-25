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

import importlib.util
import os
import sys
import unittest
from types import ModuleType
from unittest import mock

TESTS_DIR = os.path.join(os.path.dirname(__file__), '..', 'robot', 'tests')
sys.path.insert(0, os.path.join(TESTS_DIR, 'shared', 'lib'))

# PlatformLibrary needs Kubernetes cluster access, so it is replaced with a mock.
platform_library_module = ModuleType('PlatformLibrary')
platform_library_module.PlatformLibrary = mock.Mock()
sys.modules['PlatformLibrary'] = platform_library_module

import KafkaUserLibrary  # noqa: E402

CONFIG = {
    'authentication': {
        'type': 'scram-sha-512',
        'secret': {'format': 'connection-properties', 'generate': True},
    },
    'authorization': {'role': 'namespace-admin'},
}


def load_tags_exclusion():
    path = os.path.join(TESTS_DIR, 'kafka', 'kafka_user', 'tags_exclusion.py')
    spec = importlib.util.spec_from_file_location('kafka_user_tags_exclusion', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class KafkaUserLibraryTest(unittest.TestCase):

    def setUp(self):
        platform_library_module.PlatformLibrary.reset_mock()
        self.library = KafkaUserLibrary.KafkaUserLibrary('ns', 'kafka.ns:9092')
        self.k8s = self.library.k8s_lib

    def created_body(self):
        kwargs = self.k8s.create_namespaced_custom_object.call_args.kwargs
        self.assertEqual(('netcracker.com', 'v1', 'ns', 'kafkausers'),
                         (kwargs['group'], kwargs['version'], kwargs['namespace'], kwargs['plural']))
        return kwargs['body']

    def test_platform_library_is_managed_by_operator(self):
        platform_library_module.PlatformLibrary.assert_called_once_with(managed_by_operator='true')

    def test_create_uses_config_as_spec(self):
        self.library.create_kafka_user('user-1', 'user-1-secret', CONFIG)
        body = self.created_body()
        self.assertEqual('netcracker.com/v1', body['apiVersion'])
        self.assertEqual('KafkaUser', body['kind'])
        self.assertEqual({'name': 'user-1', 'namespace': 'ns',
                          'annotations': {'kafka.netcracker.com/bootstrap.servers': 'kafka.ns:9092'}},
                         body['metadata'])
        self.assertEqual({
            'authentication': {
                'type': 'scram-sha-512',
                'secret': {'name': 'user-1-secret', 'format': 'connection-properties', 'generate': True},
            },
            'authorization': {'role': 'namespace-admin'},
        }, body['spec'])

    def test_secret_configs_override_config_without_changing_it(self):
        self.library.create_kafka_user('user-1', 'secret', CONFIG, format='connection-uri', generate=False)
        secret = self.created_body()['spec']['authentication']['secret']
        self.assertEqual({'name': 'secret', 'format': 'connection-uri', 'generate': False}, secret)
        self.assertEqual({'format': 'connection-properties', 'generate': True}, CONFIG['authentication']['secret'])

    def test_no_annotations_without_bootstrap_servers(self):
        library = KafkaUserLibrary.KafkaUserLibrary('ns')
        library.create_kafka_user('user-1', 'secret', CONFIG)
        body = library.k8s_lib.create_namespaced_custom_object.call_args.kwargs['body']
        self.assertNotIn('annotations', body['metadata'])

    def test_status_is_extracted(self):
        self.k8s.get_namespaced_custom_object_status.return_value = {'status': {'state': 'success'}}
        self.assertEqual({'state': 'success'}, self.library.get_kafka_user_status('user-1'))
        self.k8s.get_namespaced_custom_object_status.return_value = {}
        self.assertEqual({}, self.library.get_kafka_user_status('user-1'))

    def test_delete(self):
        self.library.delete_kafka_user('user-1')
        self.k8s.delete_namespaced_custom_object.assert_called_once_with(
            group='netcracker.com', version='v1', namespace='ns', plural='kafkausers', name='user-1')


class KafkaUserTagsExclusionTest(unittest.TestCase):

    def setUp(self):
        self.module = load_tags_exclusion()

    def test_excluded_when_configurator_disabled(self):
        self.assertEqual(['kafka_user'], self.module.get_excluded_tags({}))
        self.assertEqual(['kafka_user'], self.module.get_excluded_tags({'KAFKA_USER_CONFIGURATOR_ENABLED': 'false'}))

    def test_excluded_when_security_disabled(self):
        self.assertEqual(['kafka_user'], self.module.get_excluded_tags(
            {'KAFKA_USER_CONFIGURATOR_ENABLED': 'true', 'KAFKA_DISABLE_SECURITY': 'true'}))

    def test_not_excluded_when_configurator_enabled(self):
        self.assertEqual([], self.module.get_excluded_tags(
            {'KAFKA_USER_CONFIGURATOR_ENABLED': 'true', 'KAFKA_DISABLE_SECURITY': 'false'}))


if __name__ == '__main__':
    unittest.main()
