from unittest.mock import patch, MagicMock
from urllib.error import URLError
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import tmdb
from .models import Entry
from .tests import MOVIE, TV
import json

class ResilienceTests(SimpleTestCase):
    def setUp(self): cache.clear()
    def tearDown(self): cache.clear()
    @patch.dict('os.environ', {'TMDB_READ_TOKEN':'fake-test-token'})
    @patch('library.tmdb.urlopen')
    def test_retry_and_cache(self, request):
        response=MagicMock(); response.__enter__.return_value.read.return_value=b'{"results": []}'
        request.side_effect=[URLError('temporary'),response]
        self.assertEqual(tmdb.fetch('search/multi',query='test'),{'results':[]})
        self.assertEqual(tmdb.fetch('search/multi',query='test'),{'results':[]})
        self.assertEqual(request.call_count,2)
    @patch.dict('os.environ', {'TMDB_READ_TOKEN':'fake-test-token'})
    @patch('library.tmdb.urlopen')
    def test_stale_fallback(self, request):
        response=MagicMock(); response.__enter__.return_value.read.return_value=b'{"results": []}'
        request.return_value=response
        tmdb.fetch('search/multi',query='cached')
        # expire fresh cache only, retain fallback
        import hashlib
        key='cs34:'+hashlib.sha256(b'search/multi?query=cached').hexdigest()
        cache.delete(key)
        request.side_effect=URLError('offline')
        self.assertEqual(tmdb.fetch('search/multi',query='cached'),{'results':[]})
    @patch('library.tmdb.fetch',return_value={'results':[{'id':34,'name':'Sample series','backdrop_path':'/scene.jpg'}]})
    def test_shelf_genre(self, fetch):
        self.assertEqual(tmdb.shelf('crime')[0]['title'],'Sample series')
        self.assertEqual(fetch.call_args.kwargs['with_genres'],80)

class ExperienceTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='experience')
        self.client.force_login(self.user)
    @patch('library.tmdb.shelf',return_value=[TV])
    def test_genre_feed(self,shelf):
        response=self.client.get(reverse('library:shelves',args=['crime']))
        self.assertEqual(response.json()['results'][0]['title'],'Test series')
        self.assertEqual(self.client.get(reverse('library:shelves',args=['invalid'])).status_code,404)
    @patch('library.tmdb.search',return_value=[{**MOVIE,'backdrop':'https://image.tmdb.org/t/p/w1280/scene.jpg'}])
    def test_search_art(self,search):
        self.assertContains(self.client.get(reverse('library:discover'),{'q':'Test film'}),'https://image.tmdb.org/t/p/w1280/scene.jpg')
    @patch('library.tmdb.preview',return_value={'backdrop':'https://image.tmdb.org/t/p/w1280/scene.jpg'})
    def test_profile_private_art(self,preview):
        Entry.objects.create(user=self.user,kind='tv',tmdb_id=34,title='My show',status='watching')
        other=get_user_model().objects.create_user(username='another')
        Entry.objects.create(user=other,kind='tv',tmdb_id=35,title='Other private show',status='watching')
        response=self.client.get(reverse('accounts:dashboard'))
        self.assertContains(response,'My show')
        self.assertNotContains(response,'Other private show')
        self.assertEqual(self.client.get(reverse('library:profile_art')).json()['backdrop'],'https://image.tmdb.org/t/p/w1280/scene.jpg')
        self.client.logout()
        self.assertEqual(self.client.get(reverse('library:profile_art')).status_code,302)
