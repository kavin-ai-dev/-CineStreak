from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from .models import Entry, Review, TitleMetadata
from .identity import chart_rows, remember, taste_for
from .related import target_genres, recommendations

class CrossFormatTests(SimpleTestCase):
    def test_genre_mapping(self):
        self.assertEqual(target_genres(['Sci-Fi & Fantasy','Mystery'],'movie'),[878,14,9648])
        self.assertEqual(target_genres(['Science Fiction','Fantasy'],'tv'),[10765])
    @patch('library.tmdb.fetch')
    @patch('library.tmdb.preview',return_value={'genres':['Mystery','Sci-Fi & Fantasy']})
    def test_filter_and_cross_format(self, preview, fetch):
        fetch.return_value={'results':[{'id':5,'title':'Movie','genre_ids':[878,9648]},{'id':6,'title':'Unrelated','genre_ids':[35]},{'id':7,'title':'Adult','adult':True,'genre_ids':[878]}]}
        rows=recommendations('tv',5,'movie')
        self.assertEqual([(r['kind'],r['tmdb_id']) for r in rows],[('movie',5)])
        self.assertEqual(fetch.call_args.args[0],'discover/movie')
    @patch('library.tmdb.fetch',return_value={'results':[{'id':5,'name':'Self','genre_ids':[9648]},{'id':8,'name':'Other','genre_ids':[9648]},{'id':8,'name':'Duplicate','genre_ids':[9648]}]})
    @patch('library.tmdb.preview',return_value={'genres':['Mystery']})
    def test_no_self_or_duplicate(self,preview,fetch):
        self.assertEqual([r['tmdb_id'] for r in recommendations('tv',5,'tv')],[8])

class IdentityChartTests(TestCase):
    def setUp(self):
        self.users=[get_user_model().objects.create_user(username=f'chart{i}') for i in range(6)]
        self.client.force_login(self.users[0])
    def test_chart_threshold_and_kind(self):
        for u in self.users[:5]: Review.objects.create(user=u,kind='movie',tmdb_id=1,rating=4)
        Review.objects.create(user=self.users[0],kind='movie',tmdb_id=2,rating=5)
        Review.objects.create(user=self.users[0],kind='tv',tmdb_id=1,rating=1)
        remember('movie',1,{'title':'Ranked title','genres':['Drama']})
        ranked,early=chart_rows('movie')
        self.assertEqual([(r['tmdb_id'],r['votes']) for r in ranked],[(1,5)])
        self.assertEqual([r['tmdb_id'] for r in early],[2])
        self.assertContains(self.client.get(reverse('library:charts')),'Ranked title')
    def test_taste_coverage_and_genre_overlap(self):
        u=self.users[0]
        for i in (1,2): Entry.objects.create(user=u,kind='movie',tmdb_id=i,title='Test',status='watched')
        remember('movie',1,{'title':'Test','genres':['Drama','Mystery','Drama']})
        data=taste_for(u)
        self.assertEqual((data['taste_covered'],data['taste_total']),(1,2))
        self.assertEqual([r['percent'] for r in data['taste_genres']],[100,100])
    def test_related_auth_and_validation(self):
        url=reverse('library:related',args=['tv',5]);self.client.logout()
        self.assertEqual(self.client.get(url).status_code,302)
        self.client.force_login(self.users[0]);self.assertEqual(self.client.get(url,{'target':'bad'}).status_code,404)
    @patch('library.discovery54.recommendations',return_value=[])
    def test_empty_recommendations(self,mock):
        self.assertContains(self.client.get(reverse('library:related',args=['tv',5]),{'fragment':'1'}),'No genre matches')
