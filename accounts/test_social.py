from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from library.models import Entry
from .models import Friendship, SocialNotice, SocialPrivacy
from .social import friend_ids, shared_entries

class CinemaSocialTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model()
        cls.a=U.objects.create_user(username='alice')
        cls.b=U.objects.create_user(username='bob')
        cls.c=U.objects.create_user(username='charlie')
        Entry.objects.create(user=cls.b,kind='tv',tmdb_id=42,title='Shared show',status='watching')
        Entry.objects.create(user=cls.b,kind='movie',tmdb_id=43,title='Private watchlist',status='planned')
    def action(self,actor,other,action):
        self.client.force_login(actor)
        return self.client.post(reverse('accounts:relationship',args=[other.pk]),{'action':action})
    def connect(self):
        self.action(self.a,self.b,'request')
        self.action(self.b,self.a,'accept')
    def test_search(self):
        self.client.force_login(self.a)
        r=self.client.get(reverse('accounts:circle'),{'q':'bob'})
        self.assertContains(r,'@bob')
        self.assertNotContains(r,'@charlie')
    def test_duplicate_and_reverse_request(self):
        self.action(self.a,self.b,'request');self.action(self.a,self.b,'request');self.action(self.b,self.a,'request')
        self.assertEqual(Friendship.objects.count(),1)
        self.assertEqual(SocialNotice.objects.count(),1)
        self.assertFalse(Friendship.objects.get().accepted)
    def test_only_recipient_accepts(self):
        self.action(self.a,self.b,'request')
        self.assertEqual(self.action(self.a,self.b,'accept').status_code,400)
        self.assertEqual(self.action(self.c,self.b,'accept').status_code,400)
        self.assertEqual(self.action(self.b,self.a,'accept').status_code,302)
        self.assertEqual(friend_ids(self.a),[self.b.pk])
        self.assertEqual(SocialNotice.objects.count(),2)
        self.assertEqual(self.action(self.b,self.a,'accept').status_code,400)
    def test_self_and_invalid_action(self):
        self.assertEqual(self.action(self.a,self.a,'request').status_code,404)
        self.assertEqual(self.action(self.a,self.b,'invalid').status_code,400)
        self.assertFalse(Friendship.objects.exists())
    def test_private_default_and_opt_in(self):
        self.connect()
        self.assertFalse(shared_entries(self.a,'tv',42).exists())
        SocialPrivacy.objects.create(user=self.b,share_viewing=True)
        self.assertTrue(shared_entries(self.a,'tv',42).exists())
        self.assertFalse(shared_entries(self.c,'tv',42).exists())
        self.assertFalse(shared_entries(self.a,'movie',43).exists())
        self.client.force_login(self.b)
        self.client.post(reverse('accounts:social_privacy'),{})
        self.assertFalse(shared_entries(self.a,'tv',42).exists())
    def test_pending_request_not_access(self):
        self.action(self.a,self.b,'request')
        SocialPrivacy.objects.create(user=self.b,share_viewing=True)
        self.assertFalse(shared_entries(self.a,'tv',42).exists())
        self.assertEqual(self.client.get(reverse('accounts:member',args=[self.b.pk])).status_code,404)
    def test_member_privacy_and_removal(self):
        self.connect();self.client.force_login(self.a)
        url=reverse('accounts:member',args=[self.b.pk])
        self.assertNotContains(self.client.get(url),'Shared show')
        SocialPrivacy.objects.create(user=self.b,share_viewing=True)
        r=self.client.get(url);self.assertContains(r,'Shared show');self.assertNotContains(r,'Private watchlist')
        self.action(self.a,self.b,'remove')
        self.assertEqual(self.client.get(url).status_code,404)
    def test_inbox_isolation(self):
        self.connect();self.client.force_login(self.c)
        r=self.client.get(reverse('accounts:inbox'));self.assertEqual(r.context['unread'],0)
        self.client.post(reverse('accounts:read_inbox'));self.assertEqual(SocialNotice.objects.filter(read=False).count(),2)
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('accounts:inbox')).context['unread'],1)
        self.client.post(reverse('accounts:read_inbox'))
        self.assertEqual(SocialNotice.objects.filter(recipient=self.b,read=False).count(),1)
    def test_post_and_login_csrf(self):
        url=reverse('accounts:relationship',args=[self.b.pk])
        self.assertEqual(self.client.post(url,{'action':'request'}).status_code,302)
        self.client.force_login(self.a);self.assertEqual(self.client.get(url).status_code,405)
        c=Client(enforce_csrf_checks=True);c.force_login(self.a)
        self.assertEqual(c.post(url,{'action':'request'}).status_code,403)
        self.assertFalse(Friendship.objects.exists())
