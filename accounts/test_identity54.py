from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Friendship, Profile, SocialPrivacy
from library.models import Entry

class MemberIdentityTests(TestCase):
    def test_identity_and_activity_require_opt_in(self):
        U=get_user_model();a=U.objects.create_user(username='viewer');b=U.objects.create_user(username='friend')
        Profile.objects.create(user=b,bio='Unique private bio')
        Friendship.objects.create(low=a,high=b,requester=a,accepted=True)
        Entry.objects.create(user=b,kind='movie',tmdb_id=3,title='Shared cinema',status='watched')
        p=SocialPrivacy.objects.create(user=b,share_viewing=True)
        self.client.force_login(a);url=reverse('accounts:member',args=[b.pk])
        r=self.client.get(url);self.assertNotContains(r,'Unique private bio');self.assertNotContains(r,'Shared cinema activity')
        p.share_identity=True;p.save();r=self.client.get(url);self.assertContains(r,'Unique private bio');self.assertContains(r,'Shared cinema activity')
        p.share_viewing=False;p.save();r=self.client.get(url);self.assertNotContains(r,'Shared cinema activity');self.assertNotContains(r,'Shared cinema')
