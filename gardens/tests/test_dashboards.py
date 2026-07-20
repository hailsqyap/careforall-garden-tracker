from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, ParticipationLog, User


class BarangayDashboardTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")
        self.today = date.today()

    def test_dashboard_shows_active_garden_count(self):
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["active_garden_count"], 1)

    def test_dashboard_sums_harvest_30_and_90_days(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today - timedelta(days=5),
            quantity_kg=10, use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today - timedelta(days=100),
            quantity_kg=999, use_case=HarvestLog.USE_HOUSEHOLD_CONSUMPTION,
        )
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["harvest_30d"], 10)
        self.assertEqual(response.context["harvest_90d"], 10)

    def test_dashboard_counts_participation_last_30_days(self):
        ParticipationLog.objects.create(
            garden_site=self.garden, date=self.today - timedelta(days=2), num_people_involved=5,
            activity_type=ParticipationLog.ACTIVITY_MAINTENANCE,
        )
        response = self.client.get(reverse("dashboard_barangay"))
        self.assertEqual(response.context["participation_30d"], 1)

    def test_top_crops_ordered_by_total_kg_descending(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=3, use_case=HarvestLog.USE_SOLD
        )
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Kangkong", harvest_date=self.today, quantity_kg=8, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_barangay"))
        crop_names = [c["crop_name"] for c in response.context["top_crops"]]
        self.assertEqual(crop_names, ["Kangkong", "Pechay"])


class LGUDashboardTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.active_barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.quiet_barangay = Barangay.objects.create(
            name="Quiet Barangay", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.active_garden = GardenSite.objects.create(barangay=self.active_barangay, name="MRF Balangkas Garden")
        quiet_garden = GardenSite.objects.create(barangay=self.quiet_barangay, name="Quiet Garden")
        GardenSite.objects.filter(pk=quiet_garden.pk).update(created_at=date.today() - timedelta(days=100))
        User.objects.create_user(username="lgu1", password="pass12345", role=User.ROLE_LGU, lgu=self.lgu)
        self.client.login(username="lgu1", password="pass12345")
        self.today = date.today()

    def test_total_garden_sites(self):
        response = self.client.get(reverse("dashboard_lgu"))
        self.assertEqual(response.context["total_garden_sites"], 2)

    def test_flags_barangay_with_no_recent_activity(self):
        response = self.client.get(reverse("dashboard_lgu"))
        names = [b.name for b in response.context["inactive_barangays"]]
        self.assertIn("Quiet Barangay", names)
        self.assertNotIn("Balangkas", names)

    def test_harvest_by_crop_last_90_days(self):
        HarvestLog.objects.create(
            garden_site=self.active_garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=7, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_lgu"))
        self.assertEqual(response.context["harvest_by_crop"][0]["crop_name"], "Pechay")


class StaffDashboardTests(TestCase):
    def setUp(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")
        self.today = date.today()

    def test_system_wide_totals(self):
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.context["total_barangays"], 1)
        self.assertEqual(response.context["total_garden_sites"], 1)

    def test_total_harvest_and_log_count(self):
        HarvestLog.objects.create(
            garden_site=self.garden, crop_name="Pechay", harvest_date=self.today, quantity_kg=4, use_case=HarvestLog.USE_SOLD
        )
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.context["total_harvest_kg"], 4)
        self.assertEqual(response.context["total_log_count"], 1)

    def test_non_staff_denied(self):
        self.client.logout()
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.client.login(username="lead1", password="pass12345")
        response = self.client.get(reverse("dashboard_staff"))
        self.assertEqual(response.status_code, 403)
