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
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'robot', 'tests', 'shared', 'lib'))

import KafkaLibrary  # noqa: E402


def resource_config(name, value, read_only=False, is_default=True, config_source=None):
    if config_source is None:
        config_source = 'DEFAULT_CONFIG' if is_default else 'DYNAMIC_TOPIC_CONFIG'
    return {'name': name, 'value': value, 'read_only': read_only, 'is_default': is_default,
            'config_source': config_source}


def describe_configs_response(resources_by_type):
    """``KafkaAdminClient.describe_configs`` of kafka-python 3.x returns a nested dict."""
    return resources_by_type


class KafkaLibraryTest(unittest.TestCase):

    def setUp(self):
        self.library = KafkaLibrary.KafkaLibrary('kafka:9092', 'ns', 'kafka', '9092', '', '', 'false')
        self.library.builtin = mock.Mock()
        self.library.builtin.fail.side_effect = AssertionError

    def mock_admin(self, responses_by_broker):
        admin = mock.Mock()
        # kafka-python 3.0 describe_cluster reports each broker under broker_id
        admin.describe_cluster.return_value = {
            'brokers': [{'broker_id': broker_id} for broker_id in responses_by_broker]}

        # kafka-python 3.0 describe_configs drops every property whose config source is
        # the default or the static broker config unless config_filter='all' is given
        def describe_configs(config_resources, config_filter='modified'):
            if config_filter != 'all':
                return describe_configs_response({})
            return describe_configs_response({
                'broker': {resource.name: responses_by_broker[int(resource.name)]
                           for resource in config_resources}})

        admin.describe_configs.side_effect = describe_configs
        patcher = mock.patch.object(self.library, '_KafkaLibrary__build_admin_client', return_value=admin)
        patcher.start()
        self.addCleanup(patcher.stop)
        return admin


class NormalizeEnvironmentVariablesTest(KafkaLibraryTest):

    def test_empty_variables(self):
        self.assertEqual({}, self.library.normalize_environment_variables(None))
        self.assertEqual({}, self.library.normalize_environment_variables([]))

    def test_only_conf_kafka_variables_are_converted(self):
        variables = [
            'CONF_KAFKA_AUTO_CREATE_TOPICS_ENABLE=false',
            ' CONF_KAFKA_SASL_JAAS_CONFIG = a=b ',
            'HEAP_OPTS=-Xmx1g',
            'CONF_KAFKA_INVALID',
        ]
        self.assertEqual({'auto.create.topics.enable': 'false', 'sasl.jaas.config': 'a=b'},
                         self.library.normalize_environment_variables(variables))

    def test_last_variable_wins(self):
        variables = ['CONF_KAFKA_NUM_IO_THREADS=8', 'CONF_KAFKA_NUM_IO_THREADS=9']
        self.assertEqual({'num.io.threads': '9'}, self.library.normalize_environment_variables(variables))


class GetBrokerPropertiesTest(KafkaLibraryTest):

    def test_properties_of_every_broker_are_returned(self):
        self.mock_admin({
            1: {'num.io.threads': resource_config('num.io.threads', '8'),
                'custom.secret': resource_config('custom.secret', None)},
            2: {'num.io.threads': resource_config('num.io.threads', '16')},
        })
        self.assertEqual({
            '1': {'num.io.threads': '8', 'custom.secret': None},
            '2': {'num.io.threads': '16'},
        }, self.library.get_broker_properties())

    def test_properties_taken_from_the_static_broker_config_are_returned(self):
        self.mock_admin({
            1: {'auto.create.topics.enable': resource_config(
                'auto.create.topics.enable', 'false', read_only=True,
                is_default=False, config_source='STATIC_BROKER_CONFIG')},
        })
        self.assertEqual({'1': {'auto.create.topics.enable': 'false'}},
                         self.library.get_broker_properties())

    def test_broker_without_dynamic_configs_returns_empty_dict(self):
        self.mock_admin({1: {}})
        self.assertEqual({'1': {}}, self.library.get_broker_properties())


class GetTopicConfigsTest(KafkaLibraryTest):

    def mock_topic_configs(self, topic, configs):
        admin = mock.Mock()
        admin.describe_configs.return_value = {'topic': {topic: configs}}
        return admin

    def test_value_of_topic_config_is_returned(self):
        admin = self.mock_topic_configs('kafka-topic-tests', {
            'cleanup.policy': resource_config('cleanup.policy', 'delete'),
            'delete.retention.ms': resource_config('delete.retention.ms', '43200000'),
        })
        self.assertEqual('delete', self.library.get_value_of_topic_config(admin, 'kafka-topic-tests',
                                                                         'cleanup.policy'))
        self.assertEqual('43200000', self.library.get_value_of_topic_config(
            admin, 'kafka-topic-tests', 'delete.retention.ms'))

    def test_unknown_topic_config_returns_none(self):
        admin = self.mock_topic_configs('kafka-topic-tests', {})
        self.assertIsNone(self.library.get_value_of_topic_config(admin, 'kafka-topic-tests', 'cleanup.policy'))


