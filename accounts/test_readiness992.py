from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from accounts.models import Friendship, CinemaMessage
from library.models import Entry


class Readiness992Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.a = User.objects.create_user(username="ready_a", password="Beta-Old-Password-8492")
        cls.b = User.objects.create_user(username="ready_b")
        cls.admin = User.objects.create_user(username="ready_admin", is_staff=True, is_superuser=True, password="Beta-Old-Password-8492")
        cls.pair = Friendship.objects.create(low=cls.a, high=cls.b, requester=cls.a, accepted=True)
        CinemaMessage.objects.create(friendship=cls.pair, sender=cls.b, body="hello")
        Entry.objects.create(user=cls.a, kind="movie", tmdb_id=1, title="Example")

    def url(self, name="delete992"):
        return reverse("accounts:" + name)

    def payload(self, password="Beta-Old-Password-8492", confirmation="DELETE"):
        return {"password": password, "confirmation": confirmation}

    def test_public_notices(self):
        for name in ("privacy992", "terms992", "recovery992"):
            response = self.client.get(self.url(name))
            self.assertEqual(response.status_code, 200)
            self.assertIn("no-store", response["Cache-Control"])

    def test_login_recovery_link(self):
        self.assertContains(self.client.get(reverse("accounts:login")), self.url("recovery992"))

    def test_anonymous(self):
        self.assertEqual(self.client.get(self.url()).status_code, 302)
        self.assertEqual(self.client.get(self.url("password992")).status_code, 302)

    def test_get_does_not_delete(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(self.url()).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.a.pk).exists())

    def test_wrong_password(self):
        self.client.force_login(self.a)
        self.assertContains(self.client.post(self.url(), self.payload(password="wrong")), "Current password is incorrect")
        self.assertTrue(get_user_model().objects.filter(pk=self.a.pk).exists())

    def test_confirmation_required(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(self.url(), self.payload(confirmation="no")).status_code, 200)
        self.assertTrue(get_user_model().objects.filter(pk=self.a.pk).exists())

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.a)
        self.assertEqual(client.post(self.url(), self.payload()).status_code, 403)

    def test_admin_protected(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url()).status_code, 404)
        self.assertEqual(self.client.post(self.url(), self.payload()).status_code, 404)
        self.assertTrue(get_user_model().objects.filter(pk=self.admin.pk).exists())

    def test_delete_cascades_and_logs_out(self):
        self.client.force_login(self.a)
        response = self.client.post(self.url(), self.payload())
        self.assertRedirects(response, reverse("accounts:login"), fetch_redirect_response=False)
        self.assertFalse(get_user_model().objects.filter(pk=self.a.pk).exists())
        self.assertTrue(get_user_model().objects.filter(pk=self.b.pk).exists())
        self.assertFalse(Friendship.objects.filter(pk=self.pair.pk).exists())
        self.assertFalse(CinemaMessage.objects.exists())
        self.assertFalse(Entry.objects.filter(user_id=self.a.pk).exists())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_change(self):
        self.client.force_login(self.a)
        response = self.client.post(self.url("password992"), {"old_password": "Beta-Old-Password-8492", "new_password1": "Unique-New-Password-9514", "new_password2": "Unique-New-Password-9514"})
        self.assertRedirects(response, self.url("password_done992"), fetch_redirect_response=False)
        self.a.refresh_from_db()
        self.assertTrue(self.a.check_password("Unique-New-Password-9514"))
        self.assertEqual(self.client.get(self.url("password_done992")).status_code, 200)

    def test_wrong_old_password(self):
        self.client.force_login(self.a)
        response = self.client.post(self.url("password992"), {"old_password": "wrong", "new_password1": "Unique-New-Password-9514", "new_password2": "Unique-New-Password-9514"})
        self.assertEqual(response.status_code, 200)
        self.a.refresh_from_db()
        self.assertTrue(self.a.check_password("Beta-Old-Password-8492"))
