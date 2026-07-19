from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite


class GardenSiteModelTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )

    def test_str_returns_name(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertEqual(str(garden), "MRF Balangkas Garden")

    def test_default_status_is_active(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertEqual(garden.status, "active")

    def test_land_area_sqm_is_optional(self):
        garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        self.assertIsNone(garden.land_area_sqm)
