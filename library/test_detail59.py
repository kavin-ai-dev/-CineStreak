from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.core.cache import cache
from . import tmdb
from .related import recommendations
from .tests import MOVIE

class DetailFallbackTests(SimpleTestCase):
    def tearDown(self): cache.clear()
    @patch('library.tmdb.fetch',side_effect=[tmdb.TMDBError('Rejected',status=403),{'id':12,'title':'Basic','genres':[{'name':'Drama'}]}])
    def test_basic_fallback(self,fetch):
        result=tmdb.details('movie',12)
        self.assertTrue(result['partial_details']);self.assertEqual(result['title'],'Basic')
        self.assertEqual(fetch.call_count,2)
    @patch('library.tmdb.fetch',side_effect=tmdb.TMDBError('Invalid token',status=401))
    def test_no_retry_bad_token(self,fetch):
        with self.assertRaises(tmdb.TMDBError): tmdb.details('movie',12)
        fetch.assert_called_once()
    @patch('library.tmdb.details')
    @patch('library.tmdb.preview',return_value={'genre_ids':[18]})
    @patch('library.tmdb.fetch',return_value={'results':[{'id':30,'name':'Drama series','genre_ids':[18]}]})
    def test_related_uses_preview_genres(self,fetch,preview,details):
        self.assertEqual(recommendations('movie',12,'tv')[0]['title'],'Drama series')
        details.assert_not_called()

class DetailPageTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='detail59'))
        self.url=reverse('library:detail',args=['movie',12])
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_both_related_sections(self,details):
        r=self.client.get(self.url,{'quick':'1','full':'1'})
        self.assertContains(r,'data-full-detail="1"')
        self.assertContains(r,'Similar movies');self.assertContains(r,'Similar series')
    @patch('library.tmdb.preview',return_value=MOVIE)
    @patch('library.tmdb.details',side_effect=tmdb.TMDBError('Interrupted'))
    def test_saved_preview_on_failure(self,details,preview):
        r=self.client.get(self.url,{'quick':'1','full':'1'})
        self.assertContains(r,'Showing saved title information',status_code=503)
        self.assertContains(r,'Similar movies',status_code=503)
    @patch('library.tmdb.details')
    @patch('library.tmdb.preview',return_value={**MOVIE,'partial_details':False})
    def test_complete_cached_title_skips_preview(self,preview,details):
        r=self.client.get(self.url,{'quick':'1'})
        self.assertContains(r,'data-full-detail="1"')
        details.assert_not_called()
