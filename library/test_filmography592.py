from unittest.mock import patch
from django.core.cache import cache
from django.test import SimpleTestCase
from . import tmdb


class FilmographyRegressionTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @patch('library.tmdb.fetch', return_value={'name':'Example actor','combined_credits':{
        'cast':[{'id':12,'media_type':'movie','title':'Film','character':'Hero'},
                {'id':12,'media_type':'movie','title':'Film','character':'Hero'},
                {'id':12,'media_type':'movie','title':'Film','character':'Other role'},
                {'id':12,'media_type':'tv','name':'Series','character':'Lead'}],
        'crew':[{'id':12,'media_type':'movie','title':'Film','job':'Director'},
                {'id':12,'media_type':'movie','title':'Film','job':'Producer'}]}})
    def test_cold_cache_duplicate_roles_and_media_types(self, fetch):
        result=tmdb.person_details(8)
        self.assertEqual(len(result['movies']),1)
        self.assertEqual(result['movies'][0]['roles'],['Hero','Other role'])
        self.assertEqual(result['series'][0]['roles'],['Lead'])
        self.assertEqual(result['directed'][0]['roles'],['Director'])
        self.assertEqual(tmdb.preview('movie',12)['title'],'Film')
        self.assertEqual(tmdb.preview('tv',12)['title'],'Series')

    @patch('library.tmdb.fetch', return_value={'name':'Example actor','combined_credits':{
        'cast':[{'id':12,'media_type':'movie','title':'Film','character':'Hero'}], 'crew':[]}})
    def test_warm_preview_is_preserved(self, fetch):
        original={'title':'Complete cached title','cast':[{'id':8}]}
        cache.set('tmdb-preview:movie:12',original,60)
        result=tmdb.person_details(8)
        self.assertEqual(result['movies'][0]['roles'],['Hero'])
        self.assertEqual(tmdb.preview('movie',12),original)
