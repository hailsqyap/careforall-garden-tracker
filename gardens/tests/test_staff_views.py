from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, User


class StaffLGUAndBarangayViewsTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_staff_can_create_lgu(self):
        response = self.client.post(reverse("staff_lgu_list"), {"name": "Valenzuela City"})
        self.assertRedirects(response, reverse("staff_lgu_list"))
        self.assertTrue(LGU.objects.filter(name="Valenzuela City").exists())

    def test_staff_can_create_barangay_assigned_to_lgu(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        response = self.client.post(
            reverse("staff_barangay_new"),
            {"name": "Balangkas", "city_municipality": "Valenzuela City", "province": "Metro Manila", "lgu": lgu.pk},
        )
        barangay = Barangay.objects.get(name="Balangkas")
        self.assertEqual(barangay.lgu, lgu)
        self.assertRedirects(response, reverse("staff_barangay_list"))

    def test_non_staff_cannot_reach_staff_lgu_list(self):
        self.client.logout()
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("staff_lgu_list"))
        self.assertEqual(response.status_code, 403)
