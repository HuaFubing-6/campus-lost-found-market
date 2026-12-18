"""举报提交路由（前缀 /report/）。"""
from django.urls import path

from .views import submit

app_name = "report"

urlpatterns = [
    path("<int:target_type>/<int:target_id>/", submit.submit_view, name="submit"),
]
