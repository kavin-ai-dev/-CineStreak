from unittest.mock import patch
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from . import tmdb
from .related import recommendations

class RelatedRecoveryTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @patch('library.tmdb.preview', return_value={'genres':['Drama','Mystery']})
    @patch('library.tmdb.fetch')
    def test_compound_rejected_single_genre_succeeds_for_both(self, fetch, preview):
        for target in ('movie','tv'):
            fetch.reset_mock()
            fetch.side_effect=[tmdb.TMDBError('Forbidden', status=403), {'results':[
                {'id':20,'title':'Movie','name':'Series','genre_ids':[9648]},
                {'id':21,'title':'Unrelated','name':'Unrelated','genre_ids':[35]},
                {'id':22,'title':'Adult','name':'Adult','genre_ids':[9648],'adult':True},
                {'id':20,'title':'Duplicate','name':'Duplicate','genre_ids':[9648]},
                {'id':10,'title':'Same ID','name':'Same ID','genre_ids':[9648]},
            ]}]
            rows=recommendations('tv',10,target)
            self.assertEqual([r['tmdb_id'] for r in rows],[10,20] if target=='movie' else [20])
            self.assertEqual(fetch.call_args_list[0].kwargs['with_genres'],'18|9648')
            self.assertEqual(fetch.call_args_list[1].kwargs['with_genres'],'9648')

    @patch('library.tmdb.preview', return_value={'genres':['Drama','Mystery']})
    @patch('library.tmdb.fetch')
    def test_no_fallback_on_auth_or_rate_limit(self, fetch, preview):
        for code in (401,429):
            fetch.reset_mock()
            fetch.side_effect=tmdb.TMDBError('Rejected', status=code)
            with self.assertRaises(tmdb.TMDBError): recommendations('tv',10,'movie')
            fetch.assert_called_once()

    @patch('library.tmdb.details')
    @patch('library.tmdb.preview', return_value=None)
    @patch('library.tmdb.fetch', return_value={'results':[{'id':3,'title':'Film','genre_ids':[9648]}]})
    def test_saved_genres_do_not_refetch_source(self, fetch, preview, details):
        self.assertEqual(recommendations('tv',10,'movie',saved_genres=['Mystery'])[0]['tmdb_id'],3)
        details.assert_not_called()

    @patch('library.tmdb.preview', return_value={'genres':['Mystery','Drama']})
    @patch('library.tmdb.fetch', side_effect=[{'results':[]},{'results':[{'id':8,'name':'Related','genre_ids':[9648],'popularity':'unknown'}]}])
    def test_empty_broad_query_and_invalid_popularity(self, fetch, preview):
        self.assertEqual(recommendations('tv',10,'tv')[0]['tmdb_id'],8)

    @patch('library.tmdb.preview', return_value={'genres':['Drama','Mystery']})
    @patch('library.tmdb.fetch', side_effect=tmdb.TMDBError('Interrupted',status=503))
    def test_both_failing_is_not_fake_empty_success(self, fetch, preview):
        with self.assertRaises(tmdb.TMDBError): recommendations('tv',10,'movie')
        self.assertEqual(fetch.call_count,2)

class RelatedEndpointTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='related591'))
        self.url=reverse('library:related',args=['tv',84773])

    @patch('library.discovery54.recommendations',side_effect=tmdb.TMDBError('Credential needs attention.',status=401))
    def test_error_fragment_is_explicit(self, mock):
        response=self.client.get(self.url,{'target':'movie','fragment':'1'})
        self.assertContains(response,'data-related-error',status_code=503)
        self.assertContains(response,'Service code 401',status_code=503)

    @patch('library.discovery54.recommendations',return_value=[{'kind':'movie','tmdb_id':8,'title':'A genuine match','year':'2025','poster':''}])
    def test_success_fragment(self, mock):
        response=self.client.get(self.url,{'target':'movie','fragment':'1'})
        self.assertContains(response,'data-related-response')
        self.assertContains(response,'cs54-rail')
        self.assertContains(response,'A genuine match')
