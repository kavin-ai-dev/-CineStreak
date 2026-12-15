from unittest.mock import patch
from django.core.cache import cache
from django.test import SimpleTestCase
from .related import recommendations, plot_similarity, plot_terms
from . import tmdb

class TitleRelevanceTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @patch('library.tmdb.preview', return_value={'genres':['Mystery'], 'overview':'Detective investigates disappearances in an isolated village.'})
    @patch('library.tmdb.fetch')
    def test_native_and_plot_rank(self, fetch, preview):
        fetch.return_value={'results':[
            {'id':2,'name':'Popular unrelated','genre_ids':[9648],'popularity':9000,'overview':'A family opens a restaurant.'},
            {'id':3,'name':'Village mystery','genre_ids':[9648],'popularity':2,'overview':'Detective investigates disappearances in an isolated village.'},
            {'id':8,'name':'Self','genre_ids':[9648]},
        ]}
        self.assertEqual([r['tmdb_id'] for r in recommendations('tv',8,'tv')],[3,2])
        self.assertEqual(fetch.call_args.args[0],'tv/8/recommendations')

    @patch('library.tmdb.preview', return_value={'genres':['Crime','Mystery'], 'overview':'Detective investigates disappearances.'})
    @patch('library.tmdb.fetch')
    def test_cross_format_narrow_first(self, fetch, preview):
        fetch.return_value={'results':[{'id':3,'title':'Mystery film','genre_ids':[80,9648]}]}
        self.assertEqual(recommendations('tv',8,'movie')[0]['tmdb_id'],3)
        self.assertEqual(fetch.call_args.args[0],'discover/movie')
        self.assertEqual(fetch.call_args.kwargs['with_genres'],'80,9648')

    @patch('library.tmdb.preview', return_value={'genres':['Mystery'], 'overview':'Detective investigates disappearances.'})
    @patch('library.tmdb.fetch')
    def test_empty_native_falls_back(self, fetch, preview):
        fetch.side_effect=[{'results':[]},{'results':[{'id':3,'name':'Mystery series','genre_ids':[9648]}]}]
        self.assertEqual(recommendations('tv',8,'tv')[0]['tmdb_id'],3)
        self.assertEqual(fetch.call_args.args[0],'discover/tv')

    @patch('library.tmdb.preview', return_value={'genres':['Mystery'], 'overview':'Detective investigates disappearances.'})
    @patch('library.tmdb.fetch',side_effect=tmdb.TMDBError('Rejected',status=401))
    def test_native_auth_no_extra_requests(self, fetch, preview):
        with self.assertRaises(tmdb.TMDBError): recommendations('tv',8,'tv')
        fetch.assert_called_once()

    def test_plot_similarity(self):
        terms=plot_terms('Time travel, secret tunnels and missing children')
        self.assertGreater(plot_similarity(terms,'Secret tunnels and missing children'),plot_similarity(terms,'Restaurant cooking competition'))
