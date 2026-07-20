from django.core.management import call_command
from django.test import TestCase

from gardens.models import LGU, Barangay, GardenSite, User


class SeedDemoDataCommandTests(TestCase):
    def test_creates_expected_records(self):
        call_command("seed_demo_data")
        self.assertTrue(LGU.objects.filter(name="Valenzuela City").exists())
        self.assertTrue(Barangay.objects.filter(name="Balangkas").exists())
        self.assertTrue(GardenSite.objects.filter(name="MRF Balangkas Garden").exists())
        self.assertTrue(User.objects.filter(username="lead_balangkas", role=User.ROLE_BARANGAY).exists())
        self.assertTrue(User.objects.filter(username="lgu_valenzuela", role=User.ROLE_LGU).exists())

    def test_is_idempotent(self):
        call_command("seed_demo_data")
        call_command("seed_demo_data")
        self.assertEqual(GardenSite.objects.filter(name="MRF Balangkas Garden").count(), 1)
