import re
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from .models import RecoveryChallenge, VerifiedRecoveryEmail, RecoveryRate, Friendship, CinemaMessage, UserBlock

OLD = 'Original-Secure-Cinema-7341!'
NEW = 'Replaced-Cinema-Key-9216!'
EMAIL = 'member@example.com'


@override_settings(CINESTREAK_RECOVERY_ENABLED=True, CINESTREAK_RECOVERY_TRANSPORT='django', EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', CINESTREAK_OPEN_REGISTRATION=False)
class Recovery993Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U = get_user_model()
        cls.a = U.objects.create_user(username='recover_a', password=OLD, email='unverified@example.com')
        cls.b = U.objects.create_user(username='recover_b', password=OLD)
        cls.admin = U.objects.create_superuser(username='recover_admin', password=OLD, email='admin@example.com')

    def url(self, name):
        return reverse('accounts:'+name)

    def send_link(self, email=EMAIL, password=OLD):
        return self.client.post(self.url('email993'), {'action':'send','email':email,'password':password})

    def code(self):
        return re.search(r'code is ([0-9]{8})',mail.outbox[-1].body).group(1)

    def verify(self, code):
        return self.client.post(self.url('email993'),{'action':'verify','code':code})

    def seed(self, user=None, email=EMAIL):
        VerifiedRecoveryEmail.objects.create(user=user or self.a,email=email)

    def request_reset(self,email=EMAIL, client=None):
        return (client or self.client).post(self.url('recovery992'),{'action':'send','email':email})

    def reset(self, code, client=None, password=NEW):
        return (client or self.client).post(self.url('recovery992'),{'action':'reset','code':code,'new_password1':password,'new_password2':password})

    def test_link_success_and_replay(self):
        self.client.force_login(self.a)
        self.assertContains(self.send_link('MEMBER@example.com'),'Code sent')
        code = self.code()
        row = RecoveryChallenge.objects.get(user=self.a,purpose='link')
        self.assertNotEqual(row.digest,code)
        self.assertFalse(VerifiedRecoveryEmail.objects.exists())
        self.assertRedirects(self.verify(code),self.url('email993'))
        self.assertEqual(VerifiedRecoveryEmail.objects.get(user=self.a).email,EMAIL)
        self.assertContains(self.verify(code),'invalid or expired')
        self.assertEqual(get_user_model().objects.get(pk=self.a.pk).email,'unverified@example.com')

    def test_link_wrong_password(self):
        self.client.force_login(self.a)
        self.assertContains(self.send_link(password='wrong'),'Unable to send')
        self.assertFalse(RecoveryChallenge.objects.exists())
        self.assertEqual(len(mail.outbox),0)

    def test_link_login_and_csrf_required(self):
        self.assertEqual(self.client.get(self.url('email993')).status_code,302)
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.a)
        self.assertEqual(client.post(self.url('email993'),{'action':'send','email':EMAIL,'password':OLD}).status_code,403)
        self.assertEqual(Client(enforce_csrf_checks=True).post(self.url('recovery992'),{'action':'send','email':EMAIL}).status_code,403)

    def test_admin_excluded(self):
        self.seed(self.admin,'admin@example.com')
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url('email993')).status_code,404)
        self.client.logout()
        self.assertContains(self.request_reset('admin@example.com'),'If an eligible account')
        self.assertEqual(len(mail.outbox),0)

    def test_unverified_unknown_same_public_message(self):
        for email in ('unverified@example.com','unknown@example.com'):
            self.assertContains(self.request_reset(email),'If an eligible account')
        self.assertEqual(len(mail.outbox),0)

    def test_reset_and_invalidate_sessions(self):
        self.seed()
        old_session=Client(); old_session.force_login(self.a)
        self.assertContains(self.request_reset(),'If an eligible account')
        code=self.code()
        self.assertRedirects(self.reset(code),self.url('reset_done993'))
        self.a.refresh_from_db()
        self.assertTrue(self.a.check_password(NEW))
        self.assertFalse(self.a.check_password(OLD))
        self.assertEqual(old_session.get(self.url('settings')).status_code,302)
        self.assertContains(self.reset(code),'invalid or expired')

    def test_reset_bound_to_original_browser(self):
        self.seed(); self.request_reset(); code=self.code()
        other=Client(); self.request_reset(client=other)
        self.assertContains(self.reset(code,client=other),'invalid or expired')
        self.assertRedirects(self.reset(code),self.url('reset_done993'))

    def test_expired(self):
        self.seed(); self.request_reset(); code=self.code()
        RecoveryChallenge.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.assertContains(self.reset(code),'invalid or expired')

    def test_attempt_limit(self):
        self.seed(); self.request_reset(); code=self.code()
        wrong='00000000' if code!='00000000' else '11111111'
        for _ in range(5):
            self.assertContains(self.reset(wrong),'invalid or expired')
        self.assertContains(self.reset(code),'invalid or expired')
        self.assertTrue(RecoveryChallenge.objects.get().used)
        self.assertEqual(RecoveryChallenge.objects.get().attempts,5)

    def test_resend_cooldown_and_old_code_invalid(self):
        self.seed(); self.request_reset(); old=self.code()
        self.request_reset(); self.assertEqual(len(mail.outbox),1)
        RecoveryChallenge.objects.update(sent_at=timezone.now()-timedelta(seconds=61))
        with patch('accounts.recovery993.secrets.randbelow',return_value=(int(old)+1)%100_000_000):
            self.request_reset()
        self.assertEqual(len(mail.outbox),2)
        self.assertContains(self.reset(old),'invalid or expired')
        self.assertRedirects(self.reset(self.code()),self.url('reset_done993'))

    def test_hourly_and_daily_send_limits(self):
        self.seed(); self.request_reset()
        RecoveryChallenge.objects.update(sends=5,sent_at=timezone.now()-timedelta(seconds=61))
        self.request_reset(); self.assertEqual(len(mail.outbox),1)
        RecoveryChallenge.objects.update(sends=1)
        RecoveryRate.objects.filter(key='email_delivery').update(hits=60)
        self.request_reset(); self.assertEqual(len(mail.outbox),1)

    def test_duplicate_verified_address(self):
        self.seed(self.b)
        self.client.force_login(self.a); self.send_link(); code=self.code()
        self.assertContains(self.verify(code),'cannot be linked')
        self.assertFalse(VerifiedRecoveryEmail.objects.filter(user=self.a).exists())

    def test_password_change_invalidates_code(self):
        self.seed(); self.request_reset(); code=self.code()
        user=get_user_model().objects.get(pk=self.a.pk); user.set_password(NEW); user.save()
        self.assertContains(self.reset(code),'invalid or expired')

    def test_replacement_invalidates_old_reset(self):
        self.seed(); anonymous=Client(); self.request_reset(client=anonymous); old=self.code()
        self.client.force_login(self.a); self.send_link('replacement@example.com'); self.verify(self.code())
        self.assertContains(self.reset(old,client=anonymous),'invalid or expired')
        self.assertEqual(VerifiedRecoveryEmail.objects.get(user=self.a).email,'replacement@example.com')

    def test_password_validation(self):
        self.seed(); self.request_reset(); code=self.code()
        self.assertContains(self.reset(code,password='123'),'too short')
        self.assertRedirects(self.reset(code),self.url('reset_done993'))

    def test_delivery_failure_invalidates_challenge(self):
        self.seed()
        with patch('accounts.mail993.deliver',return_value=False):
            self.assertContains(self.request_reset(),'If an eligible account')
        self.assertTrue(RecoveryChallenge.objects.get().used)
        self.assertEqual(RecoveryChallenge.objects.get().digest,'')

    @override_settings(CINESTREAK_RECOVERY_ENABLED=False)
    def test_disabled_fail_closed(self):
        self.seed(); self.request_reset()
        self.assertEqual(len(mail.outbox),0)
        self.assertFalse(RecoveryChallenge.objects.exists())
        self.assertContains(self.client.get(self.url('recovery992')),'not available')

    def test_private_registration_still_closed(self):
        self.assertEqual(self.client.get(self.url('register')).status_code,403)


