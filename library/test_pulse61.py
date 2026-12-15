from datetime import date, timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from django.utils import timezone
from . import daily55, explore60, pulse61
from .models import Review, TitleMetadata

class PulseLogic(SimpleTestCase):
    def setUp(self): cache.clear()
    def tearDown(self): cache.clear()
    def test_daily_stable_when_trends_change(self):
        day=date(2026,12,8)
        a=pulse61.featured_pick([{'tmdb_id':1}],day,'movie',daily55.daily_pick)
        b=pulse61.featured_pick([{'tmdb_id':2}],day,'movie',daily55.daily_pick)
        c=pulse61.featured_pick([{'tmdb_id':2}],day+timedelta(days=1),'movie',daily55.daily_pick)
        self.assertEqual((a['tmdb_id'],b['tmdb_id'],c['tmdb_id']),(1,1,2))
    def test_empty_daily_can_recover(self):
        day=date(2026,12,8)
        self.assertIsNone(pulse61.featured_pick([],day,'movie',daily55.daily_pick))
        self.assertEqual(pulse61.featured_pick([{'tmdb_id':3}],day,'movie',daily55.daily_pick)['tmdb_id'],3)
    def test_spotlight_uses_top_rank(self):
        self.assertEqual([r['tmdb_id'] for r in pulse61.trend_spotlights({'trending-movies':[{'tmdb_id':2},{'tmdb_id':1}],'trending-series':[{'tmdb_id':4}]})],[2,4])
    @patch('library.explore60.tmdb.fetch')
    def test_trending_filters(self,fetch):
        fetch.return_value={'results':[{'id':1,'title':'Match','genre_ids':[80,53],'original_language':'ta'},{'id':2,'title':'Not match','genre_ids':[80],'original_language':'ta'},{'id':3,'title':'Other language','genre_ids':[80,53],'original_language':'en'}],'total_pages':3}
        rows,pages,note=explore60.browse('movie','ta','','crime thriller','trending',1)
        self.assertEqual([r['tmdb_id'] for r in rows],[1]);self.assertEqual(pages,3);self.assertIn('this page',note)
        self.assertEqual(fetch.call_args.args[0],'trending/movie/day')
    @patch('library.explore60.tmdb.fetch')
    def test_unknown_country_not_guessed(self,fetch):
        fetch.return_value={'results':[{'id':1,'title':'Unknown'},{'id':2,'title':'Known','origin_country':['IN']}]}
        rows,_,_=explore60.browse('movie','','IN','','trending',1)
        self.assertEqual([r['tmdb_id'] for r in rows],[2])

class CommunityPulse(TestCase):
    def test_threshold_and_recent_reviews(self):
        TitleMetadata.objects.create(kind='movie',tmdb_id=99,title='Example')
        users=[get_user_model().objects.create_user(username=f'pulse{i}') for i in range(4)]
        for user in users[:2]: Review.objects.create(user=user,kind='movie',tmdb_id=99,rating=4)
        old=Review.objects.create(user=users[2],kind='movie',tmdb_id=99,rating=3)
        Review.objects.filter(pk=old.pk).update(created_at=timezone.now()-timedelta(days=8))
        self.assertEqual(pulse61.community_trends(),[])
        Review.objects.create(user=users[3],kind='movie',tmdb_id=99,rating=5)
        rows=pulse61.community_trends();self.assertEqual(rows[0]['members'],3);self.assertNotIn('user_id',rows[0])
