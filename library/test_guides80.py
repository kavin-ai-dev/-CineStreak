from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from .guide_data80 import GUIDES, BY_SLUG, ordered_films, progress
from .models import Entry

class GuideOrderTests(SimpleTestCase):
    def test_unique_and_complete(self):
        self.assertEqual([len(g['films']) for g in GUIDES],[23,9,11,3])
        for g in GUIDES:
            release = ordered_films(g,'release')
            story = ordered_films(g,'story')
            self.assertEqual(len(set(release)),len(release))
            self.assertCountEqual(release,story)
            self.assertEqual([f[2] for f in release],sorted(f[2] for f in release))
    def test_story_starts(self):
        self.assertEqual(ordered_films(BY_SLUG['infinity-saga'],'story')[0][0],1771)
        self.assertEqual(ordered_films(BY_SLUG['skywalker'],'story')[0][0],1893)
        self.assertEqual(ordered_films(BY_SLUG['wizarding'],'story')[0][0],259316)
    def test_progress_and_next(self):
        films=ordered_films(BY_SLUG['lcu'],'release')
        result=progress(films,{587030,949229,99999})
        self.assertEqual((result['completed'],result['percent'],result['next_title']['tmdb_id']),(2,67,743563))
        self.assertIsNone(progress(films,{f[0] for f in films})['next_title'])

class GuidePageTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='guide80')
        self.client.force_login(self.user)
    def test_index_and_search(self):
        url=reverse('library:guides')
        self.assertContains(self.client.get(url),'Every universe has a beginning.')
        response=self.client.get(url,{'q':'Kaithi'})
        self.assertEqual([g['slug'] for g in response.context['guides']],['lcu'])
    def test_story_and_invalid_mode(self):
        url=reverse('library:guide_detail',args=['skywalker'])
        self.assertEqual(self.client.get(url,{'order':'story'}).context['rows'][0]['tmdb_id'],1893)
        self.assertEqual(self.client.get(url,{'order':'bad'}).context['rows'][0]['tmdb_id'],11)
    def test_progress_is_private_and_movie_only(self):
        other=get_user_model().objects.create_user(username='other80')
        Entry.objects.create(user=other,kind='movie',tmdb_id=743563,title='Vikram',status='watched')
        Entry.objects.create(user=self.user,kind='tv',tmdb_id=743563,title='Other title',status='watched')
        Entry.objects.create(user=self.user,kind='movie',tmdb_id=587030,title='Kaithi',status='watched')
        Entry.objects.create(user=self.user,kind='movie',tmdb_id=949229,title='Leo',status='planned')
        url=reverse('library:guide_detail',args=['lcu'])
        response=self.client.get(url)
        self.assertEqual(response.context['completed'],1)
        self.assertEqual(response.context['next_title']['tmdb_id'],743563)
        self.assertIn('no-store',response['Cache-Control'])
    def test_get_does_not_write(self):
        self.client.get(reverse('library:guide_detail',args=['lcu']))
        self.assertFalse(Entry.objects.exists())
    def test_login_required_and_unknown_slug(self):
        self.assertEqual(self.client.get(reverse('library:guide_detail',args=['no-such-guide'])).status_code,404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('library:guides')).status_code,302)