class Unread993Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model()
        cls.a=U.objects.create_user(username='unread_a')
        cls.b=U.objects.create_user(username='unread_b')
        cls.c=U.objects.create_user(username='unread_c')
        cls.pair=Friendship.objects.create(low=cls.a,high=cls.b,requester=cls.a,accepted=True)
        cls.msg=CinemaMessage.objects.create(friendship=cls.pair,sender=cls.b,body='hello')
        cls.own=CinemaMessage.objects.create(friendship=cls.pair,sender=cls.a,body='reply')

    def count(self):
        return self.client.get(reverse('accounts:unread993')).json()['count']

    def read(self):
        return reverse('accounts:read993',args=[self.pair.pk])

    def test_count_inbox_read_and_own_excluded(self):
        self.client.force_login(self.a)
        self.assertEqual(self.count(),1)
        self.assertContains(self.client.get(reverse('accounts:chat_inbox')),'1 unread')
        self.assertEqual(self.client.get(self.read()).status_code,405)
        self.assertEqual(self.count(),1)
        self.assertEqual(self.client.post(self.read(),{'ids':[self.msg.pk,self.own.pk],'live':'1'}).status_code,200)
        self.assertEqual(self.count(),0)
        self.own.refresh_from_db(); self.assertFalse(self.own.read)

    def test_outsider_and_blocked(self):
        self.client.force_login(self.c)
        self.assertEqual(self.count(),0)
        self.assertEqual(self.client.post(self.read(),{'ids':[self.msg.pk]}).status_code,404)
        UserBlock.objects.create(blocker=self.b,blocked=self.a)
        self.client.force_login(self.a)
        self.assertEqual(self.count(),0)
        self.assertEqual(self.client.post(self.read(),{'ids':[self.msg.pk]}).status_code,404)

    def test_csrf_and_invalid_ids(self):
        client=Client(enforce_csrf_checks=True); client.force_login(self.a)
        self.assertEqual(client.post(self.read(),{'ids':[self.msg.pk]}).status_code,403)
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.read(),{'ids':['invalid']}).status_code,400)
        self.assertEqual(self.count(),1)
