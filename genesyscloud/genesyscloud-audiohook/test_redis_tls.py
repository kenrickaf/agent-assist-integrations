# Copyright 2026 Google LLC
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
"""Unit tests for Redis TLS progressive enhancement in audiohook."""

import os
import secrets
import ssl
import sys
import tempfile
import unittest
from unittest.mock import MagicMock

os.environ.setdefault('API_KEY', secrets.token_urlsafe(8))
os.environ.setdefault(
    'CONVERSATION_PROFILE_NAME',
    'projects/fake-project/locations/global/conversationProfiles/fake-profile',
)
os.environ.setdefault('GCP_PROJECT_ID', 'fake-project')
os.environ.setdefault('UI_CONNECTOR', 'https://fake-ui-connector')
os.environ.setdefault('REDISHOST', 'localhost')
os.environ.setdefault('REDISPORT', '6379')

sys.path.append(os.path.dirname(os.path.realpath(__file__)))

mock_google = MagicMock()
mock_google_auth = MagicMock()
mock_google_auth.default.return_value = (MagicMock(), 'fake-project')
mock_google.auth = mock_google_auth
sys.modules.setdefault('google', mock_google)
sys.modules.setdefault('google.auth', mock_google_auth)
sys.modules.setdefault('google.api_core', MagicMock())
sys.modules.setdefault('google.api_core.client_options', MagicMock())
sys.modules.setdefault('google.api_core.exceptions', MagicMock())
sys.modules.setdefault('google.cloud', MagicMock())
sys.modules.setdefault('google.cloud.dialogflow_v2beta1', MagicMock())
sys.modules.setdefault('redis', MagicMock())
sys.modules.setdefault('audio_stream', MagicMock())

import audiohook_config  # pylint: disable=wrong-import-position
import dialogflow_api  # pylint: disable=wrong-import-position


class TestRedisTls(unittest.TestCase):
    """Tests for opt-in Memorystore Redis TLS 1.2+ configuration."""

    def test_config_defaults_no_tls(self):
        """Verifies Redis TLS is disabled by default in AudiohookConfig."""
        self.assertFalse(audiohook_config.config.redis_tls_enabled)
        self.assertEqual(
            audiohook_config.config.redis_ca_cert_path,
            '/secret/redis/redis_ca_cert.pem',
        )
        self.assertEqual(audiohook_config.config.redis_ca_cert_pem, '')

    def test_get_redis_tls_kwargs_progressive_upgrade(self):
        """Verifies Redis TLS is opt-in and enforces TLS 1.2+ with CA."""
        self.assertEqual(
            dialogflow_api.get_redis_tls_kwargs(
                False, '/secret/redis/redis_ca_cert.pem', ''),
            {},
        )

        with tempfile.NamedTemporaryFile(mode='w', suffix='.pem') as ca_file:
            ca_file.write(
                '-----BEGIN CERTIFICATE-----\nFAKE\n-----END CERTIFICATE-----\n'
            )
            ca_file.flush()
            self.assertEqual(
                dialogflow_api.get_redis_tls_kwargs(True, ca_file.name, ''),
                {
                    'ssl': True,
                    'ssl_cert_reqs': 'required',
                    'ssl_min_version': ssl.TLSVersion.TLSv1_2,
                    'ssl_ca_certs': ca_file.name,
                },
            )

        self.assertEqual(
            dialogflow_api.get_redis_tls_kwargs(
                True,
                '/nonexistent/redis_ca_cert.pem',
                ('-----BEGIN CERTIFICATE-----\\nFAKE\\n'
                 '-----END CERTIFICATE-----'),
            ),
            {
                'ssl': True,
                'ssl_cert_reqs': 'required',
                'ssl_min_version': ssl.TLSVersion.TLSv1_2,
                'ssl_ca_data': ('-----BEGIN CERTIFICATE-----\nFAKE\n'
                                '-----END CERTIFICATE-----'),
            },
        )

        with self.assertRaises(ValueError):
            dialogflow_api.get_redis_tls_kwargs(
                True, '/nonexistent/redis_ca_cert.pem', '')


if __name__ == '__main__':
    unittest.main()
