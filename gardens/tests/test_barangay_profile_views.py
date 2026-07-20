from django.test import TestCase
from django.urls import reverse

from gardens.models import LGU, Barangay, User


class BarangayProfileViewTests(TestCase):
    def setUp(self):
        self.lgu = LGU.objects.create(name="Valenzuela City")
        self.barangay = Barangay.objects.create(
            name="Balangkas", city_municipality="Valenzuela City", province="Metro Manila", lgu=self.lgu
        )
        User.objects.create_user(username="lead1", password="pass12345", role=User.ROLE_BARANGAY, barangay=self.barangay)
        self.client.login(username="lead1", password="pass12345")

    def test_profile_page_renders_barangay_details(self):
        response = self.client.get(reverse("barangay_profile"))
        self.assertContains(response, "Balangkas")
        self.assertContains(response, "Valenzuela City")

    def test_can_update_contact_person_and_notes(self):
        self.client.post(reverse("barangay_profile"), {"contact_person": "Aling Nena", "notes": "Meets every Saturday"})
        self.barangay.refresh_from_db()
        self.assertEqual(self.barangay.contact_person, "Aling Nena")
        self.assertEqual(self.barangay.notes, "Meets every Saturday")

    def test_cannot_change_name_city_province_or_lgu_via_tampered_post(self):
        other_lgu = LGU.objects.create(name="Marikina City")
        self.client.post(
            reverse("barangay_profile"),
            {
                "contact_person": "Aling Nena", "notes": "",
                "name": "Hacked Name", "city_municipality": "Hacked City",
                "province": "Hacked Province", "lgu": other_lgu.pk,
            },
        )
        self.barangay.refresh_from_db()
        self.assertEqual(self.barangay.name, "Balangkas")
        self.assertEqual(self.barangay.city_municipality, "Valenzuela City")
        self.assertEqual(self.barangay.lgu, self.lgu)
