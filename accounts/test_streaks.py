from datetime import date, timedelta, datetime, timezone as dt_timezone
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from library.models import Entry, EpisodeLog
from .streaks import summarize, activity_for
from unittest.mock import patch

class StreakMathTests(SimpleTestCase):
    def test_today_and_duplicate_activity(self):
        today=date(2026,12,5)
        result=summarize({today:5,today-timedelta(days=1):2},today)
        self.assertEqual((result['current'],result['longest'],result['active_days'],result['year_total']),(2,2,2,7))
    def test_yesterday_grace_and_gap(self):
        today=date(2026,12,5)
        self.assertEqual(summarize({today-timedelta(days=1):1},today)['current'],1)
        self.assertEqual(summarize({today-timedelta(days=2):1},today)['current'],0)
    def test_calendar_and_future(self):
        today=date(2024,2,29)
        result=summarize({today+timedelta(days=1):99,today:1},today)
        cells=[c for w in result['weeks'] for c in w['cells'] if c]
        self.assertEqual(len(cells),365)
        self.assertEqual(cells[-1]['date'],today.isoformat())
        self.assertEqual(result['year_total'],1)
    def test_longest_is_not_limited_to_calendar(self):
        today=date(2026,12,5)
        result=summarize({today-timedelta(days=i):1 for i in range(400)},today)
        self.assertEqual(result['longest'],400)
        self.assertEqual(result['active_days'],365)
        self.assertTrue(result['badges'][-1]['earned'])

class StreakIntegrationTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='streak_owner')
        self.other=get_user_model().objects.create_user(username='streak_other')
    def test_records_isolation_and_undo(self):
        now=timezone.now()
        Entry.objects.create(user=self.user,kind='movie',tmdb_id=1,title='A',status='watched',completed_at=now)
        Entry.objects.create(user=self.other,kind='movie',tmdb_id=1,title='A',status='watched',completed_at=now)
        show=Entry.objects.create(user=self.user,kind='tv',tmdb_id=2,title='B',status='watching')
        log=EpisodeLog.objects.create(entry=show,season=1,episode=1)
        self.assertEqual(activity_for(self.user)['today_count'],2)
        log.delete()
        self.assertEqual(activity_for(self.user)['today_count'],1)
        self.assertEqual(activity_for(self.other)['today_count'],1)
    def test_india_midnight(self):
        stamp=datetime(2026,12,4,19,0,tzinfo=dt_timezone.utc)
        Entry.objects.create(user=self.user,kind='movie',tmdb_id=1,title='A',status='watched',completed_at=stamp)
        with patch('django.utils.timezone.now',return_value=stamp):
            self.assertEqual(activity_for(self.user)['today_count'],1)
    def test_dashboard_contains_real_calendar(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse('accounts:dashboard')),'Last 365 days')
