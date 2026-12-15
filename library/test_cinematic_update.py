from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from .tests import TV
from .tmdb import backdrop_url

class CinematicTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='cinematester'))
        self.url=reverse('library:detail',args=['tv',34])
    @patch('library.tmdb.preview',return_value=TV)
    @patch('library.tmdb.details')
    def test_cached_preview_does_not_wait_for_details(self, details, preview):
        response=self.client.get(self.url,{'quick':'1'})
        self.assertContains(response,'Loading full details')
        details.assert_not_called()
    @patch('library.tmdb.details',return_value=TV)
    @patch('library.tmdb.season_episodes')
    def test_quick_full_page_defers_episodes(self, episodes, details):
        response=self.client.get(self.url,{'quick':'1','full':'1'})
        self.assertContains(response,'Loading episodes')
        episodes.assert_not_called()
    @patch('library.tmdb.details',return_value=TV)
    @patch('library.tmdb.season_episodes',return_value=[{'episode_number':1}])
    def test_episode_fragment(self, episodes, details):
        response=self.client.get(self.url,{'season':1,'fragment':'1'})
        self.assertContains(response,'Episode 1')
        self.assertNotContains(response,'<html')
    def test_fragment_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url,{'season':1,'fragment':'1'}).status_code,302)

class BackdropTests(SimpleTestCase):
    def test_backdrop_url(self):
        self.assertEqual(backdrop_url('/test.jpg'),'https://image.tmdb.org/t/p/w1280/test.jpg')
        self.assertEqual(backdrop_url('https://evil.example/test.jpg'),'')
