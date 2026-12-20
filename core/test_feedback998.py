from datetime import timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from library.models import Entry, EpisodeLog
from accounts.models import OfflineRecoveryCodes


class Feedback998Tests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='viewer998')
        self.other = get_user_model().objects.create_user(username='other998')
        self.home = reverse('core:home')
        self.client.force_login(self.user)
        self.now = timezone.now().astimezone(ZoneInfo('Asia/Kolkata')).replace(hour=12, minute=0, second=0, microsecond=0)

    def complete(self, user, title, day=0, pk=1):
        return Entry.objects.create(user=user, kind='movie', tmdb_id=pk, title=title,
            status=Entry.Status.WATCHED, completed_at=self.now-timedelta(days=day))

    def test_empty_home_is_personal_not_demo(self):
        response = self.client.get(self.home)
        self.assertTemplateUsed(response, 'core/member_home998.html')
        self.assertContains(response, 'Welcome, viewer998.')
        self.assertContains(response, 'data-streak-current>0</strong>')
        self.assertNotContains(response, 'id="log-demo"')
        self.assertNotContains(response, '28 days')
        self.assertContains(response, 'No saved titles yet')
        self.assertIn('no-store', response['Cache-Control'])

    def test_guest_preview_is_clearly_labelled(self):
        self.client.logout()
        response = self.client.get(self.home)
        self.assertTemplateUsed(response, 'core/home.html')
        self.assertContains(response, 'SAMPLE STREAK')
        self.assertContains(response, 'DEMO · NOT PERSONAL DATA')
        self.assertContains(response, 'id="log-demo"')
        self.assertNotContains(response, 'data-streak-current')

    def test_personal_streak_and_saved_titles_are_isolated(self):
        self.complete(self.user, 'My actual movie', 0)
        self.complete(self.user, 'My previous movie', 1, 2)
        self.complete(self.other, 'Other user private title', 0)
        with patch('django.utils.timezone.now', return_value=self.now):
            response = self.client.get(self.home)
        self.assertContains(response, 'data-streak-current>2</strong>')
        self.assertContains(response, 'My actual movie')
        self.assertNotContains(response, 'Other user private title')
        self.client.force_login(self.other)
        with patch('django.utils.timezone.now', return_value=self.now):
            response = self.client.get(self.home)
        self.assertContains(response, 'data-streak-current>1</strong>')
        self.assertNotContains(response, 'My actual movie')

    def test_watchlist_and_episode_rules(self):
        Entry.objects.create(user=self.user, kind='movie', tmdb_id=1, title='Saved only')
        entry = Entry.objects.create(user=self.user, kind='tv', tmdb_id=2, title='My series', status='watching')
        with patch('django.utils.timezone.now', return_value=self.now):
            response = self.client.get(self.home)
            self.assertEqual(response.context['activity']['current'], 0)
            EpisodeLog.objects.create(entry=entry, season=1, episode=1)
            EpisodeLog.objects.create(entry=entry, season=1, episode=2)
            response = self.client.get(self.home)
            self.assertEqual(response.context['activity']['current'], 1)
            self.assertEqual(response.context['activity']['today_count'], 2)
        self.assertContains(response, 'How do streaks work?')
        self.assertContains(response, 'India time (IST)')

    def test_yesterday_streak_alive_and_missed_day_breaks(self):
        self.complete(self.user, 'Earlier title', 3)
        self.complete(self.user, 'Another title', 2, 2)
        with patch('django.utils.timezone.now', return_value=self.now):
            response = self.client.get(self.home)
            self.assertEqual(response.context['activity']['current'], 0)
            self.assertEqual(response.context['activity']['longest'], 2)
            self.complete(self.user, 'Yesterday title', 1, 3)
            response = self.client.get(self.home)
            self.assertEqual(response.context['activity']['current'], 3)
            self.assertEqual(response.context['activity']['today_count'], 0)

    def test_navigation_and_replay_available(self):
        response = self.client.get(self.home)
        self.assertContains(response, 'aria-label="Primary navigation"')
        for name in ('core:home', 'library:discover', 'library:journey', 'accounts:people', 'accounts:dashboard', 'accounts:chat_inbox', 'accounts:inbox'):
            self.assertContains(response, reverse(name))
        self.assertContains(response, 'data-tour-replay')
        self.assertContains(response, 'data-tour-nav')

    def test_recovery_reminder_never_displays_digests(self):
        self.assertContains(self.client.get(self.home), 'You do not have an active recovery-code set')
        OfflineRecoveryCodes.objects.create(user=self.user, digests=['private-digest-for-test'])
        response = self.client.get(self.home)
        self.assertContains(response, 'Keep your recovery codes in a password manager')
        self.assertNotContains(response, 'private-digest-for-test')
        self.user.is_staff = True
        self.user.save(update_fields=['is_staff'])
        self.assertNotContains(self.client.get(self.home), 'Keep your account safe')

    def test_download_ui_is_private_and_no_cache(self):
        from django.test import override_settings
        with override_settings(CINESTREAK_OPEN_REGISTRATION=True, CINESTREAK_CODE_SIGNUP=True,
                CINESTREAK_TURNSTILE_SITEKEY='site', CINESTREAK_TURNSTILE_SECRET='secret',
                CINESTREAK_SUPPORT_EMAIL='support@example.com',
                CINESTREAK_TURNSTILE_HOSTNAME='cinestreak.onrender.com'):
            self.client.logout()
            with patch('accounts.codes997.verify_turnstile', return_value=True):
                response = self.client.post(reverse('accounts:register'), {
                    'username':'newviewer998', 'password1':'Cinema-Unique-8359!',
                    'password2':'Cinema-Unique-8359!', 'agree':'on', 'save_codes':'on',
                    'cf-turnstile-response':'token',
                })
        self.assertContains(response, 'data-private-codes998')
        self.assertContains(response, 'data-recovery-code998', count=5)
        self.assertContains(response, 'data-download-codes998')
        self.assertIn('no-store', response['Cache-Control'])
        for code in response.context['codes']:
            self.assertNotIn(code, str(dict(self.client.session)))
