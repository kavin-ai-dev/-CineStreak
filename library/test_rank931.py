from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import rank93, tmdb
from .test_rank93 import sample


def indexed(kind, ident, rank, name):
    return {'kind':kind,'tmdb_id':ident,'rank':rank,'title':name,'original_title':name,'year':'2020','poster':'','rating':8.0,'votes':1200,'genre_ids':[80],'language':'en'}


class ExpandedRankLogic931(SimpleTestCase):
    def test_chart_filters_preserve_rank_and_first_letter(self):
        rows=[indexed('tv',1,1,'Breaking Bad'),indexed('tv',2,301,'Prison Break'),indexed('tv',3,400,'Dark')]
        self.assertEqual(rank93.chart_matches(rows,'P',size=250),[])
        self.assertEqual([r['rank'] for r in rank93.chart_matches(rows,'p',genre='80',language='en',size=1000)],[301])
        self.assertEqual([r['rank'] for r in rank93.chart_matches(rows,'break',size=1000)],[1,301])

    @patch('library.tmdb.fetch')
    def test_expanded_limit_and_page_cap(self, fetch):
        fetch.side_effect=lambda path,**kw:{'page':kw['page'],'total_pages':900,'results':[sample(i) for i in range(20*(kw['page']-1)+1,20*kw['page']+1)]}
        self.assertEqual(len(rank93.build_snapshot('tv',500)['rows']),500)
        self.assertEqual(fetch.call_count,25)
        with self.assertRaises(ValueError): rank93.build_snapshot('tv',10001)

    def test_expanded_snapshot_keeps_legacy_format(self):
        with TemporaryDirectory() as tmp, patch('library.local55.location',return_value=Path(tmp)):
            rows=[indexed('tv',i,i,f'Title {i}') for i in range(1,502)]
            rank93.save_snapshot({'kind':'tv','assembled':'2026-12-13T00:00:00+00:00','rows':rows})
            self.assertEqual(rank93.positions('tv')[501],501)
            self.assertEqual(len(rank93.chart_page('tv',size=1000,page=2)['rows']),25)
            self.assertEqual(rank93.chart_page('tv',size=1000,page=2)['rows'][0]['rank'],26)

    @patch('library.rank93.snapshot',return_value=None)
    @patch('library.tmdb.fetch')
    def test_unranked_series_is_found_even_without_chart(self, fetch, snapshot):
        fetch.return_value={'results':[sample(2288,name='Prison Break',vote_count=45)],'total_pages':2}
        data=rank93.catalogue_rows('tv','P')
        self.assertEqual(data['rows'][0]['title'],'Prison Break')
        self.assertIsNone(data['rows'][0]['rank']);self.assertFalse(data['rows'][0]['indexed']);self.assertTrue(data['more'])
        fetch.assert_called_once_with('search/tv',query='p',include_adult='false',language='en-US',page=1)

    @patch('library.rank93.snapshot')
    @patch('library.tmdb.fetch')
    def test_all_titles_uses_kind_and_id_for_ranks(self, fetch, snapshot):
        snapshot.side_effect=lambda k: {'kind':k,'assembled':'2026-12-13','rows':[indexed('movie',7,402,'Film')]} if k=='movie' else None
        fetch.return_value={'results':[sample(7,media_type='tv'),{'id':7,'media_type':'movie','title':'Film','release_date':'2020-01-01','vote_average':8,'vote_count':5},sample(8,media_type='person'),sample(9,media_type='tv',adult=True)],'total_pages':1}
        rows=rank93.catalogue_rows('all','F')['rows']
        self.assertEqual([(r['kind'],r['rank']) for r in rows],[('tv',None),('movie',402)])
        fetch.assert_called_once_with('search/multi',query='f',include_adult='false',language='en-US',page=1)


class ExpandedRankPages931(TestCase):
    def setUp(self): self.client.force_login(get_user_model().objects.create_user(username='rank931'))

    @patch('library.rank93.snapshot',return_value=None)
    @patch('library.tmdb.fetch')
    def test_search_available_without_snapshot(self, fetch, snapshot):
        res=self.client.get(reverse('library:rank_finder'))
        self.assertContains(res,'rank-query');self.assertContains(res,'catalogue-kind');fetch.assert_not_called()

    @patch('library.rank93.snapshot',return_value=None)
    @patch('library.tmdb.fetch')
    def test_one_letter_endpoint_and_failure(self, fetch, snapshot):
        fetch.return_value={'results':[sample(10,name='Prison Break',media_type='tv')],'total_pages':1}
        res=self.client.get(reverse('library:rank_catalogue_search'),{'q':'P'})
        self.assertEqual(res.json()['rows'][0]['title'],'Prison Break')
        fetch.side_effect=tmdb.TMDBError('Unavailable')
        self.assertEqual(self.client.get(reverse('library:rank_catalogue_search'),{'q':'Prison'}).status_code,503)

    @patch('library.rank93.snapshot',return_value=None)
    @patch('library.tmdb.fetch')
    def test_chart_search_never_fetches_tmdb(self, fetch, snapshot):
        self.assertEqual(self.client.get(reverse('library:rank_chart_search'),{'q':'P'}).json()['rows'],[])
        fetch.assert_not_called()
