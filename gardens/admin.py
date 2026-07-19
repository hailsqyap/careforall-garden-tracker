from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from gardens.models import LGU, Barangay, User, GardenSite, PlantingLog, HarvestLog, ParticipationLog, SimpleIssue

admin.site.register(LGU)
admin.site.register(Barangay)
admin.site.register(User, UserAdmin)
admin.site.register(GardenSite)
admin.site.register(PlantingLog)
admin.site.register(HarvestLog)
admin.site.register(ParticipationLog)
admin.site.register(SimpleIssue)
