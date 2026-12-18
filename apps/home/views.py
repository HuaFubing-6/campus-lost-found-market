"""首页广场（P-02）：聚合最新招领与在售商品，作为平台落地入口。"""
from django.shortcuts import render

from apps.lostfound.models import LostItem
from apps.market.models import Goods


def home_view(request):
    latest_lost = (
        LostItem.objects.filter(status=LostItem.STATUS_OPEN)
        .order_by("-create_time")[:3]
    )
    latest_goods = (
        Goods.objects.filter(status=Goods.STATUS_ON)
        .order_by("-create_time")[:3]
    )
    return render(
        request,
        "home/index.html",
        {"latest_lost": latest_lost, "latest_goods": latest_goods},
    )
