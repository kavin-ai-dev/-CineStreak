from datetime import date,timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase,SimpleTestCase
from django.urls import reverse
from django.core import signing
from . import explore60,premiere60
from .models import PremiereInterest

class GenreTests(SimpleTestCase):
    def test_crime_thriller(self): self.assertEqual(explore60.parse_genres('Crime thriller','movie'),('80,53',''))
    def test_science_fiction(self): self.assertEqual(explore60.parse_genres('sci-fi','movie'),('878',''))
    def test_tv_approximation(self): self.assertIn('approximation',explore60.parse_genres('Horror','tv')[1])
    def test_invalid(self):
        with self.assertRaises(ValueError): explore60.parse_genres('unknown category','movie')
    @patch('library.explore60.tmdb.fetch',return_value={'results':[],'total_pages':4})
    def test_combined_filters(self,fetch):
        rows,pages,note=explore60.browse('movie','ta','IN','crime thriller','rated',2)
        self.assertEqual(pages,4)
        self.assertEqual(fetch.call_args.kwargs['with_genres'],'80,53')
        self.assertEqual(fetch.call_args.kwargs['with_original_language'],'ta')
        self.assertEqual(fetch.call_args.kwargs['with_origin_country'],'IN')
        self.assertEqual(fetch.call_args.kwargs['page'],2)
        self.assertEqual(fetch.call_args.kwargs['vote_count.gte'],100)

class PremiereTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='premiere60')
        self.client.force_login(self.user)
        self.release=premiere60.today()+timedelta(days=20)
        self.token=signing.dumps(['movie',123,'Future film',str(self.release)],salt=premiere60.SALT)
    def vote(self,action,token=None):
        return self.client.post(reverse('library:premiere_ballot'),{'ballot':self.token if token is None else token,'action':action})
    @patch('library.premiere60.tmdb.fetch',return_value={'results':[]})
    def test_page(self,fetch): self.assertContains(self.client.get(reverse('library:premiere')),'The next story starts here.')
    def test_vote_change_and_follow_independent(self):
        self.assertEqual(self.vote('yes').status_code,302); self.vote('follow'); self.vote('maybe')
        item=PremiereInterest.objects.get(user=self.user); self.assertEqual(item.vote,'maybe'); self.assertTrue(item.following)
        self.vote('clear'); item.refresh_from_db(); self.assertEqual(item.vote,''); self.assertTrue(item.following)
    def test_invalid_ballot(self):
        self.assertEqual(self.vote('yes','tampered').status_code,400); self.assertFalse(PremiereInterest.objects.exists())
    def test_aggregate_real_votes(self):
        self.vote('yes'); other=get_user_model().objects.create_user(username='other60')
        PremiereInterest.objects.create(user=other,kind='movie',tmdb_id=123,title='Future film',release_date=self.release,vote='no')
        row=premiere60.attach_votes([{'tmdb_id':123}],'movie',self.user)[0]
        self.assertEqual(row['total'],2); self.assertEqual(row['poll'][0]['percent'],50.0)
    def test_private_unfollow(self):
        other=get_user_model().objects.create_user(username='private60')
        item=PremiereInterest.objects.create(user=other,kind='movie',tmdb_id=123,title='Future film',release_date=self.release,following=True)
        self.client.post(reverse('library:premiere_unfollow',args=[item.pk])); item.refresh_from_db(); self.assertTrue(item.following)
    @patch('library.premiere60.tmdb.fetch')
    def test_catalog_window(self,fetch):
        day=date(2026,12,8)
        fetch.return_value={'results':[{'id':123,'title':'Future','release_date':'2027-01-01'},{'id':124,'title':'Past','release_date':'2025-01-01'},{'id':125,'title':'Unknown','release_date':''}]}
        rows,_=premiere60.catalog(premiere60.filters({}),day)
        self.assertEqual([r['tmdb_id'] for r in rows],[123]); self.assertEqual(fetch.call_args.kwargs['primary_release_date.gte'],str(day))
    def test_requires_login(self):
        self.client.logout(); self.assertEqual(self.vote('yes').status_code,302); self.assertFalse(PremiereInterest.objects.exists())
