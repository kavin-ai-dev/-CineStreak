from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Profile


class AccountTests(TestCase):
    password = 'Cinema!long-test-7392'

    def register(self, username='cinefan'):
        return self.client.post(reverse('accounts:register'), {
            'username': username, 'password1': self.password, 'password2': self.password,
        })

    def test_registration_creates_private_profile(self):
        self.assertRedirects(self.register(), reverse('accounts:dashboard'))
        user = get_user_model().objects.get(username='cinefan')
        self.assertTrue(user.check_password(self.password))
        self.assertNotEqual(user.password, self.password)
        self.assertTrue(Profile.objects.filter(user=user).exists())

    def test_anonymous_dashboard_and_edit_require_login(self):
        for name in ['dashboard', 'edit']:
            response = self.client.get(reverse('accounts:' + name))
            self.assertRedirects(response, reverse('accounts:login') + '?next=' + reverse('accounts:' + name))

    def test_invalid_registration(self):
        response = self.client.post(reverse('accounts:register'), {'username':'wrong', 'password1':'a', 'password2':'b'})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username='wrong').exists())

    def test_duplicate_username(self):
        self.register()
        self.client.post(reverse('accounts:logout'))
        self.assertEqual(self.register().status_code, 200)
        self.assertEqual(get_user_model().objects.filter(username='cinefan').count(), 1)

    def test_edit_and_isolation(self):
        self.register()
        other = get_user_model().objects.create_user(username='other', password=self.password)
        Profile.objects.create(user=other, display_name='Other private name')
        response = self.client.post(reverse('accounts:edit'), {'display_name':'Film Fan', 'bio':'Hello', 'favorite_genres':'Sci-fi', 'favorite_titles':'Dark', 'user':other.pk})
        self.assertRedirects(response, reverse('accounts:dashboard'))
        self.assertEqual(Profile.objects.get(user__username='cinefan').display_name, 'Film Fan')
        self.assertEqual(Profile.objects.get(user=other).display_name, 'Other private name')
        self.assertNotContains(self.client.get(reverse('accounts:dashboard')), 'Other private name')

    def test_logout_requires_post_and_login_works(self):
        self.register()
        self.assertEqual(self.client.get(reverse('accounts:logout')).status_code, 405)
        self.assertRedirects(self.client.post(reverse('accounts:logout')), reverse('accounts:login'))
        self.assertRedirects(self.client.post(reverse('accounts:login'), {'username':'cinefan', 'password':self.password}), reverse('accounts:dashboard'))

    def test_home_has_account_link(self):
        self.assertContains(self.client.get('/'), reverse('accounts:register'))
