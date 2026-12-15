import ssl
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from . import tmdb
from .tests import MOVIE

class NetworkTests(SimpleTestCase):
    def setUp(self): cache.clear()
    def tearDown(self): cache.clear()
    @patch.dict('os.environ', {'TMDB_READ_TOKEN':'test-token'})
    @patch('library.tmdb.time.sleep')
    @patch('library.tmdb.urlopen')
    def test_recovers_ssl_eof(self, request, sleep):
        response=MagicMock(); response.__enter__.return_value.read.return_value=b'{"results": []}'
        request.side_effect=[ssl.SSLEOFError(8,'EOF'),ssl.SSLEOFError(8,'EOF'),response]
        self.assertEqual(tmdb.fetch('search/multi',query='leo'),{'results':[]})
        self.assertEqual(request.call_count,3)
        self.assertEqual(tmdb.fetch('search/multi',query='leo'),{'results':[]})
        self.assertEqual(request.call_count,3)
    @patch.dict('os.environ', {'TMDB_READ_TOKEN':'test-token'})
    @patch('library.tmdb.urlopen')
    def test_rate_limit_shared(self, request):
        request.side_effect=HTTPError('https://api.themoviedb.org',429,'limit',{'Retry-After':'10'},None)
        with self.assertRaises(tmdb.TMDBError): tmdb.fetch('search/multi',query='one')
        with self.assertRaises(tmdb.TMDBError): tmdb.fetch('search/multi',query='two')
        self.assertEqual(request.call_count,1)
    @patch('library.tmdb.fetch',return_value={'results':[]})
    def test_anime_filters(self, fetch):
        tmdb.shelf('anime')
        self.assertEqual(fetch.call_args.args[0],'discover/tv')
        self.assertEqual(fetch.call_args.kwargs['with_genres'],16)
        self.assertEqual(fetch.call_args.kwargs['with_original_language'],'ja')
        tmdb.shelf('animefilms')
        self.assertEqual(fetch.call_args.args[0],'discover/movie')

class ImmersiveViews(TestCase):
    def setUp(self): self.client.force_login(get_user_model().objects.create_user(username='immersive'))
    @patch('library.tmdb.details',side_effect=tmdb.TMDBError('Interrupted'))
    def test_failed_details_return_503(self, details):
        r=self.client.get(reverse('library:detail',args=['movie',12]),{'quick':'1','full':'1'})
        self.assertEqual(r.status_code,503)
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_immersive_assets(self, details):
        r=self.client.get(reverse('library:detail',args=['movie',12]))
        self.assertContains(r,'library/immersive.css')
        self.assertContains(r,'library/immersive.js')
