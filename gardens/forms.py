from django import forms

from gardens.models import GardenSite, PlantingLog


class GardenSiteForm(forms.ModelForm):
    class Meta:
        model = GardenSite
        fields = ["name", "location_description", "land_area_sqm", "status"]


class PlantingLogForm(forms.ModelForm):
    class Meta:
        model = PlantingLog
        fields = ["crop_name", "date_planted", "notes"]
        widgets = {"date_planted": forms.DateInput(attrs={"type": "date"})}
