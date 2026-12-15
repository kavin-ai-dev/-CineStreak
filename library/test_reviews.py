from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.db import IntegrityError, transaction
from .models import Review, Entry
from .tmdb import TMDBError

MOVIE={'kind':'movie','tmdb_id':12,'title':'Test film','poster':'','year':'2020','overview':'','seasons':[]}

class ReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user=get_user_model().objects.create_user(username='reviewer')
        cls.other=get_user_model().objects.create_user(username='second')
        Entry.objects.create(user=cls.user,kind='movie',tmdb_id=12,title='Test film')
    def setUp(self):
        self.client.force_login(self.user)
        self.url=reverse('library:review',args=['movie',12]); self.detail=reverse('library:detail',args=['movie',12]); self.delete=reverse('library:delete_review',args=['movie',12])
    def publish(self, **overrides):
        return self.client.post(self.url,{'rating':5,'body':'Great movie','publish':'on',**overrides})
    def test_create_and_edit_without_duplicate(self):
        self.assertEqual(self.publish().status_code,302)
        self.publish(rating=3,body='Updated'); self.assertEqual(Review.objects.count(),1)
        self.assertEqual(Review.objects.get().rating,3)
        self.assertEqual(Entry.objects.get().status,'planned')
    def test_validation_and_explicit_publish(self):
        for data in ({'rating':6},{'rating':0},{'body':'x'*1501},{'publish':''}): self.publish(**data)
        self.assertFalse(Review.objects.exists())
    def test_title_kind_and_id_validation(self):
        self.assertEqual(self.client.post(reverse('library:review',args=['other',12])).status_code,404)
        self.assertEqual(self.client.post(reverse('library:review',args=['movie',0])).status_code,404)
    def test_review_ownership(self):
        other=Review.objects.create(user=self.other,kind='movie',tmdb_id=12,rating=4)
        self.publish(); self.client.post(self.delete)
        self.assertFalse(Review.objects.filter(user=self.user).exists())
        self.assertTrue(Review.objects.filter(pk=other.pk).exists())
    def test_login_post_csrf(self):
        self.assertEqual(self.client.get(self.url).status_code,405)
        self.assertEqual(self.client.get(self.delete).status_code,405)
        self.client.logout(); self.assertEqual(self.publish().status_code,302)
        client=Client(enforce_csrf_checks=True);client.force_login(self.user)
        self.assertEqual(client.post(self.url,{'rating':5,'publish':'on'}).status_code,403)
        self.assertFalse(Review.objects.exists())
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_community_distribution_and_spoiler(self,mock):
        self.publish(rating=5,body='<script>bad</script>',spoiler='on')
        Review.objects.create(user=self.other,kind='movie',tmdb_id=12,rating=3,body='Nice')
        Review.objects.create(user=self.other,kind='tv',tmdb_id=12,rating=1)
        response=self.client.get(self.detail,{'review_sort':'low'})
        self.assertEqual(response.context['review_total'],2)
        self.assertEqual(response.context['review_average'],4)
        self.assertEqual(response.context['review_page'][0].rating,3)
        self.assertContains(response,'Contains spoilers · click to reveal')
        self.assertContains(response,'&lt;script&gt;bad&lt;/script&gt;')
        self.assertNotContains(response,'<script>bad</script>')
    @patch('library.tmdb.details',side_effect=TMDBError('Unavailable'))
    def test_unknown_title_verification_failure(self,mock):
        response=self.client.post(reverse('library:review',args=['movie',99]),{'rating':5,'publish':'on'})
        self.assertEqual(response.status_code,302);self.assertFalse(Review.objects.exists())
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_verified_title_without_watchlist(self,mock):
        self.client.force_login(self.other);self.publish();self.assertTrue(Review.objects.filter(user=self.other).exists()); self.assertFalse(Entry.objects.filter(user=self.other).exists())
    def test_database_rating_constraint(self):
        with self.assertRaises(IntegrityError), transaction.atomic(): Review.objects.create(user=self.user,kind='movie',tmdb_id=12,rating=6)
    @patch('library.tmdb.details',return_value=MOVIE)
    def test_empty_reviews_and_invalid_sort(self,mock):
        r=self.client.get(self.detail,{'review_sort':'bad','review_page':'bad'})
        self.assertContains(r,'No community reviews yet'); self.assertEqual(r.context['review_sort'],'recent'); self.assertIsNone(r.context['review_average'])
