"""后台管理路由（前缀 /admin/）：条目管理、用户处罚、下架。"""
from django.urls import path

from . import views

app_name = "admin"

urlpatterns = [
    path("items/", views.admin_items_view, name="items"),
    path("users/<int:user_pk>/penalty/", views.penalty_view, name="penalty"),
    path("lost/<int:pk>/off/", views.admin_lost_off_view, name="lost_off"),
    path("goods/<int:pk>/off/", views.admin_goods_off_view, name="goods_off"),
]
