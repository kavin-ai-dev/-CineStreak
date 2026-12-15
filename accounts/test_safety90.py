from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from .models import Friendship, SocialPrivacy, ProfileShowcase, CinemaPost, UserBlock, CinemaMessage
from .safety90 import blocked_ids
from .social import friend_ids
from .community56 import visible_posts

class Safety90Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        U=get_user_model()
        cls.a=U.objects.create_user(username='safety_a')
        cls.b=U.objects.create_user(username='safety_b')
        cls.c=U.objects.create_user(username='safety_c')
        cls.pair=Friendship.objects.create(low=cls.a,high=cls.b,requester=cls.a,accepted=True)
        SocialPrivacy.objects.create(user=cls.b,discoverable=True,share_identity=True)
        ProfileShowcase.objects.create(user=cls.b,avatar=b'photo')
        cls.post=CinemaPost.objects.create(author=cls.b,body='A shared post',friends_only=True)
    def setUp(self): self.client.force_login(self.a)
    def block(self):
        return self.client.post(reverse('accounts:block_action',args=[self.b.pk]),{'action':'block'})
    def test_block_symmetric(self):
        self.assertEqual(self.block().status_code,302)
        self.assertIn(self.b.pk,blocked_ids(self.a)); self.assertIn(self.a.pk,blocked_ids(self.b))
        self.assertNotIn(self.b.pk,friend_ids(self.a)); self.assertNotIn(self.a.pk,friend_ids(self.b))
    def test_block_requires_post(self):
        self.assertEqual(self.client.get(reverse('accounts:block_action',args=[self.b.pk])).status_code,405)
    def test_block_requires_csrf(self):
        c=Client(enforce_csrf_checks=True); c.force_login(self.a)
        self.assertEqual(c.post(reverse('accounts:block_action',args=[self.b.pk]),{'action':'block'}).status_code,403)
    def test_block_hides_directory_and_avatar(self):
        self.block()
        self.assertNotContains(self.client.get(reverse('accounts:people'),{'mode':'all'}),'safety_b')
        self.assertEqual(self.client.get(reverse('accounts:directory_avatar',args=[self.b.pk])).status_code,404)
    def test_block_hides_member_and_requests(self):
        self.block()
        self.assertEqual(self.client.get(reverse('accounts:member',args=[self.b.pk])).status_code,404)
        self.client.force_login(self.b)
        self.assertEqual(self.client.post(reverse('accounts:relationship',args=[self.a.pk]),{'action':'request'}).status_code,404)
    def test_block_preserves_but_denies_chat(self):
        CinemaMessage.objects.create(friendship=self.pair,sender=self.b,body='history')
        self.block(); url=reverse('accounts:chat_thread',args=[self.pair.pk])
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertEqual(self.client.post(url,{'body':'no'}).status_code,404)
        self.assertEqual(CinemaMessage.objects.count(),1)
        self.assertEqual(self.client.get(reverse('accounts:watch_plans',args=[self.pair.pk])).status_code,404)
    def test_block_hides_posts(self):
        self.block(); self.assertFalse(visible_posts(self.a).filter(pk=self.post.pk).exists())
        self.assertEqual(self.client.get(reverse('accounts:discussion',args=[self.post.pk])).status_code,404)
    def test_unblock_only_own(self):
        self.block(); UserBlock.objects.create(blocker=self.b,blocked=self.a)
        self.client.post(reverse('accounts:block_action',args=[self.b.pk]),{'action':'unblock'})
        self.assertIn(self.b.pk,blocked_ids(self.a)); self.assertEqual(UserBlock.objects.count(),1)
    def test_hidden_post_not_visible_even_to_author(self):
        CinemaPost.objects.filter(pk=self.post.pk).update(moderation_hidden=True)
        self.assertFalse(visible_posts(self.a).filter(pk=self.post.pk).exists())
        self.assertFalse(visible_posts(self.b).filter(pk=self.post.pk).exists())
    @override_settings(CINESTREAK_OPEN_REGISTRATION=False)
    def test_closed_registration(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('accounts:register')).status_code,403)
        self.assertEqual(self.client.post(reverse('accounts:register'),{}).status_code,403)
