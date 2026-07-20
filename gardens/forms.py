from django import forms

from gardens.models import LGU, Barangay, GardenSite, HarvestLog, ParticipationLog, PlantingLog, SimpleIssue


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
