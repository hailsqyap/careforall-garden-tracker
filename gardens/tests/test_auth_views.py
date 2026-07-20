from django.test import TestCase
from django.urls import reverse

from gardens.models import User


class LoginViewTests(TestCase):
    def setUp(self):
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.lgu_official = User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU)
        self.staff = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)

    def test_login_page_renders(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log in")

    def test_garden_lead_login_redirects_to_barangay_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "lead1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_barangay"))

    def test_lgu_official_login_redirects_to_lgu_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "lgu1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_lgu"))

    def test_staff_login_redirects_to_staff_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "staff1", "password": "pass12345"})
        self.assertRedirects(response, reverse("dashboard_staff"))

    def test_invalid_credentials_shows_error_and_does_not_log_in(self):
        response = self.client.post(reverse("login"), {"username": "lead1", "password": "wrongpass"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Incorrect username or password.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_clears_session(self):
        self.client.login(username="lead1", password="pass12345")
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_with_no_valid_role_redirects_to_login_instead_of_500(self):
        User.objects.create_user(username="norole", password="pass12345", role="")
        response = self.client.post(reverse("login"), {"username": "norole", "password": "pass12345"})
        # Check status/target directly rather than via assertRedirects: that helper
        # performs its own internal GET of the target, which would consume the
        # one-time flash message before we get a chance to assert on it below.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("login"))
        response = self.client.get(reverse("login"))
        self.assertContains(response, "no valid role assigned")


class RootViewTests(TestCase):
    def setUp(self):
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)

    def test_unauthenticated_root_redirects_to_login(self):
        response = self.client.get(reverse("root"))
        self.assertRedirects(response, reverse("login"))

    def test_authenticated_root_redirects_to_own_dashboard(self):
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("root"))
        self.assertRedirects(response, reverse("dashboard_barangay"))

    def test_root_with_no_valid_role_redirects_to_login_instead_of_500(self):
        User.objects.create_user(username="norole", password="pass12345", role="")
        self.client.login(username="norole", password="pass12345")
        response = self.client.get(reverse("root"))
        self.assertRedirects(response, reverse("login"))
