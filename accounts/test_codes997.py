from datetime import timedelta
from unittest.mock import patch, MagicMock
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from .models import OfflineRecoveryCodes, Profile, RecoveryRate, RecoveryChallenge
from .codes997 import verify_turnstile

PASSWORD = 'Cinema-Unique-8359!'
NEW = 'Other-Cinema-7123!'

@override_settings(CINESTREAK_OPEN_REGISTRATION=True, CINESTREAK_CODE_SIGNUP=True,
                   CINESTREAK_REQUIRE_VERIFIED_SIGNUP=True, CINESTREAK_RECOVERY_ENABLED=False,
                   CINESTREAK_SUPPORT_EMAIL='support@example.com', CINESTREAK_TURNSTILE_SITEKEY='site',
                   CINESTREAK_TURNSTILE_SECRET='secret', CINESTREAK_TURNSTILE_HOSTNAME='cinestreak.onrender.com')
class Offline997Tests(TestCase):
    def signup(self, **changes):
        data = {'username':'cinema_fan997','password1':PASSWORD,'password2':PASSWORD,
                'agree':'on','save_codes':'on','cf-turnstile-response':'token'}
        data.update(changes)
        with patch('accounts.codes997.verify_turnstile', return_value=True):
            return self.client.post(reverse('accounts:register'), data)

    def create(self):
        response = self.signup()
        return get_user_model().objects.get(username='cinema_fan997'), response.context['codes']

    def reset(self, code, username='cinema_fan997', client=None, **changes):
        data = {'username':username,'code':code,'new_password1':NEW,'new_password2':NEW}
        data.update(changes)
        return (client or self.client).post(reverse('accounts:reset_codes997'),data)

    def test_signup_no_email_and_hash_only(self):
        response = self.signup()
        self.assertEqual(response.status_code,200)
        user = get_user_model().objects.get()
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.email)
        self.assertFalse(user.is_staff)
        self.assertTrue(Profile.objects.filter(user=user).exists())
        codes = response.context['codes']
        self.assertEqual(len(set(codes)),5)
        self.assertEqual(len(OfflineRecoveryCodes.objects.get().digests),5)
        for code in codes:
            self.assertNotIn(code.replace('-',''),str(OfflineRecoveryCodes.objects.get().digests))
            self.assertNotIn(code,str(dict(self.client.session)))
        self.assertIn('no-store',response['Cache-Control'])

    def test_signup_requires_consent(self):
        self.signup(save_codes='')
        self.assertFalse(get_user_model().objects.exists())

    def test_signup_requires_valid_bot_check(self):
        with patch('accounts.codes997.verify_turnstile',return_value=False):
            response = self.client.post(reverse('accounts:register'),{'username':'fan'})
        self.assertEqual(response.status_code,400)
        self.assertFalse(get_user_model().objects.exists())

    @override_settings(CINESTREAK_OPEN_REGISTRATION=False)
    def test_closed(self):
        self.assertEqual(self.signup().status_code,403)

    @override_settings(CINESTREAK_TURNSTILE_SECRET='')
    def test_missing_key_closed(self):
        self.assertEqual(self.signup().status_code,403)

    def test_daily_limit(self):
        RecoveryRate.objects.create(key='offline_signup_create',window_started=timezone.now(),hits=20)
        self.assertEqual(self.signup().status_code,429)
        self.assertFalse(get_user_model().objects.exists())

    def test_csrf_required(self):
        response = Client(enforce_csrf_checks=True).post(reverse('accounts:register'),{})
        self.assertEqual(response.status_code,403)

    def test_reset_revokes_set_and_old_session(self):
        user,codes = self.create()
        old_client = self.client
        anonymous = Client()
        self.assertRedirects(self.reset(codes[0],client=anonymous),reverse('accounts:reset_done997'),fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertTrue(user.check_password(NEW))
        self.assertFalse(OfflineRecoveryCodes.objects.filter(user=user).exists())
        self.assertEqual(self.reset(codes[1],client=anonymous).status_code,400)
        self.assertNotIn('_auth_user_id',old_client.get(reverse('accounts:login')).wsgi_request.session)

    def test_invalid_code_keeps_password(self):
        user,codes = self.create()
        self.client.logout()
        self.assertEqual(self.reset('0'*32).status_code,400)
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))
        self.assertTrue(OfflineRecoveryCodes.objects.filter(user=user).exists())

    def test_invalid_password_does_not_consume_codes(self):
        user,codes = self.create()
        self.client.logout()
        self.assertEqual(self.reset(codes[0],new_password1='123',new_password2='123').status_code,400)
        self.assertTrue(OfflineRecoveryCodes.objects.filter(user=user).exists())

    def test_rotate_requires_current_password(self):
        user,codes = self.create()
        previous = OfflineRecoveryCodes.objects.get(user=user).digests
        self.assertEqual(self.client.post(reverse('accounts:codes997'),{'password':'wrong'}).status_code,400)
        self.assertEqual(OfflineRecoveryCodes.objects.get(user=user).digests,previous)
        result = self.client.post(reverse('accounts:codes997'),{'password':PASSWORD})
        self.assertEqual(len(result.context['codes']),5)
        self.assertNotEqual(OfflineRecoveryCodes.objects.get(user=user).digests,previous)
        self.client.logout()
        self.assertEqual(self.reset(codes[0]).status_code,400)

    def test_admin_excluded(self):
        user,codes = self.create()
        user.is_staff = True
        user.save(update_fields=['is_staff'])
        self.assertEqual(self.client.get(reverse('accounts:codes997')).status_code,404)
        self.client.logout()
        self.assertEqual(self.reset(codes[0]).status_code,400)

    def test_reset_rate_limit(self):
        RecoveryRate.objects.create(key='offline_reset_attempt',window_started=timezone.now(),hits=120)
        self.assertEqual(self.reset('0'*32).status_code,429)

    def test_turnstile_validates_hostname_and_action(self):
        with patch('accounts.codes997.urlopen') as open_url:
            reply = open_url.return_value.__enter__.return_value
            reply.read.return_value = b'{"success":true,"hostname":"cinestreak.onrender.com","action":"signup"}'
            self.assertTrue(verify_turnstile('token'))
            reply.read.return_value = b'{"success":true,"hostname":"other.example","action":"signup"}'
            self.assertFalse(verify_turnstile('token'))
            reply.read.return_value = b'{"success":true,"hostname":"cinestreak.onrender.com","action":"other"}'
            self.assertFalse(verify_turnstile('token'))
            open_url.side_effect = OSError('timeout')
            self.assertFalse(verify_turnstile('token'))

    def test_recovery_available_after_registration_closes(self):
        user,codes = self.create()
        self.client.logout()
        with override_settings(CINESTREAK_OPEN_REGISTRATION=False,CINESTREAK_CODE_SIGNUP=False):
            self.assertEqual(self.reset(codes[0]).status_code,302)
