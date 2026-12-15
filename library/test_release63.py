from datetime import date
from unittest.mock import patch
from django.test import SimpleTestCase
from django.core.cache import cache
from . import release63, tmdb, explore60, daily55

class ReleaseDates63(SimpleTestCase):
    def test_exact_date_and_future(self):
        fields=release63.date_fields('2027-01-19','tv',date(2026,12,8))
        self.assertEqual(fields['release_display'],'19 Jan 2027')
        self.assertTrue(fields['upcoming'])
        self.assertEqual(fields['release_label'],'Series premiere')
    def test_invalid_and_missing_dates(self):
        for value in (None,'','2027','2027-02-30','20270101'):
            self.assertEqual(release63.date_fields(value,'movie')['release_display'],'')
    def test_region_and_type_are_distinct(self):
        data={'release_dates':{'results':[{'iso_3166_1':'US','release_dates':[{'type':3,'release_date':'2026-12-01T00:00:00Z'}]},{'iso_3166_1':'IN','release_dates':[{'type':4,'release_date':'2026-12-02T00:00:00Z'},{'type':3,'release_date':'2027-01-03T00:00:00Z'},{'type':2,'release_date':'2027-01-01T00:00:00Z'}]}]}}
        self.assertEqual(release63.regional_theatrical(data),[{'label':'India theatrical release','date':'03 Jan 2027'},{'label':'India limited theatrical release','date':'01 Jan 2027'}])
    def test_next_episode(self):
        self.assertEqual(release63.next_episode({'next_episode_to_air':{'air_date':'2027-01-02','season_number':2,'episode_number':3}}),{'label':'Season 2, episode 3','date':'02 Jan 2027'})
        self.assertIsNone(release63.next_episode({'next_episode_to_air':None}))
    @patch('library.daily55.today',return_value=date(2026,12,8))
    @patch('library.explore60.tmdb.fetch')
    def test_upcoming_filters_exclude_past_and_unknown(self,fetch,day):
        fetch.return_value={'results':[{'id':912341,'title':'Future','release_date':'2027-01-01'},{'id':912342,'title':'Past','release_date':'2025-01-01'},{'id':912343,'title':'Unknown'}]}
        rows,_,_=explore60.browse('movie','ta','','horror','upcoming',1)
        self.assertEqual([r['tmdb_id'] for r in rows],[912341])
        self.assertEqual(fetch.call_args.kwargs['primary_release_date.gte'],'2026-12-08')
        self.assertEqual(fetch.call_args.kwargs['with_genres'],'27')
        cache.delete('tmdb-preview:movie:912341')
    @patch('library.daily55.tmdb.fetch',return_value={'results':[{'id':912344,'title':'Future','release_date':'2026-12-20'}]})
    def test_regional_preview_not_mislabeled(self,fetch):
        key='tmdb-preview:movie:912344';cache.delete(key)
        rows=daily55.rows_for('upcoming-india',date(2026,12,8))
        self.assertEqual(rows[0]['release_label'],'India theatrical date (TMDB)')
        self.assertIsNone(cache.get(key))
