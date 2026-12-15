from unittest.mock import patch
from django.test import SimpleTestCase
from .tmdb import person_details

class PersonPortraitTests(SimpleTestCase):
    @patch('library.tmdb.fetch',return_value={'name':'Selected actor','profile_path':'/selected.jpg','combined_credits':{'cast':[{'id':99,'media_type':'movie','title':'Another film','backdrop_path':'/unrelated.jpg'}]}})
    def test_person_not_latest_movie(self,fetch):
        self.assertEqual(person_details(1)['backdrop'],'https://image.tmdb.org/t/p/h632/selected.jpg')
    @patch('library.tmdb.fetch',return_value={'name':'Selected actor','combined_credits':{'cast':[{'id':99,'media_type':'movie','title':'Another film','backdrop_path':'/unrelated.jpg'}]}})
    def test_no_portrait_does_not_use_other_actor(self,fetch):
        self.assertEqual(person_details(1)['backdrop'],'')
