"""招领路由。对齐接口契约 §招领 / §认领。"""
from django.urls import path

from .views import claim, detail, change
from .views.list import list_view

app_name = "lostfound"

urlpatterns = [
    path("", list_view, name="list"),
    path("publish/", change.publish_view, name="publish"),
    path("<int:pk>/", detail.detail_view, name="detail"),
    path("<int:pk>/claim/", claim.apply_claim_view, name="claim"),
    path("claim/<int:claim_pk>/review/", claim.review_claim_view, name="review"),
    path("<int:pk>/close/", claim.close_view, name="close"),
]
