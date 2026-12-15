from datetime import date
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from . import daily55, local55

class DailyLogic(SimpleTestCase):
    def test_regional_release_window(self):
        kind,path,p=daily55.feed_spec('upcoming-india',date(2026,12,8))
        self.assertEqual((kind,path,p['region'],p['release_date.gte']),('movie','discover/movie','IN','2026-12-09'))
    def test_trending(self):
        self.assertEqual(daily55.feed_spec('trending-series',date(2026,12,8))[1],'trending/tv/day')
    def test_stable_daily_pick(self):
        rows=[{'tmdb_id':x} for x in range(1,9)]
        self.assertEqual(daily55.daily_pick(rows,date(2026,12,8),'movie'),daily55.daily_pick(rows,date(2026,12,8),'movie'))
        self.assertIsNone(daily55.daily_pick([],date(2026,12,8),'movie'))
    def test_personal_excludes_completed(self):
        rows=[{'kind':'movie','tmdb_id':1,'genre_ids':[878]},{'kind':'movie','tmdb_id':2,'genre_ids':[878]}]
        self.assertEqual(daily55.personal_pick(rows,{('movie',1)},['Science Fiction'])['tmdb_id'],2)
        self.assertIsNone(daily55.personal_pick(rows,set(),[]))
    @patch('library.tmdb.fetch',return_value={'results':[{'id':1,'title':'Future film','release_date':'2026-12-10'},{'id':2,'title':'Old film','release_date':'2020-01-01'}]})
    def test_window_filters_dates(self,fetch):
        self.assertEqual([r['tmdb_id'] for r in daily55.rows_for('upcoming-india',date(2026,12,8))],[1])
    def test_disk_roundtrip(self):
        with TemporaryDirectory() as root, patch.dict('os.environ',{'CINESTREAK_LOCAL_DIR':root}), patch('library.local55.enabled',return_value=True):
            local55.save('key','movie/1',{'id':1})
            self.assertEqual(local55.read('key','movie/1'),({'id':1},{'id':1}))
    def test_search_not_persisted(self):
        with patch('library.local55.sys.argv',['manage.py','runserver']):
            self.assertFalse(local55.enabled('search/multi'))
            self.assertFalse(local55.enabled('account/123'))
            self.assertTrue(local55.enabled('discover/movie'))

class DailyViews(TestCase):
    def test_auth_required(self):
        self.assertEqual(self.client.get(reverse('library:daily_edition')).status_code,302)
    @patch('library.daily55.rows_for',return_value=[])
    def test_empty_edition(self,rows):
        self.client.force_login(get_user_model().objects.create_user(username='daily55'))
        response=self.client.get(reverse('library:daily_edition'))
        self.assertContains(response,'Daily picks are not available')
        self.assertIn('no-store',response['Cache-Control'])
    def test_discover_has_release_sections(self):
        self.client.force_login(get_user_model().objects.create_user(username='discover55'))
        self.assertContains(self.client.get(reverse('library:discover')),'Coming soon')
