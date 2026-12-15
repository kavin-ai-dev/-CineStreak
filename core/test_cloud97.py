from django.test import SimpleTestCase, TestCase, override_settings
from django.core.cache import cache
from django.urls import reverse
from config.neon97 import database_config
from library import rank93
from library.models import CloudRankSnapshot

class CloudConfig97Tests(SimpleTestCase):
    def test_tls_and_encoded_credentials(self):
        db = database_config('postgresql://u:p%40ss@ep-demo.neon.tech/db?sslmode=require&channel_binding=require')
        self.assertEqual(db['PASSWORD'],'p@ss')
        self.assertEqual(db['OPTIONS']['sslmode'],'verify-full')
        self.assertEqual(db['OPTIONS']['channel_binding'],'require')
    def test_reject_unsafe_url(self):
        for url in ('sqlite:///db','postgresql://u:p@localhost/db','postgresql://u:p@ep-demo.neon.tech/db?sslmode=disable','postgresql://u:p@ep-demo.neon.tech/db?options=bad'):
            with self.assertRaises(ValueError): database_config(url)
    def test_health(self):
        response = self.client.get(reverse('health97'))
        self.assertEqual(response.content,b'ok')
        self.assertEqual(response['Cache-Control'],'no-store')
    @override_settings(CINESTREAK_OPEN_REGISTRATION=False)
    def test_registration_closed(self):
        self.assertEqual(self.client.get(reverse('accounts:register')).status_code,403)

@override_settings(CINESTREAK_DATABASE_RANKINGS=True)
class CloudRank97Tests(TestCase):
    def setUp(self): cache.clear(); self.addCleanup(cache.clear)
    def test_database_persistence_and_format_isolation(self):
        self.assertIsNone(rank93.snapshot('tv'))
        rank93.save_snapshot({'kind':'tv','assembled':'2026-12-15T00:00:00Z','rows':[{'tmdb_id':1,'rank':1}]})
        self.assertEqual(CloudRankSnapshot.objects.count(),1)
        self.assertEqual(rank93.positions('tv'),{1:1})
        cache.clear()
        self.assertEqual(rank93.positions('tv'),{1:1})
        self.assertEqual(rank93.positions('movie'),{})
        rank93.save_snapshot({'kind':'tv','assembled':'2026-12-15T01:00:00Z','rows':[{'tmdb_id':2,'rank':1}]})
        self.assertEqual(rank93.positions('tv'),{2:1})