class TopicMetadataTest(KafkaLibraryTest):

    def mock_topic_metadata(self, partitions):
        admin = mock.Mock()
        admin.describe_topics.return_value = [{'name': 'kafka-topic-tests', 'partitions': partitions}]
        return admin

    def test_replication_factor_is_the_replica_nodes_count(self):
        admin = self.mock_topic_metadata([
            {'partition_index': 0, 'leader_id': 1, 'replica_nodes': [1, 2, 3], 'isr_nodes': [1, 2, 3]}])
        self.assertEqual(3, self.library.get_replication_factor(admin, 'kafka-topic-tests'))

    def test_leader_broker_is_resolved_by_leader_id(self):
        admin = self.mock_topic_metadata([
            {'partition_index': 0, 'leader_id': 2, 'replica_nodes': [1, 2, 3], 'isr_nodes': [1, 2, 3]}])
        brokers = {'kafka-1': {'BROKER_ID': '1'}, 'kafka-2': {'BROKER_ID': '2'},
                   'kafka-3': {'BROKER_ID': '3'}}
        self.assertEqual('kafka-2', self.library.find_out_leader_broker(admin, brokers, 'kafka-topic-tests'))


class SaslConfigsTest(KafkaLibraryTest):

    def test_default_credentials_are_used(self):
        library = KafkaLibrary.KafkaLibrary('kafka:9092', 'ns', 'kafka', '9092', 'admin', 'admin-pass', 'false')
        with mock.patch.object(KafkaLibrary, 'KafkaProducer') as producer:
            library.create_kafka_producer()
        kwargs = producer.call_args.kwargs
        self.assertEqual(('SASL_PLAINTEXT', 'admin', 'admin-pass'),
                         (kwargs['security_protocol'], kwargs['sasl_plain_username'], kwargs['sasl_plain_password']))

    def test_explicit_credentials_take_precedence(self):
        library = KafkaLibrary.KafkaLibrary('kafka:9092', 'ns', 'kafka', '9092', 'admin', 'admin-pass', 'false')
        with mock.patch.object(KafkaLibrary, 'KafkaConsumer') as consumer:
            library.create_kafka_consumer('ns-topic', username='ns_user', password='user-pass')
        kwargs = consumer.call_args.kwargs
        self.assertEqual(('ns_user', 'user-pass'), (kwargs['sasl_plain_username'], kwargs['sasl_plain_password']))
        self.assertEqual('admin', library._kafka_username)

    def test_partial_explicit_credentials_fall_back_to_library_credentials(self):
        library = KafkaLibrary.KafkaLibrary('kafka:9092', 'ns', 'kafka', '9092', 'admin', 'admin-pass', 'false')
        for credentials in ({'username': 'ns_user'}, {'password': 'user-pass'},
                            {'username': 'ns_user', 'password': ''}, {'username': '', 'password': 'user-pass'}):
            with self.subTest(credentials=credentials), \
                    mock.patch.object(KafkaLibrary, 'KafkaProducer') as producer, \
                    mock.patch.object(KafkaLibrary, 'KafkaConsumer') as consumer:
                library.create_kafka_producer(**credentials)
                library.create_kafka_consumer('ns-topic', **credentials)
                for client in (producer, consumer):
                    kwargs = client.call_args.kwargs
                    self.assertEqual(('admin', 'admin-pass'),
                                     (kwargs['sasl_plain_username'], kwargs['sasl_plain_password']))

    def test_no_credentials_means_no_sasl(self):
        with mock.patch.object(KafkaLibrary, 'KafkaConsumer') as consumer:
            self.library.create_kafka_consumer('topic')
        kwargs = consumer.call_args.kwargs
        self.assertEqual('PLAINTEXT', kwargs['security_protocol'])
        self.assertNotIn('sasl_mechanism', kwargs)
        self.assertTrue(kwargs['group_id'].startswith('topic-group-'))


class ConsumeMessageTest(KafkaLibraryTest):

    def test_subscribes_when_not_subscribed(self):
        consumer = mock.Mock()
        consumer.subscription.return_value = None
        consumer.poll.return_value = {'tp': ['record']}
        self.assertEqual("{'tp': ['record']}", self.library.consume_message(consumer, 'topic-1'))
        consumer.subscribe.assert_called_once_with(['topic-1'])

    def test_does_not_resubscribe_to_same_topic(self):
        consumer = mock.Mock()
        consumer.subscription.return_value = {'topic-1'}
        consumer.poll.return_value = {}
        self.assertEqual('', self.library.consume_message(consumer, 'topic-1'))
        consumer.subscribe.assert_not_called()

    def test_resubscribes_when_topic_changes(self):
        consumer = mock.Mock()
        consumer.subscription.return_value = {'topic-1'}
        consumer.poll.return_value = {}
        self.library.consume_message(consumer, 'topic-2')
        consumer.subscribe.assert_called_once_with(['topic-2'])


if __name__ == '__main__':
    unittest.main()
