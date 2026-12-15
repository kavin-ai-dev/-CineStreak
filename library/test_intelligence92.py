from datetime import date
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import intelligence92 as intel, tmdb
from .tests import TV

class RatingLogic92(SimpleTestCase):
    def tearDown(self): cache.delete(intel.chart_key('tv'))
    def test_unrated_and_invalid(self):
        for score,votes in [(0,0),(None,2),(11,2),(-1,2),(float('nan'),2),('9',2),(True,2),(9,False)]:
            self.assertIsNone(intel.rating_fields({'vote_average':score,'vote_count':votes})['rating'])
        self.assertEqual(intel.rating_fields({'vote_average':0,'vote_count':1})['rating'],0)
    def test_sorted_deduplicated_spoiler_free_rows(self):
        rows=intel.episode_rows([{'episode_number':2,'vote_average':9,'vote_count':5,'name':'Spoiler'}, {'episode_number':1}, {'episode_number':2},{'episode_number':0}], {2})
        self.assertEqual([r['number'] for r in rows],[1,2])
        self.assertTrue(rows[1]['watched']); self.assertNotIn('name',rows[1]); self.assertIsNone(rows[0]['rating'])
    def test_average_ignores_unrated_and_tie_breaks(self):
        rows=intel.episode_rows([{'episode_number':1,'vote_average':8,'vote_count':2},{'episode_number':2,'vote_average':9,'vote_count':2},{'episode_number':3,'vote_average':9,'vote_count':5},{'episode_number':4}])
        result=intel.season_summary(rows)
        self.assertAlmostEqual(result['average'],26/3); self.assertEqual(result['best']['number'],3);self.assertEqual(result['rated_count'],3)
        self.assertIsNone(intel.season_summary([])['average'])
    @patch('library.intelligence92.today',return_value=date(2026,12,13))
    @patch('library.tmdb.fetch')
    def test_chart_eligibility_and_cached_positions(self,fetch,today):
        sample=lambda i,**extra: {'id':i,'name':str(i),'vote_average':9,'vote_count':1200,'first_air_date':'2020-01-01',**extra}
        fetch.return_value={'results':[sample(8),sample(8),sample(9,vote_count=999),sample(10,adult=True),sample(11,first_air_date='2030-01-01'),sample(12)]}
        rows=intel.top_chart('tv')
        self.assertEqual([(r['tmdb_id'],r['rank']) for r in rows],[(8,1),(12,2)])
        self.assertEqual(intel.cached_rank('tv',12),2);self.assertIsNone(intel.cached_rank('tv',9))
        self.assertEqual(fetch.call_args.kwargs['vote_count.gte'],1000)

class RatingPages92(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='ratings92'))
    @patch('library.tmdb.details',return_value=TV)
    @patch('library.tmdb.season_episodes',return_value=[{'episode_number':1,'name':'Secret ending','vote_average':9.2,'vote_count':42},{'episode_number':2}])
    def test_fragment_shows_ratings_without_spoilers(self,episodes,details):
        response=self.client.get(reverse('library:detail',args=['tv',34]),{'season':1,'fragment':'1'})
        self.assertContains(response,'9.2/10');self.assertContains(response,'42 votes');self.assertContains(response,'Not rated');self.assertNotContains(response,'Secret ending');episodes.assert_called_once_with(34,1)
    @patch('library.tmdb.preview',return_value={**TV,'seasons':[{'season_number':i} for i in range(1,6)]})
    @patch('library.tmdb.season_episodes',return_value=[{'episode_number':1,'vote_average':8.2,'vote_count':42}])
    def test_compare_bounds_network_calls(self,episodes,preview):
        response=self.client.get(reverse('library:compare92',args=[34]),{'page':2})
        self.assertContains(response,'Season 4');self.assertContains(response,'Season 5');self.assertEqual(episodes.call_count,2)
    @patch('library.tmdb.preview',return_value={**TV,'seasons':[{'season_number':i} for i in range(1,4)]})
    @patch('library.tmdb.season_episodes',side_effect=tmdb.TMDBError('Rate limited',status=429))
    def test_compare_stops_on_rate_limit(self,episodes,preview):
        response=self.client.get(reverse('library:compare92',args=[34]))
        self.assertContains(response,'Rate limited');self.assertContains(response,'Not loaded because');episodes.assert_called_once()
    @patch('library.intelligence92.top_chart',side_effect=tmdb.TMDBError('Service interrupted'))
    def test_chart_error_has_no_fake_ranks(self,chart):
        response=self.client.get(reverse('library:global92'))
        self.assertContains(response,'Service interrupted');self.assertContains(response,'Not the IMDb Top 250')
