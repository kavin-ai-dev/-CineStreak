from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from .models import Friendship, CinemaMessage

class Chat70Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model()
        cls.a=U.objects.create_user(username='chat_a')
        cls.b=U.objects.create_user(username='chat_b')
        cls.c=U.objects.create_user(username='chat_c')
        cls.pair=Friendship.objects.create(low=cls.a,high=cls.b,requester=cls.a,accepted=True)
    def url(self):
        return reverse('accounts:chat_thread',args=[self.pair.pk])
    def test_login_required(self):
        self.assertEqual(self.client.get(self.url()).status_code,302)
    def test_send_and_read(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url(),{'body':'  Hello cinema  '}).status_code,302)
        self.assertEqual(CinemaMessage.objects.get().body,'Hello cinema')
        self.client.force_login(self.b)
        self.assertContains(self.client.get(self.url()),'Hello cinema')
    def test_outsider_cannot_read_or_send(self):
        self.client.force_login(self.c)
        self.assertEqual(self.client.get(self.url()).status_code,404)
        self.assertEqual(self.client.post(self.url(),{'body':'no'}).status_code,404)
        self.assertFalse(CinemaMessage.objects.exists())
    def test_pending_cannot_read_or_send(self):
        Friendship.objects.filter(pk=self.pair.pk).update(accepted=False)
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.url()).status_code,404)
        self.assertEqual(self.client.post(self.url(),{'body':'no'}).status_code,404)
    def test_invalid_message(self):
        self.client.force_login(self.a)
        for body in ('   ','x'*1001):
            self.assertEqual(self.client.post(self.url(),{'body':body}).status_code,400)
        self.assertFalse(CinemaMessage.objects.exists())
    def test_connection_removal_deletes_chat(self):
        CinemaMessage.objects.create(friendship=self.pair,sender=self.a,body='secret')
        Friendship.objects.filter(pk=self.pair.pk).delete()
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(self.url()).status_code,404)
        self.assertFalse(CinemaMessage.objects.exists())
    def test_html_is_escaped(self):
        CinemaMessage.objects.create(friendship=self.pair,sender=self.a,body='<script>alert(1)</script>')
        self.client.force_login(self.b)
        response=self.client.get(self.url())
        self.assertContains(response,'&lt;script&gt;alert(1)&lt;/script&gt;')
        self.assertNotContains(response,'<script>alert(1)</script>')
    def test_csrf(self):
        client=Client(enforce_csrf_checks=True);client.force_login(self.a)
        self.assertEqual(client.post(self.url(),{'body':'no'}).status_code,403)
    def test_inbox_lists_only_connections(self):
        self.client.force_login(self.a)
        response=self.client.get(reverse('accounts:chat_inbox'))
        self.assertContains(response,'@chat_b');self.assertNotContains(response,'@chat_c')
