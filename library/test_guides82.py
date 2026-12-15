from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from .guide_data82 import GUIDES
from .watchorder81_data import BY_SLUG, curated_for, curated_order, curated_by_metadata
from .guides80 import category_matches, local_suggestions

class ExpandedGuideLogicTests(SimpleTestCase):
    def test_catalogue_integrity(self):
        self.assertEqual(len({g['slug'] for g in GUIDES}),len(GUIDES))
        for g in GUIDES:
            self.assertTrue(g['release'])
            if g['story']:
                self.assertCountEqual([r['title'] for r in g['story']],[r['title'] for r in g['release']])
    def test_vikings(self):
        g=BY_SLUG['vikings']
        self.assertEqual([r['tmdb_id'] for r in curated_order(g,'story')[1]],[44217,116135])
        self.assertEqual(curated_for('tv',116135)['slug'],'vikings')
        self.assertEqual(curated_order(g,'release')[1],curated_order(g,'story')[1])
    def test_director_not_automatic(self):
        self.assertIsNone(curated_for('movie',157336))
        self.assertTrue(category_matches(BY_SLUG['nolan'],'directors'))
        self.assertFalse(category_matches(BY_SLUG['nolan'],'movies'))
    def test_single_letter(self):
        self.assertTrue(any('Leo' in r['title'] for r in local_suggestions('L','movies')))
        self.assertTrue(any('Vikings' in r['title'] for r in local_suggestions('Vik','series')))
    def test_metadata_fallback_exact_year(self):
        self.assertEqual(curated_by_metadata("movie",{"title":"Avengers: Doomsday","release_date":"2026-12-18"})["slug"],"mcu-feature-films")
        self.assertIsNone(curated_by_metadata("movie",{"title":"Avengers: Doomsday","release_date":"2000-01-01"}))
    def test_scope_and_continuity(self):
        self.assertIsNone(BY_SLUG['x-men']['story'])
        self.assertTrue(set(r['tmdb_id'] for r in BY_SLUG['dceu']['release']).isdisjoint(r['tmdb_id'] for r in BY_SLUG['dcu']['release']))

class ExpandedGuidePageTests(TestCase):
    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user(username='guides82'))
    @patch('library.tmdb.search')
    def test_local_autocomplete_without_api(self,search):
        response=self.client.get(reverse('library:guide_suggestions'),{'q':'V','category':'series'})
        self.assertEqual(response.status_code,200)
        self.assertTrue(response.json()['results']);search.assert_not_called()
    @patch('library.tmdb.search')
    def test_remote_suggestions_filter(self,search):
        search.return_value=[dict(kind='movie',tmdb_id=123,title='Test film'),dict(kind='tv',tmdb_id=456,title='Test series')]
        response=self.client.get(reverse('library:guide_suggestions'),{'q':'T','category':'series','remote':'1'})
        self.assertTrue(any(r['title']=='Test series' for r in response.json()['results']))
        self.assertFalse(any(r['title']=='Test film' for r in response.json()['results']))
    def test_series_category(self):
        response=self.client.get(reverse('library:guides'),{'category':'series'})
        self.assertContains(response,'Vikings &amp; Vikings: Valhalla');self.assertFalse(response.context['guides'])
    def test_missing_id_has_search_link(self):
        response=self.client.get(reverse('library:watch_curated',args=['mcu-feature-films']))
        self.assertContains(response,'Find exact title in catalogue');self.assertContains(response,'Avengers: Doomsday')
    def test_vikings_redirect(self):
        self.assertRedirects(self.client.get(reverse('library:watch_order',args=['tv',116135])),reverse('library:watch_curated',args=['vikings']),fetch_redirect_response=False)
