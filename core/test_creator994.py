from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from .creator994 import PORTRAIT, VIDEO


@override_settings(CINESTREAK_OPEN_REGISTRATION=False)
class CreatorPageTests(TestCase):
    def setUp(self):
        self.url = reverse('core:about_creator')

    def test_public_creator_credit_without_opening_registration(self):
        with patch('core.creator994.finders.find', return_value=None):
            response = self.client.get(self.url)
        self.assertContains(response, 'Kavin Prasanna S S')
        self.assertContains(response, 'Creator &amp; Developer of CineStreak')
        self.assertContains(response, 'AI assistance')
        self.assertNotContains(response, 'Join CineStreak')
        self.assertContains(response, 'cs994-monogram')
        self.assertNotContains(response, PORTRAIT)

    def test_portrait_when_provided(self):
        with patch('core.creator994.finders.find', return_value='/local/portrait.jpg'):
            response = self.client.get(self.url)
        self.assertContains(response, '/static/' + PORTRAIT)
        self.assertContains(response, 'alt="Portrait of Kavin Prasanna S S"')
        self.assertNotContains(response, 'class="cs994-monogram"')

    def test_post_cannot_change_creator(self):
        self.assertEqual(self.client.post(self.url, {'creator_name': 'Other'}).status_code, 405)

    def test_home_footer_has_link(self):
        self.assertContains(self.client.get(reverse('core:home')), self.url)

    def test_signed_in_settings_has_creator_link(self):
        self.client.force_login(get_user_model().objects.create_user(username='creator_page_reader'))
        response = self.client.get(reverse('accounts:settings'))
        self.assertContains(response, self.url, count=3)

    def test_credits_preserve_tmdb_attribution(self):
        response = self.client.get(reverse('library:credits'))
        self.assertContains(response, self.url)
        self.assertContains(response, 'This product uses the TMDB API but is not endorsed or certified by TMDB.')

    def test_intro_uses_local_video_and_manual_play_control(self):
        response = self.client.get(self.url)
        self.assertContains(response, '/static/' + VIDEO)
        self.assertContains(response, 'muted playsinline preload="none"')
        self.assertContains(response, 'data-film-toggle hidden')
        self.assertNotContains(response, ' autoplay')

    def test_still_fallback_if_video_missing(self):
        with patch('core.creator994.finders.find', side_effect=lambda name: '/local/portrait.jpg' if name == PORTRAIT else None):
            response = self.client.get(self.url)
        self.assertContains(response, '/static/' + PORTRAIT)
        self.assertNotContains(response, 'data-film-src')

    def test_no_media_if_portrait_missing(self):
        with patch('core.creator994.finders.find', return_value=None):
            response = self.client.get(self.url)
        self.assertContains(response, 'cs994-monogram')
        self.assertNotContains(response, 'data-film-src')
