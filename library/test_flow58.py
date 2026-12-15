from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from . import tmdb


def rejected(code):
    return HTTPError('https://api.themoviedb.org/3/movie/1',code,'test',{},None)


def response():
    r=MagicMock(); r.__enter__.return_value.read.return_value=b'{"id": 1}'
    return r


class AuthFlowTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.primary=patch('library.local55.read_token',return_value='fake-env'); self.primary.start(); self.addCleanup(self.primary.stop)
        self.local=patch('library.local55.read_local_token',return_value='fake-local'); self.local.start(); self.addCleanup(self.local.stop)
        self.addCleanup(cache.clear)

    @patch('library.tmdb.urlopen')
    def test_retry_with_saved_token_on_401(self, request):
        request.side_effect=[rejected(401),response()]
        self.assertEqual(tmdb.fetch('movie/1'),{'id':1})
        self.assertEqual([c.args[0].get_header('Authorization') for c in request.call_args_list],['Bearer fake-env','Bearer fake-local'])

    @patch('library.tmdb.urlopen')
    def test_prefer_working_local_token_briefly(self, request):
        request.side_effect=[rejected(401),response(),response()]
        tmdb.fetch('movie/1'); tmdb.fetch('movie/2')
        self.assertEqual(request.call_count,3)
        self.assertEqual(request.call_args.args[0].get_header('Authorization'),'Bearer fake-local')

    @patch('library.tmdb.urlopen',side_effect=rejected(403))
    def test_forbidden_not_retried(self, request):
        with self.assertRaisesRegex(tmdb.TMDBError,'denied access'): tmdb.fetch('movie/1')
        self.assertEqual(request.call_count,1)

    @patch('library.local55.read',return_value=(None,{'id':1}))
    @patch('library.tmdb.urlopen',side_effect=[rejected(401),rejected(401)])
    def test_stale_catalog_on_auth_failure(self, request, read):
        self.assertEqual(tmdb.fetch('movie/1'),{'id':1})
        self.assertEqual(request.call_count,2)

    @patch('library.local55.read_local_token',return_value='fake-env')
    @patch('library.tmdb.urlopen',side_effect=rejected(401))
    def test_identical_token_not_retried(self, request, local):
        with self.assertRaisesRegex(tmdb.TMDBError,'credential needs attention'): tmdb.fetch('movie/1')
        self.assertEqual(request.call_count,1)

    @patch('library.tmdb.urlopen',side_effect=[rejected(401),rejected(401)])
    def test_two_invalid_credentials_fail_cleanly(self, request):
        with self.assertRaisesRegex(tmdb.TMDBError,'credential needs attention'): tmdb.fetch('movie/1')
        self.assertEqual(request.call_count,2)


class DiscoverFlowTests(TestCase):
    def test_no_external_news_or_rail_buttons(self):
        self.client.force_login(get_user_model().objects.create_user(username='flow58'))
        page=self.client.get(reverse('library:discover'))
        self.assertContains(page,'Trending movies today')
        self.assertContains(page,'Trending series today')
        self.assertNotContains(page,'Beyond the screen')
        self.assertNotContains(page,'news.google.com')
        self.assertNotContains(page,'data-pause')
