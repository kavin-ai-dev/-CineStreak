import re
from datetime import timedelta
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from .models import Profile, RecoveryRate, SignupChallenge, VerifiedRecoveryEmail

EMAIL = 'newfan@example.com'
PASSWORD = 'Cinema-Unique-8359!'


@override_settings(CINESTREAK_OPEN_REGISTRATION=True, CINESTREAK_REQUIRE_VERIFIED_SIGNUP=True,
                   CINESTREAK_SUPPORT_EMAIL='support@example.com', CINESTREAK_RECOVERY_ENABLED=True,
                   CINESTREAK_RECOVERY_TRANSPORT='django', EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class Signup995Tests(TestCase):
    def url(self):
        return reverse('accounts:register')

    def send(self, email=EMAIL, client=None):
        return (client or self.client).post(self.url(), {'action':'send','email':email})

    def code(self):
        return re.search(r'code is ([0-9]{8})',mail.outbox[-1].body).group(1)

    def create(self, code, client=None, **changes):
        data = {'action':'create','email':EMAIL,'code':code,'username':'new_cinema_fan',
                'password1':PASSWORD,'password2':PASSWORD,'agree':'on'}
        data.update(changes)
        return (client or self.client).post(self.url(),data)

    def test_verified_signup_and_recovery_link(self):
        self.send('NEWFAN@example.com')
        code = self.code()
        row = SignupChallenge.objects.get()
        self.assertNotEqual(row.digest,code)
        self.assertNotEqual(row.pk,EMAIL)
        self.assertFalse(get_user_model().objects.exists())
        self.assertRedirects(self.create(code),reverse('accounts:dashboard'),fetch_redirect_response=False)
        user = get_user_model().objects.get(username='new_cinema_fan')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff)
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(VerifiedRecoveryEmail.objects.get(user=user).email,EMAIL)
        row.refresh_from_db()
        self.assertTrue(row.used)
        self.assertEqual(row.digest,'')
        self.client.post(reverse('accounts:logout'))
        self.client.post(reverse('accounts:recovery992'), {'action':'send','email':EMAIL})
        self.assertEqual(len(mail.outbox),2)
        self.assertIn('password recovery',mail.outbox[-1].subject)

    def test_no_signup_without_code(self):
        self.create('12345678')
        self.assertFalse(get_user_model().objects.exists())

    def test_invalid_code_locks_after_five_attempts(self):
        self.send()
        correct = self.code()
        wrong = '00000000' if correct != '00000000' else '11111111'
        for _ in range(5):
            self.create(wrong)
        self.assertEqual(SignupChallenge.objects.get().attempts,5)
        self.assertTrue(SignupChallenge.objects.get().used)
        self.create(correct)
        self.assertFalse(get_user_model().objects.exists())

    def test_wrong_browser(self):
        self.send()
        self.create(self.code(),client=Client())
        self.assertFalse(get_user_model().objects.exists())
        self.assertEqual(SignupChallenge.objects.get().attempts,0)

    def test_expired_code(self):
        self.send()
        SignupChallenge.objects.update(expires_at=timezone.now()-timedelta(seconds=1))
        self.create(self.code())
        self.assertFalse(get_user_model().objects.exists())

    def test_wrong_address(self):
        self.send()
        self.create(self.code(),email='different@example.com')
        self.assertFalse(get_user_model().objects.exists())

    def test_terms_required(self):
        self.send()
        self.create(self.code(),agree='')
        self.assertFalse(get_user_model().objects.exists())
        self.assertFalse(SignupChallenge.objects.get().used)

    def test_replay_after_logout(self):
        self.send()
        code = self.code()
        self.create(code)
        self.client.post(reverse('accounts:logout'))
        self.create(code,username='second_fan')
        self.assertEqual(get_user_model().objects.count(),1)

    def test_send_cooldown_and_other_browser(self):
        self.send()
        self.send()
        self.send(client=Client())
        self.assertEqual(len(mail.outbox),1)
        self.assertEqual(SignupChallenge.objects.get().sends,1)

    def test_per_address_send_budget(self):
        self.send()
        for _ in range(3):
            SignupChallenge.objects.update(sent_at=timezone.now()-timedelta(minutes=2))
            self.send()
        self.assertEqual(len(mail.outbox),3)
        self.assertEqual(SignupChallenge.objects.get().sends,3)

    def test_daily_signup_budget(self):
        RecoveryRate.objects.create(key='signup_send',window_started=timezone.now(),hits=20)
        self.send()
        self.assertEqual(len(mail.outbox),0)
        self.assertFalse(SignupChallenge.objects.exists())

    def test_global_verify_budget(self):
        RecoveryRate.objects.create(key='signup_verify',window_started=timezone.now(),hits=120)
        self.assertEqual(self.create('12345678').status_code,429)
        self.assertFalse(get_user_model().objects.exists())

    def test_duplicate_verified_address_not_sent(self):
        user = get_user_model().objects.create_user(username='existing_fan',password=PASSWORD)
        VerifiedRecoveryEmail.objects.create(user=user,email=EMAIL)
        self.send()
        self.assertEqual(len(mail.outbox),0)
        self.assertFalse(SignupChallenge.objects.exists())

    def test_failed_delivery_invalidates_challenge(self):
        with patch('accounts.mail993.deliver',return_value=False):
            self.send()
        row = SignupChallenge.objects.get()
        self.assertTrue(row.used)
        self.assertEqual(row.digest,'')

    @override_settings(CINESTREAK_RECOVERY_ENABLED=False)
    def test_email_disabled_keeps_signup_closed(self):
        self.assertEqual(self.client.get(self.url()).status_code,403)
        self.assertEqual(self.send().status_code,403)
        self.assertNotContains(self.client.get(reverse('accounts:login')),self.url())

    @override_settings(CINESTREAK_OPEN_REGISTRATION=False)
    def test_closed_policy_blocks_direct_post(self):
        self.assertEqual(self.send().status_code,403)
        self.assertFalse(SignupChallenge.objects.exists())

    @override_settings(CINESTREAK_SUPPORT_EMAIL='')
    def test_missing_support_keeps_signup_closed(self):
        self.assertEqual(self.client.get(self.url()).status_code,403)

    def test_csrf(self):
        self.assertEqual(self.send(client=Client(enforce_csrf_checks=True)).status_code,403)

    def test_notice_and_policy_links(self):
        response = self.client.get(self.url())
        self.assertContains(response,reverse('accounts:privacy992'))
        self.assertContains(response,reverse('accounts:terms992'))
        self.assertIn('no-store',response['Cache-Control'])
        self.assertContains(self.client.get(reverse('accounts:privacy992')),'support@example.com')
