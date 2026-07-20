from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


class LGUOfficialViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        other_lgu = LGU.objects.create(name="Marikina City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.other_lgu_barangay = Barangay.objects.create(
            name="Other LGU Barangay", city_municipality="Marikina City", province="Metro Manila", lgu=other_lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.other_lgu_garden = GardenSite.objects.create(barangay=self.other_lgu_barangay, name="Other LGU Garden")
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lgu1", password="pass12345")

    def test_barangay_list_only_shows_own_lgu(self):
        response = self.client.get(reverse("lgu_barangay_list"))
        self.assertContains(response, "Balangkas")
        self.assertNotContains(response, "Other LGU Barangay")

    def test_barangay_detail_404_for_other_lgu(self):
        response = self.client.get(reverse("lgu_barangay_detail", args=[self.other_lgu_barangay.pk]))
        self.assertEqual(response.status_code, 404)

    def test_garden_detail_read_only_hides_add_buttons(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "+ Log planting")

    def test_garden_detail_404_for_garden_outside_own_lgu(self):
        response = self.client.get(reverse("garden_detail", args=[self.other_lgu_garden.pk]))
        self.assertEqual(response.status_code, 404)

    def test_cannot_post_to_planting_new(self):
        response = self.client.post(reverse("planting_new", args=[self.garden.pk]), {"crop_name": "X"})
        self.assertEqual(response.status_code, 403)
