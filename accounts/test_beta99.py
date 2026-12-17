from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(CINESTREAK_OPEN_REGISTRATION=False)
class PrivateBeta99Tests(TestCase):
    def test_home_signin_without_signup(self):
        page = self.client.get(reverse('core:home'))
        self.assertContains(page, reverse('accounts:login'))
        self.assertNotContains(page, reverse('accounts:register'))

    def test_login_without_signup(self):
        page = self.client.get(reverse('accounts:login'))
        self.assertContains(page, 'Private beta')
        self.assertNotContains(page, reverse('accounts:register'))

    def test_closed_registration_get_and_post(self):
        url = reverse('accounts:register')
        for method in (self.client.get, self.client.post):
            response = method(url)
            self.assertContains(response, 'Registration is closed', status_code=403)
            self.assertContains(response, reverse('accounts:login'), status_code=403)
            self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_regular_user_logout_and_relogin(self):
        user = get_user_model().objects.create_user(username='beta99fan', password='Cinema!beta99-long-791')
        self.assertFalse(user.is_staff)
        login_url = reverse('accounts:login')
        dashboard = reverse('accounts:dashboard')
        logout = reverse('accounts:logout')
        credentials = {'username': user.username, 'password': 'Cinema!beta99-long-791'}
        self.assertRedirects(self.client.post(login_url, credentials), dashboard, fetch_redirect_response=False)
        self.assertEqual(self.client.get(logout).status_code, 405)
        self.assertRedirects(self.client.post(logout), login_url)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertRedirects(self.client.post(login_url, credentials), dashboard, fetch_redirect_response=False)

    @override_settings(CINESTREAK_OPEN_REGISTRATION=True)
    def test_open_policy_restores_signup_links(self):
        for name in ('core:home', 'accounts:login'):
            self.assertContains(self.client.get(reverse(name)), reverse('accounts:register'))
        self.assertEqual(self.client.get(reverse('accounts:register')).status_code, 200)
