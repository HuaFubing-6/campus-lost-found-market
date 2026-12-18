"""举报审核后台路由（前缀 /admin/reports/）。"""
from django.urls import path

from .views import review

app_name = "report-admin"

urlpatterns = [
    path("", review.report_list, name="list"),
    path("<int:pk>/review/", review.take_view, name="take"),
    path("<int:pk>/handle/", review.handle_view, name="handle"),
]
