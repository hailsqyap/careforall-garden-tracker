from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, User


class HarvestLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_harvest_log(self):
        response = self.client.post(
            reverse("harvest_new", args=[self.garden.pk]),
            {
                "crop_name": "Pechay", "harvest_date": date(2026, 7, 1), "quantity_kg": "5.5",
                "use_case": HarvestLog.USE_HOUSEHOLD_CONSUMPTION, "notes": "",
            },
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        log = self.garden.harvest_logs.get()
        self.assertEqual(log.quantity_kg, Decimal("5.5"))
        self.assertEqual(log.use_case, HarvestLog.USE_HOUSEHOLD_CONSUMPTION)

    def test_form_renders(self):
        response = self.client.get(reverse("harvest_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log a harvest")
