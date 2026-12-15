from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase,TestCase
from django.urls import reverse
from .watchorder81_data import BY_SLUG, curated_order, curated_for, collection_rows, season_rows
from .models import Entry
from . import tmdb

class WatchOrderLogicTests(SimpleTestCase):
    def test_breaking_bad_recommended_and_release(self):
        g=curated_for('tv',60059)
        self.assertEqual([r['tmdb_id'] for r in curated_order(g,'recommended')[1]],[1396,559969,60059])
        self.assertEqual([r['tmdb_id'] for r in curated_order(g,'release')[1]],[1396,60059,559969])
        self.assertEqual(curated_order(g,'story')[0],'recommended')
        self.assertIsNone(curated_for('movie',60059))
    def test_prison_order(self):
        rows=BY_SLUG['prison-break-order']['recommended']
        self.assertEqual([r['season'] for r in rows],[1,2,3,4,4,5])
        self.assertIn('not already included',rows[-2]['note'])
    def test_fast_order(self):
        g=BY_SLUG['fast-saga']; rows=curated_order(g,'story')[1]
        self.assertEqual(rows[5]['tmdb_id'],9615)
        self.assertCountEqual([r['tmdb_id'] for r in rows],[r['tmdb_id'] for r in g['release']])
    def test_collection_sort(self):
        parts=[{'id':3,'title':'TBA'},{'id':2,'title':'Next','release_date':'2030-01-01'},{'id':1,'title':'First','release_date':'2000-01-01'},{'id':1,'title':'Duplicate'},{'id':4,'title':'Adult','adult':True}]
        rows=collection_rows(parts,'2026-12-09')
        self.assertEqual([r['tmdb_id'] for r in rows],[1,2,3]); self.assertEqual(rows[1]['note'],'Upcoming')
    def test_season_order(self):
        self.assertEqual([r['season'] for r in season_rows(9,[{'season_number':2},{'season_number':0},{'season_number':1},{'season_number':1}],'2026-12-09')],[1,2])

class WatchOrderPageTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='watch81'); self.client.force_login(self.user)
    @patch('library.tmdb.fetch')
    def test_curated_route_no_api(self,fetch):
        r=self.client.get(reverse('library:watch_order',args=['tv',60059]),follow=True)
        self.assertContains(r,'Breaking Bad Universe'); fetch.assert_not_called()
        self.assertFalse(Entry.objects.exists()); self.assertIn('no-store',r['Cache-Control'])
    @patch('library.tmdb.fetch')
    def test_existing_curated_film(self,fetch):
        self.assertRedirects(self.client.get(reverse('library:watch_order',args=['movie',1726])),reverse('library:guide_detail',args=['infinity-saga']),fetch_redirect_response=False); fetch.assert_not_called()
    @patch('library.tmdb.search')
    def test_search_catalog(self,search):
        search.return_value=[dict(kind='movie',tmdb_id=999,title='Sample title',year='2020',poster='')]
        r=self.client.get(reverse('library:guides'),{'q':'Sample title'})
        self.assertContains(r,'Sample title');search.assert_called_once_with('Sample title')
    @patch('library.tmdb.fetch')
    def test_collection(self,fetch):
        fetch.side_effect=[{'id':999,'title':'Example','belongs_to_collection':{'id':77}},{'id':77,'name':'Example collection','parts':[{'id':999,'title':'Example','release_date':'2020-01-01'},{'id':1000,'title':'Sequel','release_date':'2024-01-01'}]}]
        r=self.client.get(reverse('library:watch_order',args=['movie',999]));self.assertContains(r,'Example collection');self.assertEqual(len(r.context['rows']),2)
    @patch('library.tmdb.fetch',side_effect=tmdb.TMDBError('Secret-like diagnostic',503))
    def test_failure(self,fetch):
        r=self.client.get(reverse('library:watch_order',args=['tv',999]));self.assertContains(r,'temporarily unavailable');self.assertNotContains(r,'Secret-like diagnostic')
