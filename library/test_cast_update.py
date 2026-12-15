from unittest.mock import patch
from django.test import SimpleTestCase
from . import tmdb

class CastUpdateTests(SimpleTestCase):
    @patch('library.tmdb.fetch')
    def test_aggregate_cast_merges_without_duplicates(self, fetch):
        fetch.return_value = {'id': 10, 'name': 'Example series', 'credits': {'cast': [{'id': 1, 'name': 'One', 'profile_path': '/one.jpg'}, {'id': 3, 'name': 'Three'}]}, 'aggregate_credits': {'cast': [{'id': 1, 'name': 'One', 'roles': [{'character': 'Role one'}]}, {'id': 2, 'name': 'Two', 'roles': [{'character': 'Role two'}]}]}}
        cast = tmdb.details('tv', 10)['cast']
        self.assertEqual([c['id'] for c in cast], [1, 2, 3])
        self.assertEqual(cast[0]['character'], 'Role one')
        self.assertTrue(cast[0]['photo'].endswith('/one.jpg'))
        self.assertIn('aggregate_credits', fetch.call_args.kwargs['append_to_response'])

    def test_regular_fallback_and_movie_unchanged(self):
        data = {'credits': {'cast': [{'id': 1, 'name': 'One'}, {'id': 1, 'name': 'One'}, {'id': 0, 'name': 'Invalid'}]}, 'aggregate_credits': {'cast': [{'id': 2, 'name': 'Two'}]}}
        self.assertEqual([c['id'] for c in tmdb.title_cast(data, 'movie')], [1])
        data.pop('aggregate_credits')
        self.assertEqual([c['id'] for c in tmdb.title_cast(data, 'tv')], [1])
