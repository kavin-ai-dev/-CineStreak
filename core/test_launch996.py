"""Regression coverage for single-instance private-beta chat throttling."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.http import HttpResponse
from django.test import SimpleTestCase, RequestFactory, override_settings
from django.contrib.auth.models import AnonymousUser
from django.urls import resolve, reverse

from config.cloud_limits97 import CloudLimits
from config.limits94 import consume


class ChatLimits996Tests(SimpleTestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        settings = override_settings(CINESTREAK_LIMIT_DB=Path(folder.name)/'limits.sqlite3')
        settings.enable()
        self.addCleanup(settings.disable)
        self.factory = RequestFactory()
        self.middleware = CloudLimits(lambda request: HttpResponse('ok'))

    def request(self, name, method='GET', uid=7, args=()):
        url = reverse(name, args=args)
        req = getattr(self.factory, method.lower())(url, REMOTE_ADDR='127.0.0.1')
        req.resolver_match = resolve(url)
        req.user = AnonymousUser() if uid is None else SimpleNamespace(pk=uid, is_authenticated=True)
        return self.middleware.process_view(req, req.resolver_match.func, (), {})

    @patch('config.cloud_limits97.consume', return_value=(True, 10))
    def test_send_bucket(self, mock):
        self.assertIsNone(self.request('accounts:chat_thread', 'POST', args=(1,)))
        self.assertEqual(mock.call_args.args[2:], ('chat-send', 'user:7', 30, 60))

    @patch('config.cloud_limits97.consume', return_value=(True, 10))
    def test_poll_and_unread_share_read_bucket(self, mock):
        self.request('accounts:chat_thread', args=(1,))
        self.request('accounts:unread993')
        self.assertEqual([call.args[2:] for call in mock.call_args_list], [('chat-read', 'user:7', 90, 60)] * 2)

    @patch('config.cloud_limits97.consume', return_value=(True, 10))
    def test_mark_bucket(self, mock):
        self.request('accounts:read993', 'POST', args=(1,))
        self.assertEqual(mock.call_args.args[2:], ('chat-mark', 'user:7', 60, 60))

    @patch('config.cloud_limits97.consume', return_value=(False, 23))
    def test_throttled_response_is_private(self, mock):
        response = self.request('accounts:chat_thread', 'POST', args=(1,))
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response['Retry-After'], '23')
        self.assertIn('no-store', response['Cache-Control'])

    @patch('config.cloud_limits97.consume', side_effect=OSError('private path'))
    def test_storage_failure_closed(self, mock):
        response = self.request('accounts:unread993')
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b'private path', response.content)

    @patch('config.cloud_limits97.consume')
    def test_anonymous_and_unrelated_routes_unchanged(self, mock):
        self.assertIsNone(self.request('accounts:chat_thread', uid=None, args=(1,)))
        self.assertIsNone(self.request('core:home'))
        mock.assert_not_called()

    def test_real_counter_is_shared_across_conversations_not_users(self):
        with TemporaryDirectory() as folder, override_settings(CINESTREAK_LIMIT_DB=Path(folder)/'limits.sqlite3'), patch('config.cloud_limits97.consume', side_effect=lambda *args: consume(*args, now=120)):
            for i in range(30):
                self.assertIsNone(self.request('accounts:chat_thread', 'POST', args=(i+1,)))
            self.assertEqual(self.request('accounts:chat_thread', 'POST', args=(99,)).status_code, 429)
            self.assertIsNone(self.request('accounts:chat_thread', 'POST', uid=8, args=(99,)))
            self.assertIsNone(self.request('accounts:chat_thread', args=(99,)))
