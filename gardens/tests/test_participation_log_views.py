from datetime import date

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, ParticipationLog, User


class ParticipationLogViewTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_creates_participation_log(self):
        response = self.client.post(
            reverse("participation_new", args=[self.garden.pk]),
            {"date": date(2026, 7, 1), "num_people_involved": 6, "activity_type": ParticipationLog.ACTIVITY_MAINTENANCE},
        )
        self.assertRedirects(response, reverse("garden_detail", args=[self.garden.pk]))
        log = self.garden.participation_logs.get()
        self.assertEqual(log.num_people_involved, 6)

    def test_form_renders(self):
        response = self.client.get(reverse("participation_new", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log activity")
