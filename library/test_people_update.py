from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from . import tmdb

MOVIE = {'id':12,'title':'Example film','release_date':'2020-01-01','vote_average':7.8,'vote_count':42,'runtime':105,'imdb_id':'tt12345','genres':[{'name':'Drama'}], 'credits':{'cast':[{'id':8,'name':'Example actor','character':'Hero','profile_path':'/face.jpg'}],'crew':[{'id':9,'name':'Example director','job':'Director'}]}}
PERSON = {'name':'Example actor','biography':'Sample biography.','combined_credits':{'cast':[{'id':12,'media_type':'movie','title':'Example film','release_date':'2020-01-01','character':'Hero'},{'id':12,'media_type':'movie','title':'Example film','character':'Other role'},{'id':34,'media_type':'tv','name':'Example series','first_air_date':'2021-01-01'}],'crew':[]}}

class PeopleDataTests(SimpleTestCase):
    @patch('library.tmdb.fetch',return_value=MOVIE)
    def test_title_details(self,fetch):
        title=tmdb.details('movie',12)
        self.assertEqual(title['cast'][0]['id'],8)
        self.assertEqual(title['leads'][0]['name'],'Example director')
        self.assertEqual(title['rating'],7.8)
        self.assertEqual(title['imdb'],'https://www.imdb.com/title/tt12345/')
        fetch.assert_called_once_with('movie/12',language='en-US',append_to_response='credits,external_ids,watch/providers,videos,release_dates')
    @patch('library.tmdb.fetch',return_value=PERSON)
    def test_filmography(self,fetch):
        person=tmdb.person_details(8)
        self.assertEqual(len(person['movies']),1)
        self.assertEqual(person['movies'][0]['roles'],['Hero','Other role'])
        self.assertEqual(len(person['series']),1)
    def test_invalid_imdb_link(self):
        self.assertEqual(tmdb.imdb_url('https://evil.example','title'),'')

class PeoplePageTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='people_test'))
    @patch('library.tmdb.fetch',return_value=MOVIE)
    def test_cast_link_and_rating(self,fetch):
        response=self.client.get(reverse('library:detail',args=['movie',12]))
        self.assertContains(response,'Example actor')
        self.assertContains(response,reverse('library:person',args=[8]))
        self.assertContains(response,'TMDB')
    @patch('library.tmdb.fetch',return_value=PERSON)
    def test_person_page(self,fetch):
        response=self.client.get(reverse('library:person',args=[8]))
        self.assertContains(response,'Sample biography.')
        self.assertContains(response,'Example film')
        self.assertContains(response,'Example series')
    def test_person_login_required(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('library:person',args=[8])).status_code,302)
