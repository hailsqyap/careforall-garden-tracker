from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, GardenSite, User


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


class StaffGardenSiteViewsTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        self.garden = GardenSite.objects.create(barangay=self.barangay, name="MRF Balangkas Garden")
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_staff_can_view_barangay_gardens_page(self):
        response = self.client.get(reverse("staff_barangay_gardens", args=[self.barangay.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "MRF Balangkas Garden")

    def test_staff_can_create_garden_site_for_any_barangay(self):
        response = self.client.post(
            reverse("staff_barangay_gardens", args=[self.barangay.pk]),
            {"name": "New Garden", "location_description": "", "status": "active"},
        )
        garden = GardenSite.objects.get(name="New Garden")
        self.assertEqual(garden.barangay, self.barangay)
        self.assertRedirects(response, reverse("staff_barangay_gardens", args=[self.barangay.pk]))
        follow_up = self.client.get(reverse("staff_barangay_gardens", args=[self.barangay.pk]))
        self.assertContains(follow_up, "New Garden")

    def test_staff_barangay_list_links_to_manage_gardens(self):
        response = self.client.get(reverse("staff_barangay_list"))
        self.assertContains(response, reverse("staff_barangay_gardens", args=[self.barangay.pk]))

    def test_staff_garden_detail_hides_log_buttons(self):
        response = self.client.get(reverse("garden_detail", args=[self.garden.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "+ Log planting")


class StaffUserManagementTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.client.login(username="staff1", password="pass12345")

    def test_creates_garden_lead_user_with_barangay(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        response = self.client.post(
            reverse("staff_user_new"),
            {
                "username": "newlead", "password1": "StrongPass123!", "password2": "StrongPass123!",
                "role": User.ROLE_BARANGAY, "barangay": barangay.pk, "lgu": "",
            },
        )
        self.assertRedirects(response, reverse("staff_user_list"))
        user = User.objects.get(username="newlead")
        self.assertEqual(user.role, User.ROLE_BARANGAY)
        self.assertEqual(user.barangay, barangay)

    def test_garden_lead_role_without_barangay_is_rejected(self):
        response = self.client.post(
            reverse("staff_user_new"),
            {
                "username": "badlead", "password1": "StrongPass123!", "password2": "StrongPass123!",
                "role": User.ROLE_BARANGAY,
            },
        )
        self.assertFalse(User.objects.filter(username="badlead").exists())
        self.assertContains(response, "Required for Garden Lead accounts.")

    def test_reset_password_changes_credentials(self):
        target = User.objects.create_user(username="lead1", password="oldpass123", role=User.ROLE_BARANGAY)
        response = self.client.post(
            reverse("staff_user_reset_password", args=[target.pk]),
            {"password1": "NewStrongPass456!", "password2": "NewStrongPass456!"},
        )
        self.assertRedirects(response, reverse("staff_user_list"))
        target.refresh_from_db()
        self.assertTrue(target.check_password("NewStrongPass456!"))
