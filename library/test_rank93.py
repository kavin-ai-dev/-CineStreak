from pathlib import Path
import os
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import rank93, tmdb
from .tests import TV


def sample(i, **extra):
    return {'id':i,'name':f'Label {i}','first_air_date':'2020-01-01','vote_average':9,'vote_count':1200,'genre_ids':[80],'original_language':'en',**extra}

class RankLogic93(SimpleTestCase):
    @patch('library.tmdb.fetch')
    def test_pages_eligibility_and_duplicate_ids(self, fetch):
        fetch.side_effect=[{'page':1,'total_pages':2,'results':[sample(1),sample(2,vote_count=999),sample(3,adult=True)]},{'page':2,'total_pages':2,'results':[sample(1),sample(4),sample(5,first_air_date='2999-01-01')]}]
        data=rank93.build_snapshot('tv')
        self.assertEqual([(r['tmdb_id'],r['rank']) for r in data['rows']],[(1,1),(4,2)])
        self.assertEqual(fetch.call_count,2)
    @patch('library.tmdb.fetch')
    def test_bounded_250(self, fetch):
        fetch.side_effect=lambda path,**kw:{'page':kw['page'],'total_pages':100,'results':[sample(i) for i in range(20*(kw['page']-1)+1,20*kw['page']+1)]}
        data=rank93.build_snapshot('tv'); self.assertEqual(len(data['rows']),250); self.assertEqual(fetch.call_count,13)
    @patch('library.tmdb.fetch',side_effect=tmdb.TMDBError('Unavailable',status=429))
    def test_failure_propagates(self, fetch):
        with self.assertRaises(tmdb.TMDBError): rank93.build_snapshot('tv')
        fetch.assert_called_once()
    def test_atomic_persistence_and_format_isolation(self):
        with TemporaryDirectory() as tmp, patch('library.local55.location',return_value=Path(tmp)):
            rank93.save_snapshot({'kind':'tv','assembled':'2026-12-13T00:00:00+00:00','rows':[{'tmdb_id':34,'rank':7}]})
            self.assertEqual(rank93.positions('tv'),{34:7}); self.assertEqual(rank93.positions('movie'),{})
            path = rank93.snapshot_path('tv')
            previous = path.stat()
            rank93.save_snapshot({'kind':'tv','assembled':'2026-12-13T00:00:01+00:00','rows':[{'tmdb_id':34,'rank':8}]})
            self.assertEqual(rank93._read.cache_info().currsize, 0)
            # Force the timestamp and size to match the original snapshot.
            os.utime(path, ns=(previous.st_atime_ns, previous.st_mtime_ns))
            self.assertEqual(path.stat().st_size, previous.st_size)
            self.assertEqual(rank93.positions('tv'),{34:8})
            self.assertEqual(rank93.positions('movie'),{})
    @patch('library.rank93.positions',return_value={34:7})
    def test_annotate_does_not_mutate_original(self, lookup):
        original=[{'kind':'tv','tmdb_id':34},{'kind':'tv','tmdb_id':35}]
        result=rank93.annotate(original); self.assertEqual(result[0]['rank93'],7); self.assertIsNone(result[1]['rank93']); self.assertNotIn('rank93',original[0]);lookup.assert_called_once_with('tv')

class RankPages93(TestCase):
    def setUp(self): self.client.force_login(get_user_model().objects.create_user(username='rank93'))
    @patch('library.rank93.snapshot',return_value=None)
    @patch('library.tmdb.fetch')
    def test_empty_snapshot_no_network(self, fetch, snapshot):
        response=self.client.get(reverse('library:rank_finder')); self.assertContains(response,'Chart not indexed yet');fetch.assert_not_called()
    @patch('library.rank93.positions',return_value={34:7})
    @patch('library.tmdb.search',return_value=[TV])
    def test_one_letter_suggestions_have_rank(self, search, positions):
        response=self.client.get(reverse('library:suggestions'),{'q':'D'});self.assertEqual(response.json()['results'][0]['rank93'],7);search.assert_called_once_with('D')
