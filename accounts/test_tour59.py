from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Profile

class TourTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='tour59')
        self.client.force_login(self.user)
        self.url=reverse('accounts:tour_finish')
    def test_first_visit_and_replay(self):
        r=self.client.get(reverse('accounts:dashboard'))
        self.assertContains(r,'data-auto="1"')
        self.assertContains(r,'data-tour-replay')
    def test_completed_persists_per_account(self):
        self.assertEqual(self.client.post(self.url).json(),{'ok':True})
        self.assertTrue(Profile.objects.get(user=self.user).tour_completed)
        self.client.logout();self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('accounts:dashboard')),'data-auto="0"')
        other=get_user_model().objects.create_user(username='tour59_other')
        self.client.force_login(other)
        self.assertContains(self.client.get(reverse('accounts:dashboard')),'data-auto="1"')
    def test_requires_post_and_login(self):
        self.assertEqual(self.client.get(self.url).status_code,405)
        self.client.logout();self.assertEqual(self.client.post(self.url).status_code,302)
