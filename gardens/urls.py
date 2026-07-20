from django.urls import path

from gardens.views import auth, barangay, dashboards, garden, logs, staff

urlpatterns = [
    path("", auth.root_view, name="root"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("dashboard/barangay/", dashboards.dashboard_barangay, name="dashboard_barangay"),
    path("dashboard/lgu/", dashboards.dashboard_lgu, name="dashboard_lgu"),
    path("dashboard/staff/", dashboards.dashboard_staff, name="dashboard_staff"),
    path("gardens/", garden.garden_list, name="garden_list"),
    path("gardens/new/", garden.garden_new, name="garden_new"),
    path("gardens/<int:pk>/", garden.garden_detail, name="garden_detail"),
    path("gardens/<int:garden_pk>/planting/new/", logs.planting_new, name="planting_new"),
    path("gardens/<int:garden_pk>/harvest/new/", logs.harvest_new, name="harvest_new"),
    path("gardens/<int:garden_pk>/participation/new/", logs.participation_new, name="participation_new"),
    path("gardens/<int:garden_pk>/issue/new/", logs.issue_new, name="issue_new"),
    path("barangay/profile/", barangay.barangay_profile, name="barangay_profile"),
    path("barangays/", barangay.lgu_barangay_list, name="lgu_barangay_list"),
    path("barangays/<int:pk>/", barangay.lgu_barangay_detail, name="lgu_barangay_detail"),
    path("staff/lgus/", staff.staff_lgu_list, name="staff_lgu_list"),
    path("staff/barangays/", staff.staff_barangay_list, name="staff_barangay_list"),
    path("staff/barangays/new/", staff.staff_barangay_new, name="staff_barangay_new"),
    path("staff/barangays/<int:pk>/gardens/", staff.staff_barangay_gardens, name="staff_barangay_gardens"),
    path("staff/users/", staff.staff_user_list, name="staff_user_list"),
    path("staff/users/new/", staff.staff_user_new, name="staff_user_new"),
    path("staff/users/<int:pk>/reset-password/", staff.staff_user_reset_password, name="staff_user_reset_password"),
]
