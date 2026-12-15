from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from .models import Entry, EpisodeLog
from .tmdb import TMDBError, poster_url

MOVIE={'kind':'movie','tmdb_id':12,'title':'Test film','poster':'','year':'2020','overview':'','seasons':[]}
TV={'kind':'tv','tmdb_id':34,'title':'Test series','poster':'','year':'2021','overview':'','seasons':[{'season_number':1}]}

class LibraryTests(TestCase):
    def setUp(self):
        User=get_user_model()
        self.user=User.objects.create_user(username='viewer',password='safe_test_123!')
        self.other=User.objects.create_user(username='other',password='safe_test_456!')
        self.client.force_login(self.user)
    def test_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('library:journey')).status_code,302)
    @patch('library.tmdb.search',return_value=[MOVIE])
    def test_search(self,mock):
        response=self.client.get(reverse('library:discover'),{'q':'Test film'})
        self.assertContains(response,'Test film')
        mock.assert_called_once_with('Test film')
    @patch('library.tmdb.search',side_effect=TMDBError('Service offline.'))
    def test_api_error(self,mock):
        self.assertContains(self.client.get(reverse('library:discover'),{'q':'test'}),'Service offline.')
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_save_and_complete_once(self,mock):
        url=reverse('library:save',args=['movie',12])
        self.assertEqual(self.client.post(url,{'status':'planned'}).status_code,302)
        self.client.post(url,{'status':'watched'})
        entry=Entry.objects.get(user=self.user)
        first=entry.completed_at
        self.client.post(url,{'status':'watched'})
        entry.refresh_from_db()
        self.assertEqual(Entry.objects.count(),1)
        self.assertIsNotNone(first)
        self.assertEqual(entry.completed_at,first)
        self.assertEqual(entry.status,'watched')
    @patch('library.tmdb.details',return_value=TV)
    @patch('library.tmdb.season_episodes',return_value=[{'episode_number':1}])
    def test_episode_unique_and_undo(self,season_mock,detail_mock):
        url=reverse('library:episode',args=[34,1,1])
        for _ in range(2): self.client.post(url,{'action':'mark'})
        self.assertEqual(EpisodeLog.objects.count(),1)
        self.assertEqual(Entry.objects.get().status,'watching')
        self.assertContains(self.client.get(reverse('library:detail',args=['tv',34])),'Episode 1')
        self.client.post(url,{'action':'undo'})
        self.assertEqual(EpisodeLog.objects.count(),0)
    @patch('library.tmdb.details',return_value=TV)
    @patch('library.tmdb.season_episodes',return_value=[{'episode_number':1}])
    def test_invalid_episode_rejected(self,season_mock,detail_mock):
        response=self.client.post(reverse('library:episode',args=[34,1,99]),{'action':'mark'})
        self.assertEqual(response.status_code,404)
        self.assertEqual(EpisodeLog.objects.count(),0)
    def test_other_users_data_private(self):
        entry=Entry.objects.create(user=self.other,kind='movie',tmdb_id=11,title='Other private movie')
        self.assertNotContains(self.client.get(reverse('library:journey')),'Other private movie')
        self.assertEqual(self.client.post(reverse('library:remove',args=[entry.pk])).status_code,404)
        self.assertTrue(Entry.objects.filter(pk=entry.pk).exists())
    def test_post_and_csrf_required(self):
        url=reverse('library:save',args=['movie',12])
        self.assertEqual(self.client.get(url).status_code,405)
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(url,{'status':'watched'}).status_code,403)
    def test_poster_url(self):
        self.assertEqual(poster_url('https://example.com/x.jpg'),'')
        self.assertEqual(poster_url('/test.jpg'),'https://image.tmdb.org/t/p/w342/test.jpg')
