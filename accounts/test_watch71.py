from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from .models import Friendship, WatchPlan, WatchCheckin
from .watch71 import streak_for, today_ist

class Watch71Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model();cls.a=U.objects.create_user(username='watch_a');cls.b=U.objects.create_user(username='watch_b');cls.c=U.objects.create_user(username='watch_c')
        cls.pair=Friendship.objects.create(low=cls.a,high=cls.b,requester=cls.a,accepted=True)
        cls.plan=WatchPlan.objects.create(friendship=cls.pair,creator=cls.a,title='Dark',mode='duo')
    def url(self): return reverse('accounts:watch_plans',args=[self.pair.pk])
    def act(self,action): return self.client.post(reverse('accounts:watch_action',args=[self.plan.pk]),{'action':action})
    def test_login_required(self): self.assertEqual(self.client.get(self.url()).status_code,302)
    def test_outsider(self):
        self.client.force_login(self.c);self.assertEqual(self.client.get(self.url()).status_code,404);self.assertEqual(self.act('accept').status_code,404)
    def test_accept_only_recipient(self):
        self.client.force_login(self.a);self.assertEqual(self.act('accept').status_code,400)
        self.client.force_login(self.b);self.assertEqual(self.act('accept').status_code,302);self.plan.refresh_from_db();self.assertTrue(self.plan.accepted)
    def test_no_checkin_before_accept(self):
        self.client.force_login(self.a);self.assertEqual(self.act('checkin').status_code,400);self.assertFalse(WatchCheckin.objects.exists())
    def test_idempotent_and_undo(self):
        WatchPlan.objects.filter(pk=self.plan.pk).update(accepted=True);self.client.force_login(self.a)
        self.assertEqual(self.act('checkin').status_code,302);self.assertEqual(self.act('checkin').status_code,302);self.assertEqual(WatchCheckin.objects.count(),1)
        self.assertEqual(self.act('undo').status_code,302);self.assertFalse(WatchCheckin.objects.exists())
    def test_streak(self):
        d=date(2026,12,8);self.assertEqual(streak_for([d,d-timedelta(days=1),d-timedelta(days=3)],d),2);self.assertEqual(streak_for([d-timedelta(days=2)],d),0);self.assertEqual(streak_for([d-timedelta(days=1)],d),1)
    def test_both_checkins_and_page(self):
        WatchPlan.objects.filter(pk=self.plan.pk).update(accepted=True)
        for person in (self.a,self.b): self.client.force_login(person);self.assertEqual(self.act('checkin').status_code,302)
        self.assertContains(self.client.get(self.url()),'Joint streak');self.assertEqual(WatchCheckin.objects.count(),2)
    def test_theatre_date(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url(),{'title':'Film','mode':'theatre','date':'bad'}).status_code,400)
        self.assertEqual(self.client.post(self.url(),{'title':'Film','mode':'theatre','date':today_ist().isoformat()}).status_code,302)
        self.assertTrue(WatchPlan.objects.filter(mode='theatre').exists())
    def test_pending_connection_denied(self):
        Friendship.objects.filter(pk=self.pair.pk).update(accepted=False);self.client.force_login(self.a);self.assertEqual(self.client.get(self.url()).status_code,404);self.assertEqual(self.act('remove').status_code,404)
    def test_remove_cascade(self):
        WatchCheckin.objects.create(plan=self.plan,user=self.a,day=today_ist());self.client.force_login(self.b);self.assertEqual(self.act('remove').status_code,302);self.assertFalse(WatchCheckin.objects.exists())
    def test_csrf(self):
        c=Client(enforce_csrf_checks=True);c.force_login(self.a);self.assertEqual(c.post(self.url(),{'title':'Film','mode':'duo'}).status_code,403)
