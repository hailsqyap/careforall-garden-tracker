from django.db.models import ProtectedError
from django.test import TestCase

from gardens.models import LGU, Barangay, User


class LGUModelTests(TestCase):
    def test_str_returns_name(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        self.assertEqual(str(lgu), "Valenzuela City")


class BarangayModelTests(TestCase):
    def test_str_includes_name_and_city(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        self.assertEqual(str(barangay), "Balangkas, Valenzuela City")

    def test_deleting_lgu_with_barangays_is_protected(self):
        lgu = LGU.objects.create(name="Valenzuela City")
        Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=lgu
        )
        with self.assertRaises(ProtectedError):
            lgu.delete()


class UserModelTests(TestCase):
    def test_garden_lead_role_choice_label(self):
        user = User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY)
        self.assertEqual(user.get_role_display(), "Garden Lead")

    def test_default_role_is_staff(self):
        user = User.objects.create_user(username="autostaff", password="pass12345")
        self.assertEqual(user.role, User.ROLE_STAFF)

    def test_user_without_barangay_or_lgu_is_valid_for_staff_role(self):
        user = User.objects.create_user(username="staff1", password="pass12345", role=User.ROLE_STAFF)
        self.assertIsNone(user.barangay)
        self.assertIsNone(user.lgu)
