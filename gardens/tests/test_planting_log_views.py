from datetime import date

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class PlantingLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        other_barangay = Barangay.objects.create(
            name="Other Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_garden = GardenSite.objects.create(barangay=other_barangay, name="Other Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_planting_log_for_own_garden(self):
        response = self.client.post(
            reverse("planting_new", args=[self.garden.pk]),
            {"crop_name": "Pechay", "date_planted": date(2026, 7, 1), "notes": ""},
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(self.garden.planting_logs.count(), 1)
        self.assertEqual(self.garden.planting_logs.first().crop_name, "Pechay")

    def test_cannot_log_planting_for_other_barangays_garden(self):
        response = self.client.post(
            reverse("planting_new", args=[self.other_garden.pk]),
            {"crop_name": "Pechay", "date_planted": date(2026, 7, 1), "notes": ""},
        )
        self.assertEqual(response.status_code, 404)

    def test_form_renders(self):
        response = self.client.get(reverse("planting_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log a planting")
