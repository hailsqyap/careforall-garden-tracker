from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class GardenLeadViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.other_barangay = Barangay.objects.create(
            name="Other Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_garden = GardenSite.objects.create(barangay=self.other_barangay, name="Other Garden")

        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lead1", password="pass12345")

    def test_garden_list_only_shows_own_barangay_gardens(self):
        response = self.client.get(reverse("garden_list"))
        self.assertContains(response, "MRF Balangkas Garden")
        self.assertNotContains(response, "Other Garden")

    def test_garden_new_creates_garden_scoped_to_own_barangay(self):
        response = self.client.post(
            reverse("garden_new"), {"name": "New Garden", "location_description": "", "status": "active"}
        )
        garden = GardenSite.objects.get(name="New Garden")
        self.assertEqual(garden.barangay, self.barangay)
        self.assertRedirects(response, reverse("garden_detail", args=[garden.pk]))

    def test_garden_detail_accessible_for_own_barangay(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)

    def test_garden_detail_404_for_other_barangays_garden(self):
        response = self.client.get(reverse("garden_detail", args=[self.other_garden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_lgu_official_cannot_reach_garden_new(self):
        self.client.logout()
        self.client.login(username="lgu1", password="pass12345")
        response = self.client.post(reverse("garden_new"), {"name": "X", "status": "active"})
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_redirects_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("garden_list"))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("login")))
