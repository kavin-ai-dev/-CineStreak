from io import BytesIO
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from library.models import Entry
from .models import Friendship, SocialPrivacy, ProfileShowcase, CinemaPost, PostLike, PostComment, PostReport

class Community56Tests(TestCase):
    def setUp(self):
        U=get_user_model(); self.a=U.objects.create_user(username='alice56'); self.b=U.objects.create_user(username='bob56'); self.c=U.objects.create_user(username='carol56')
        Friendship.objects.create(low=self.a,high=self.b,requester=self.a,accepted=True)
        self.entry=Entry.objects.create(user=self.a,kind='movie',tmdb_id=13,title='Favourite film',status='planned')
        self.client.force_login(self.a)
    def action(self,p,**data): return self.client.post(reverse('accounts:post_action',args=[p.pk]),data)
    def test_private_post_and_friend_share(self):
        self.client.post(reverse('accounts:community'),{'body':'private story','title':self.entry.pk})
        p=CinemaPost.objects.get(author=self.a); self.assertFalse(p.friends_only)
        url=reverse('accounts:discussion',args=[p.pk]); self.client.force_login(self.b); self.assertEqual(self.client.get(url).status_code,404)
        p.friends_only=True;p.save();self.assertContains(self.client.get(url),'private story')
        self.client.force_login(self.c); self.assertEqual(self.client.get(url).status_code,404)
    def test_unfriend_revokes_access(self):
        p=CinemaPost.objects.create(author=self.a,body='Shared',friends_only=True)
        self.client.force_login(self.b);self.assertEqual(self.client.get(reverse('accounts:discussion',args=[p.pk])).status_code,200)
        Friendship.objects.all().delete();self.assertEqual(self.action(p,action='like').status_code,404)
    def test_foreign_title_rejected(self):
        e=Entry.objects.create(user=self.b,kind='tv',tmdb_id=23,title='Other title')
        self.client.post(reverse('accounts:community'),{'body':'test','title':e.pk});self.assertFalse(CinemaPost.objects.exists())
        self.client.post(reverse('accounts:showcase'),{'favorites':[e.pk]});self.assertFalse(ProfileShowcase.objects.get(user=self.a).favorites.exists())
    def test_favorites_limit(self):
        ids=[Entry.objects.create(user=self.a,kind='movie',tmdb_id=100+i,title=str(i)).pk for i in range(5)]
        self.client.post(reverse('accounts:showcase'),{'favorites':ids});self.assertFalse(ProfileShowcase.objects.get(user=self.a).favorites.exists())
        self.client.post(reverse('accounts:showcase'),{'favorites':ids[:4]});self.assertEqual(ProfileShowcase.objects.get(user=self.a).favorites.count(),4)
    def test_avatar_reencoded_and_private(self):
        raw=BytesIO();Image.new('RGB',(100,80),'blue').save(raw,format='PNG')
        self.client.post(reverse('accounts:showcase'),{'avatar':SimpleUploadedFile('test.png',raw.getvalue(),content_type='image/png')})
        url=reverse('accounts:avatar56',args=[self.a.pk]);r=self.client.get(url);self.assertEqual(r.status_code,200);self.assertEqual(Image.open(BytesIO(r.content)).size,(384,384))
        self.client.force_login(self.b);self.assertEqual(self.client.get(url).status_code,404)
        SocialPrivacy.objects.create(user=self.a,share_identity=True);self.assertEqual(self.client.get(url).status_code,200)
        self.client.force_login(self.c);self.assertEqual(self.client.get(url).status_code,404)
    def test_invalid_avatar(self):
        self.client.post(reverse('accounts:showcase'),{'avatar':SimpleUploadedFile('x.png',b'not an image')});self.assertFalse(ProfileShowcase.objects.get(user=self.a).avatar)
    def test_watchlist_explicit_opt_in(self):
        url=reverse('accounts:member',args=[self.a.pk]);self.client.force_login(self.b);self.assertNotContains(self.client.get(url),'Favourite film')
        ProfileShowcase.objects.create(user=self.a,share_watchlist=True);self.assertContains(self.client.get(url),'Favourite film')
    def test_likes_unique_and_non_owner_delete_denied(self):
        p=CinemaPost.objects.create(author=self.a,body='Shared',friends_only=True);self.client.force_login(self.b)
        self.action(p,action='like');self.action(p,action='like');self.assertEqual(PostLike.objects.count(),1)
        self.assertEqual(self.action(p,action='delete').status_code,404);self.action(p,action='unlike');self.assertFalse(PostLike.objects.exists())
    def test_comments_and_reports(self):
        p=CinemaPost.objects.create(author=self.a,body='Shared',friends_only=True);self.client.force_login(self.b)
        self.assertEqual(self.action(p,action='comment',body='').status_code,400);self.action(p,action='comment',body='Good discussion');self.assertEqual(PostComment.objects.count(),1)
        self.action(p,action='report',reason='Unmarked spoiler');self.action(p,action='report',reason='Duplicate');self.assertEqual(PostReport.objects.count(),1)
    def test_one_pinned_highlight(self):
        p=CinemaPost.objects.create(author=self.a,body='First');q=CinemaPost.objects.create(author=self.a,body='Second')
        self.action(p,action='pin');self.action(q,action='pin');p.refresh_from_db();q.refresh_from_db();self.assertFalse(p.pinned);self.assertTrue(q.pinned)
