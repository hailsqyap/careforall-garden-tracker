from datetime import date
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase

from gardens.models import (
    LGU, Barangay, GardenSite, HarvestLog, ParticipationLog, PlantingLog, SimpleIssue, User,
)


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

    def test_is_idempotent_across_different_days(self):
        """Re-running the command on a later calendar day must not duplicate log rows.

        The log get_or_create lookups previously included a `today - timedelta(...)`
        field, so a second run on a different day computed a different lookup value
        and created a duplicate row instead of finding the existing one. Mocking
        timezone.localdate() to a different value between runs reproduces "time has
        passed" without needing to sleep or wait for a real day boundary.
        """
        with patch("gardens.management.commands.seed_demo_data.timezone.localdate") as mock_localdate:
            mock_localdate.return_value = date(2026, 7, 19)
            call_command("seed_demo_data")

        with patch("gardens.management.commands.seed_demo_data.timezone.localdate") as mock_localdate:
            mock_localdate.return_value = date(2026, 9, 1)
            call_command("seed_demo_data")

        self.assertEqual(PlantingLog.objects.count(), 1)
        self.assertEqual(HarvestLog.objects.count(), 1)
        self.assertEqual(ParticipationLog.objects.count(), 1)
        self.assertEqual(SimpleIssue.objects.count(), 1)
