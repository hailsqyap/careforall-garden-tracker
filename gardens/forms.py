from django import forms
from django.contrib.auth.forms import UserCreationForm

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, ParticipationLog, PlantingLog, SimpleIssue, User


class GardenSiteForm(forms.ModelForm):
    class Meta:
        model = GardenSite
        fields = ["name", "location_description", "land_area_sqm", "status"]


class PlantingLogForm(forms.ModelForm):
    class Meta:
        model = PlantingLog
        fields = ["crop_name", "date_planted", "notes"]
        widgets = {"date_planted": forms.DateInput(attrs={"type": "date"})}


class HarvestLogForm(forms.ModelForm):
    class Meta:
        model = HarvestLog
        fields = ["crop_name", "harvest_date", "quantity_kg", "use_case", "notes"]
        widgets = {"harvest_date": forms.DateInput(attrs={"type": "date"})}


class ParticipationLogForm(forms.ModelForm):
    class Meta:
        model = ParticipationLog
        fields = ["date", "activity_type", "num_people_involved"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class SimpleIssueForm(forms.ModelForm):
    class Meta:
        model = SimpleIssue
        fields = ["date", "issue_type", "severity"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class BarangayProfileForm(forms.ModelForm):
    class Meta:
        model = Barangay
        fields = ["contact_person", "notes"]


class LGUForm(forms.ModelForm):
    class Meta:
        model = LGU
        fields = ["name"]


class BarangayForm(forms.ModelForm):
    class Meta:
        model = Barangay
        fields = ["name", "city_municipality", "province", "lgu"]


class StaffUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ("role", "barangay", "lgu")

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        if role == User.ROLE_BARANGAY and not cleaned_data.get("barangay"):
            self.add_error("barangay", "Required for Garden Lead accounts.")
        if role == User.ROLE_LGU and not cleaned_data.get("lgu"):
            self.add_error("lgu", "Required for LGU Official accounts.")
        return cleaned_data
