from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from library.models import Entry, EpisodeLog
from .models import Profile
from .watching92 import selected_entry, watching_rows

class Watching92Tests(TestCase):
    def setUp(self):
        User=get_user_model();self.user=User.objects.create_user(username='watching92');self.other=User.objects.create_user(username='other92')
        self.client.force_login(self.user)
        self.a=Entry.objects.create(user=self.user,kind='tv',tmdb_id=12,title='My first series',status='watching')
        self.b=Entry.objects.create(user=self.user,kind='tv',tmdb_id=13,title='My second series',status='watching')
        self.c=Entry.objects.create(user=self.other,kind='tv',tmdb_id=14,title='Private other series',status='watching')
    @patch('library.tmdb.preview',return_value={'seasons':[{'season_number':1,'episode_count':10}]})
    def test_owner_progress_and_multiple_titles(self,preview):
        EpisodeLog.objects.create(entry=self.a,season=1,episode=2);EpisodeLog.objects.create(entry=self.a,season=1,episode=4)
        rows=watching_rows(self.user);self.assertEqual({r['entry'].pk for r in rows},{self.a.pk,self.b.pk})
        row=next(r for r in rows if r['entry'].pk==self.a.pk);self.assertEqual(row['percent'],20);self.assertEqual(row['last']['episode'],4)
        response=self.client.get(reverse('accounts:dashboard'));self.assertContains(response,'My first series');self.assertContains(response,'My second series');self.assertNotContains(response,'Private other series')
    def test_selection_and_fallback(self):
        url=reverse('accounts:choose_art92');self.assertEqual(self.client.post(url,{'entry':self.a.pk}).status_code,302)
        self.assertEqual(selected_entry(self.user).pk,self.a.pk)
        self.a.status='watched';self.a.save();self.assertEqual(selected_entry(self.user).pk,self.b.pk)
        self.client.post(url,{'entry':'auto'});self.assertIsNone(Profile.objects.get(user=self.user).art_entry_id)
    def test_other_user_selection_rejected(self):
        self.assertEqual(self.client.post(reverse('accounts:choose_art92'),{'entry':self.c.pk}).status_code,404)
    def test_post_and_csrf_required(self):
        url=reverse('accounts:choose_art92');self.assertEqual(self.client.get(url).status_code,405)
        client=Client(enforce_csrf_checks=True);client.force_login(self.user);self.assertEqual(client.post(url,{'entry':self.a.pk}).status_code,403)
