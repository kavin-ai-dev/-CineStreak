from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse

from .models import Friendship, CinemaMessage, UserBlock


class Chat991Tests(TestCase):

    @classmethod
    def setUpTestData(cls):
        U = get_user_model()

        cls.a = U.objects.create_user(username="live_a")
        cls.b = U.objects.create_user(username="live_b")
        cls.c = U.objects.create_user(username="live_c")

        cls.pair = Friendship.objects.create(
            low=cls.a,
            high=cls.b,
            requester=cls.a,
            accepted=True
        )

    def url(self):
        return reverse(
            "accounts:chat_thread",
            args=[self.pair.pk]
        ) + "?live=1"

    def test_send_receive(self):
        self.client.force_login(self.a)

        response = self.client.post(
            self.url(), {"body": "hello"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["messages"][0]["mine"])

        self.client.force_login(self.b)

        response = self.client.get(self.url())

        self.assertEqual(
            response.json()["messages"][0]["body"],
            "hello"
        )

        self.assertFalse(
            response.json()["messages"][0]["mine"]
        )

        self.assertIn("no-store", response["Cache-Control"])

    def test_outsider(self):
        self.client.force_login(self.c)

        self.assertEqual(
            self.client.get(self.url()).status_code, 404
        )

        self.assertEqual(
            self.client.post(
                self.url(), {"body": "no"}
            ).status_code,
            404
        )

    def test_pending(self):
        Friendship.objects.filter(
            pk=self.pair.pk
        ).update(accepted=False)

        self.client.force_login(self.a)

        self.assertEqual(
            self.client.get(self.url()).status_code, 404
        )

    def test_blocked(self):
        UserBlock.objects.create(
            blocker=self.b,
            blocked=self.a
        )

        for user in (self.a, self.b):
            self.client.force_login(user)

            self.assertEqual(
                self.client.get(self.url()).status_code,
                404
            )

            self.assertEqual(
                self.client.post(
                    self.url(), {"body": "no"}
                ).status_code,
                404
            )

        self.assertFalse(CinemaMessage.objects.exists())

    def test_removed(self):
        url = self.url()

        self.pair.delete()

        self.client.force_login(self.a)

        self.assertEqual(
            self.client.get(url).status_code, 404
        )

        self.assertEqual(
            self.client.post(
                url, {"body": "no"}
            ).status_code,
            404
        )

        self.assertFalse(CinemaMessage.objects.exists())

    def test_csrf(self):
        client = Client(enforce_csrf_checks=True)

        client.force_login(self.a)

        self.assertEqual(
            client.post(
                self.url(), {"body": "no"}
            ).status_code,
            403
        )

    def test_window(self):
        for i in range(43):
            CinemaMessage.objects.create(
                friendship=self.pair,
                sender=self.a,
                body=str(i)
            )

        self.client.force_login(self.b)

        data = self.client.get(self.url()).json()

        self.assertTrue(data["has_older"])
        self.assertEqual(len(data["messages"]), 40)

        self.assertEqual(
            data["messages"][0]["body"], "3"
        )

        self.assertEqual(
            data["messages"][-1]["body"], "42"
        )

    def test_shortcut(self):
        self.client.force_login(self.a)

        self.assertContains(
            self.client.get(reverse("core:home")),
            'aria-label="Open messages"'
        )

        self.client.logout()

        self.assertNotContains(
            self.client.get(reverse("core:home")),
            'aria-label="Open messages"'
        )

    def test_invalid(self):
        self.client.force_login(self.a)

        self.assertEqual(
            self.client.post(
                self.url(), {"body": "  "}
            ).status_code,
            400
        )

        self.assertFalse(CinemaMessage.objects.exists())