from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.http import HttpResponse
from django.test import SimpleTestCase
from . import local55, tmdb
from .recovery72 import mark_retry

class Recovery72Tests(SimpleTestCase):
    def test_transient_marker(self):
        response = mark_retry(HttpResponse(status=503), tmdb.TMDBError('Interrupted', status=503))
        self.assertEqual(response['X-CineStreak-Retry'], '1')

    def test_no_retry_for_auth_rate_limit_or_unknown(self):
        for code in (400, 401, 403, 404, 429, None):
            response = mark_retry(HttpResponse(status=503), tmdb.TMDBError('Failed', status=code))
            self.assertFalse(response.has_header('X-CineStreak-Retry'))
        self.assertFalse(mark_retry(HttpResponse(), None).has_header('X-CineStreak-Retry'))

    def test_public_recommendations_cache_only(self):
        with patch('library.local55.sys.argv', ['manage.py','runserver']):
            self.assertTrue(local55.enabled('movie/123/recommendations'))
            self.assertTrue(local55.enabled('tv/456/recommendations'))
            self.assertFalse(local55.enabled('account/123/recommendations'))
            self.assertFalse(local55.enabled('search/multi'))

    def test_recommendation_cache_roundtrip(self):
        with TemporaryDirectory() as directory, patch.dict('os.environ', {'CINESTREAK_LOCAL_DIR':directory}), patch('library.local55.sys.argv',['manage.py','runserver']):
            data={'results':[{'id':2}]}
            local55.save('test-key','movie/1/recommendations',data)
            self.assertEqual(local55.read('test-key','movie/1/recommendations'),(data,data))
