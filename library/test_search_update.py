from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from . import tmdb
from .tests import MOVIE, TV

class SuggestionsTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='searchtester'))

    @patch('library.tmdb.search', return_value=[MOVIE])
    def test_short_query_and_suggestions(self, search):
        url = reverse('library:suggestions')
        self.assertEqual(self.client.get(url, {'q':''}).json(), {'results':[]})
        search.assert_not_called()
        result = self.client.get(url, {'q':'Pri'}).json()['results'][0]
        self.assertEqual(result['url'], reverse('library:detail', args=['movie',12]))
        self.assertEqual(result['title'], MOVIE['title'])

    @patch('library.tmdb.search', side_effect=tmdb.TMDBError('Try again.'))
    def test_search_error(self, search):
        self.assertEqual(self.client.get(reverse('library:suggestions'), {'q':'Pri'}).status_code, 503)

    @patch('library.tmdb.details', return_value={**TV, 'seasons':[{'season_number':1,'episode_count':22},{'season_number':5,'episode_count':9}]})
    @patch('library.tmdb.season_episodes', return_value=[{'episode_number':i} for i in range(1,10)])
    def test_season_five(self, episodes, details):
        response = self.client.get(reverse('library:detail', args=['tv',34]), {'season':5})
        self.assertEqual(len(response.context['episodes']),9)
        self.assertEqual(response.context['selected'],5)
        episodes.assert_called_once_with(34,5)
        self.assertContains(response, 'Episode 9')

    @patch('library.tmdb.details', return_value={**TV, 'seasons':[{'season_number':5,'episode_count':9}]})
    @patch('library.tmdb.season_episodes', side_effect=tmdb.TMDBError('Service unavailable.'))
    def test_season_error(self, episodes, details):
        response = self.client.get(reverse('library:detail', args=['tv',34]), {'season':5})
        self.assertContains(response,'Service unavailable.')
        self.assertContains(response,'Retry season')
        self.assertNotContains(response,'No episodes were returned')

class EpisodeFetchTests(SimpleTestCase):
    @patch('library.tmdb.fetch', side_effect=[{'episodes':[]},{'episodes':[{'episode_number':9},{'episode_number':1}]}])
    def test_empty_retry(self, fetch):
        self.assertEqual([e['episode_number'] for e in tmdb.season_episodes(2288,5)], [1,9])
        self.assertEqual(fetch.call_args_list[1].kwargs, {'refresh':True})
