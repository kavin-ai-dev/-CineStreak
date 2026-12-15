from django.test import SimpleTestCase
from django.urls import reverse
from django.contrib.staticfiles import finders


class Navigation961Tests(SimpleTestCase):
    def test_home_navigation(self):
        response = self.client.get(reverse('core:home'))
        self.assertContains(response, 'data-cs961-back')
        self.assertContains(response, 'data-cs961-forward')
        self.assertContains(response, 'App navigation')

    def test_install_navigation(self):
        response = self.client.get(reverse('core:pwa_install'))
        self.assertContains(response, 'data-cs961-back')
        self.assertContains(response, 'navigation961.js')
        self.assertContains(response, 'navigation961.css')

    def test_static_assets(self):
        for name in ('navigation961.js', 'navigation961.css'):
            self.assertTrue(finders.find('core/pwa/' + name))
