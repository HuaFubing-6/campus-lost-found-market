"""看板路由（公开看板，前缀 /dashboard/）。"""
from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.dashboard_view, name="board"),
]
