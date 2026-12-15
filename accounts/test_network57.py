from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from library.models import Entry, TitleMetadata
from .models import Friendship, Profile, ProfileShowcase, SocialPrivacy, SocialNotice
from .network57 import favourite_titles
from unittest.mock import patch


class Network57Tests(TestCase):
    def setUp(self):
        U = get_user_model()
        self.a = U.objects.create_user(username='alice57')
        self.b = U.objects.create_user(username='bob57')
        self.c = U.objects.create_user(username='private57')
        SocialPrivacy.objects.create(user=self.b, discoverable=True)
        Profile.objects.create(user=self.b, display_name='Cinema Bob')
        self.client.force_login(self.a)
        self.title = TitleMetadata.objects.create(kind='movie', tmdb_id=57, title='Example movie')

    def fav(self, action='add', kind='movie', ident=57, **extra):
        return self.client.post(reverse('accounts:favourite', args=[kind,ident]), {'action':action, **extra})

    def test_directory_only_opted_in(self):
        r = self.client.get(reverse('accounts:people'))
        self.assertContains(r, 'Cinema Bob')
        self.assertNotContains(r, 'private57')
        self.assertEqual([row['person'].pk for row in r.context['rows']], [self.b.pk])

    def test_directory_search_display_name(self):
        self.assertContains(self.client.get(reverse('accounts:people'), {'q':'Cinema Bob'}), 'bob57')
        self.assertEqual(self.client.get(reverse('accounts:people'), {'q':'private57'}).context['page'].paginator.count,0)

    def test_inactive_member_hidden(self):
        self.b.is_active=False; self.b.save()
        self.assertEqual(self.client.get(reverse('accounts:people')).context['page'].paginator.count,0)

    def test_opt_in_keeps_existing_privacy(self):
        SocialPrivacy.objects.create(user=self.a, share_identity=True, share_viewing=True)
        self.client.post(reverse('accounts:directory_privacy'), {'discoverable':'on'})
        p=SocialPrivacy.objects.get(user=self.a)
        self.assertTrue(p.discoverable and p.share_identity and p.share_viewing)
        self.client.post(reverse('accounts:social_privacy'), {})
        p.refresh_from_db(); self.assertTrue(p.discoverable); self.assertFalse(p.share_identity)

    def test_connection_from_people(self):
        r=self.client.post(reverse('accounts:relationship',args=[self.b.pk]),{'action':'request','return_to':'people'})
        self.assertRedirects(r,reverse('accounts:people'))
        self.assertEqual(SocialNotice.objects.filter(recipient=self.b,event='request').count(),1)
        self.assertEqual(self.client.get(reverse('accounts:people'),{'mode':'all'}).context['rows'][0]['state'],'pending')
        self.assertEqual(self.client.get(reverse('accounts:member',args=[self.b.pk])).status_code,404)
        self.client.force_login(self.b)
        self.client.post(reverse('accounts:relationship',args=[self.a.pk]),{'action':'accept','return_to':'people'})
        self.assertTrue(Friendship.objects.get().accepted)

    def test_photo_revoked_on_opt_out(self):
        ProfileShowcase.objects.create(user=self.b,avatar=b'example')
        url=reverse('accounts:directory_avatar',args=[self.b.pk])
        self.assertEqual(self.client.get(url).status_code,200)
        SocialPrivacy.objects.filter(user=self.b).update(discoverable=False)
        self.assertEqual(self.client.get(url).status_code,404)

    def test_direct_favourite_does_not_create_journey(self):
        self.fav(); self.fav()
        obj=ProfileShowcase.objects.get(user=self.a)
        self.assertEqual(obj.catalog_favorites.count(),1)
        self.assertFalse(Entry.objects.filter(user=self.a).exists())
        self.assertContains(self.client.get(reverse('accounts:dashboard')), 'Example movie')

    def test_remove_legacy_and_direct(self):
        e=Entry.objects.create(user=self.a,kind='movie',tmdb_id=57,title='Example movie',status='watched')
        obj=ProfileShowcase.objects.create(user=self.a); obj.favorites.add(e); obj.catalog_favorites.add(self.title)
        self.assertEqual(len(favourite_titles(obj)),1)
        self.fav('remove'); self.assertEqual(favourite_titles(obj),[])
        e.refresh_from_db(); self.assertEqual(e.status,'watched')

    def test_four_slot_limit_shared_with_legacy(self):
        obj=ProfileShowcase.objects.create(user=self.a)
        for i in range(3): obj.favorites.add(Entry.objects.create(user=self.a,kind='tv',tmdb_id=i+1,title=str(i)))
        self.fav()
        TitleMetadata.objects.create(kind='movie',tmdb_id=58,title='Extra title')
        self.fav(ident=58)
        self.assertEqual(len(favourite_titles(obj)),4)
        extra=Entry.objects.create(user=self.a,kind='movie',tmdb_id=59,title='Extra journey')
        ids=list(obj.favorites.values_list('pk',flat=True))+[extra.pk]
        self.client.post(reverse('accounts:showcase'),{'favorites':ids})
        self.assertEqual(len(favourite_titles(obj)),4)
        self.assertFalse(obj.favorites.filter(pk=extra.pk).exists())

    def test_favourites_require_post_and_auth(self):
        url=reverse('accounts:favourite',args=['movie',57])
        self.assertEqual(self.client.get(url).status_code,405)
        self.client.logout(); self.assertEqual(self.client.post(url,{'action':'add'}).status_code,302)
        self.assertFalse(ProfileShowcase.objects.exists())

    def test_new_catalogue_title_verified(self):
        with patch('accounts.network57.tmdb.details',return_value={'title':'New TV','poster':'','year':'2026','genres':[]}):
            self.fav(kind='tv',ident=60)
        self.assertTrue(ProfileShowcase.objects.get(user=self.a).catalog_favorites.filter(kind='tv',tmdb_id=60).exists())

    def test_private_favourite_not_visible_to_unshared_friend(self):
        self.fav(); Friendship.objects.create(low=self.a,high=self.b,requester=self.a,accepted=True)
        self.client.force_login(self.b); url=reverse('accounts:member',args=[self.a.pk])
        self.assertNotContains(self.client.get(url),'Example movie')
        SocialPrivacy.objects.create(user=self.a,share_identity=True)
        self.assertContains(self.client.get(url),'Example movie')
