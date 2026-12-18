"""二手交易路由。对齐接口契约 §商品 / §订单。"""
from django.urls import path

from .views import change, detail, order
from .views.list import list_view

app_name = "market"

urlpatterns = [
    path("", list_view, name="list"),
    path("publish/", change.publish_view, name="publish"),
    path("<int:pk>/", detail.detail_view, name="detail"),
    path("<int:pk>/order/", order.place_order_view, name="order"),
    path("order/<int:order_pk>/confirm/", order.confirm_order_view, name="confirm"),
    path("order/<int:order_pk>/cancel/", order.cancel_order_view, name="cancel"),
    path("<int:pk>/off-shelf/", order.off_shelf_view, name="off_shelf"),
]
