from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from . import perf091

class Performance091Tests(TestCase):
    def test_pair_order(self):
        self.assertEqual(perf091.public_pair(lambda: 'movies', lambda: 'series'), ('movies','series'))

    def test_busy_worker_falls_back(self):
        self.assertTrue(perf091._lease.acquire(blocking=False))
        try:
            self.assertEqual(perf091.public_pair(lambda: 1, lambda: 2), (1,2))
        finally:
            perf091._lease.release()

    def test_failed_read_releases_worker(self):
        def fail(): raise ValueError('sample failure')
        with self.assertRaises(ValueError): perf091.public_pair(lambda: 1, fail)
        self.assertEqual(perf091.public_pair(lambda: 3, lambda: 4), (3,4))

    def test_timing_preserves_existing_header(self):
        response={'Server-Timing':'other;dur=2'}
        @perf091.timed
        def view(request): return response
        with patch('library.perf091.perf_counter', side_effect=[1.0, 1.125]):
            self.assertIs(view(SimpleNamespace()),response)
        self.assertEqual(response['Server-Timing'],'other;dur=2, cs_view;dur=125.0')

    def test_timing_does_not_expose_request(self):
        response={}
        @perf091.timed
        def view(request): return response
        view(SimpleNamespace(path='/secret', GET={'q':'private'}))
        self.assertRegex(response['Server-Timing'],r'^cs_view;dur=\d+\.\d$')
