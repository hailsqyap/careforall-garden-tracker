from django import forms

from gardens.models import GardenSite


class GardenSiteForm(forms.ModelForm):
    class Meta:
        model = GardenSite
        fields = ["name", "location_description", "land_area_sqm", "status"]
