from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from gardens.models import User
from gardens.permissions import barangay_required, lgu_required, staff_required


@barangay_required
def _dummy_barangay_view(request):
    return HttpResponse("ok")


@lgu_required
def _dummy_lgu_view(request):
    return HttpResponse("ok")


@staff_required
def _dummy_staff_view(request):
    return HttpResponse("ok")


class RoleDecoratorTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.garden_lead = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.lgu_official = User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU)
        self.staff = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)

    def test_barangay_required_allows_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        response = _dummy_barangay_view(request)
        self.assertEqual(response.status_code, 200)

    def test_barangay_required_denies_lgu_official(self):
        request = self.factory.get("/")
        request.user = self.lgu_official
        with self.assertRaises(PermissionDenied):
            _dummy_barangay_view(request)

    def test_lgu_required_denies_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        with self.assertRaises(PermissionDenied):
            _dummy_lgu_view(request)

    def test_staff_required_allows_staff(self):
        request = self.factory.get("/")
        request.user = self.staff
        response = _dummy_staff_view(request)
        self.assertEqual(response.status_code, 200)

    def test_staff_required_denies_garden_lead(self):
        request = self.factory.get("/")
        request.user = self.garden_lead
        with self.assertRaises(PermissionDenied):
            _dummy_staff_view(request)

    def test_unauthenticated_request_redirects_to_login(self):
        from django.contrib.auth.models import AnonymousUser

        request = self.factory.get("/")
        request.user = AnonymousUser()
        response = _dummy_barangay_view(request)
        self.assertEqual(response.status_code, 302)
        # No custom LOGIN_URL is configured yet (that happens in Task 6 once
        # the login view/URL exists) — Django's built-in default applies.
        self.assertIn("/accounts/login/", response.url)
