from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from . import tmdb

class MetadataTests(SimpleTestCase):
    def test_providers_region(self):
        data={'watch/providers':{'results':{'IN':{'flatrate':[{'provider_name':'Example','logo_path':'/example.jpg'}]},'US':{'buy':[{'provider_name':'Other'}]}}}}
        self.assertEqual(tmdb.provider_groups(data)[0]['items'][0]['name'],'Example')
        self.assertEqual(len(tmdb.provider_groups(data)),1)
    def test_trailer(self):
        self.assertEqual(tmdb.official_trailer({'videos':{'results':[{'site':'YouTube','official':True,'type':'Trailer','key':'abcdefghijk'}]}}),'https://www.youtube.com/watch?v=abcdefghijk')
        self.assertEqual(tmdb.official_trailer({'videos':{'results':[{'site':'YouTube','official':False,'type':'Trailer','key':'abcdefghijk'}]}}),'')
    @patch('library.tmdb.fetch',return_value={'results':[]})
    def test_filters(self,fetch):
        tmdb.filtered_titles('tv','ko','KR')
        self.assertEqual(fetch.call_args.kwargs['with_original_language'],'ko')
        self.assertEqual(fetch.call_args.kwargs['with_origin_country'],'KR')

class PremiumViewsTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='premium'))
    @patch('library.tmdb.search',return_value=[])
    def test_first_letter(self,search):
        self.assertEqual(self.client.get(reverse('library:suggestions'),{'q':'L'}).status_code,200)
        search.assert_called_once_with('L')
    @patch('library.tmdb.filtered_titles',return_value=[])
    def test_explore(self,filtered):
        self.assertContains(self.client.get(reverse('library:explore'),{'kind':'tv','language':'ko','country':'KR'}),'Popular matches')
        filtered.assert_called_once_with('tv','ko','KR')
