from django.test import SimpleTestCase
from django.urls import reverse
from django.contrib.staticfiles import finders
from PIL import Image

class PWA96Tests(SimpleTestCase):
    def test_manifest(self):
        response = self.client.get(reverse('core:pwa_manifest'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/manifest+json')
        data = response.json()
        self.assertEqual(data['display'], 'standalone')
        self.assertEqual(data['scope'], '/')
        self.assertEqual(data['start_url'], reverse('core:home'))
        self.assertEqual({i['sizes'] for i in data['icons']}, {'192x192','512x512'})
    def test_icons(self):
        for name, size in [('icon-192.png',192),('icon-512.png',512),('maskable-512.png',512)]:
            with Image.open(finders.find('core/pwa/'+name)) as image:
                self.assertEqual(image.size,(size,size))
    def test_worker(self):
        response = self.client.get(reverse('core:pwa_worker'))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response['Service-Worker-Allowed'],'/')
        self.assertIn('no-cache', response['Cache-Control'])
        self.assertContains(response,"request.method !== 'GET'")
        self.assertNotContains(response,'caches.open(')
    def test_public_install_page(self):
        response = self.client.get(reverse('core:pwa_install'))
        self.assertContains(response,'Add to Home Screen')
        self.assertContains(response,'manifest.webmanifest')
    def test_read_only_routes(self):
        for name in ('core:pwa_worker','core:pwa_manifest','core:pwa_install'):
            self.assertEqual(self.client.post(reverse(name)).status_code,405)
