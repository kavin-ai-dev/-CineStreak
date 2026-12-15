from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

class AppearanceTests(TestCase):
    def test_settings_requires_login_and_renders(self):
        url=reverse('accounts:settings');self.assertEqual(self.client.get(url).status_code,302)
        self.client.force_login(get_user_model().objects.create_user(username='appearance'))
        r=self.client.get(url);self.assertContains(r,'Colour theme');self.assertContains(r,'value="light"');self.assertContains(r,'Reduce decorative motion')
    def test_auth_art_nonblocking_markup(self):
        for name in ('login','register'):
            r=self.client.get(reverse('accounts:'+name));self.assertContains(r,'data-auth-art');self.assertContains(r,reverse('library:home_art'))
