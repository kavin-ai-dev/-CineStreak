from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

class SettingsMenuTests(TestCase):
    def test_signed_in_menu_on_settings_and_home(self):
        self.client.force_login(get_user_model().objects.create_user(username='menu_test'))
        for url in (reverse('accounts:settings'), '/'):
            response = self.client.get(url)
            self.assertContains(response, '<details class="cs-settings-menu">')
            self.assertContains(response, 'Appearance &amp; preferences')
    def test_logged_out_home_has_no_settings_menu(self):
        self.assertNotContains(self.client.get('/'), '<details class="cs-settings-menu">')
