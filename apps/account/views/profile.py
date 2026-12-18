"""个人中心（FR-AU-02）：我发布的招领/商品、我的认领、我的订单。"""
from django.db.models import Q
from django.shortcuts import render

from common.decorators import login_required


@login_required
def me_view(request):
    from apps.lostfound.models import LostItem, Claim
    from apps.market.models import Goods, Order

    user = request.user
    my_lost = LostItem.objects.filter(owner=user).order_by("-create_time")
    my_goods = Goods.objects.filter(owner=user).order_by("-create_time")
    my_claims = Claim.objects.filter(applicant=user).order_by("-create_time")
    # 订单同时覆盖买家与卖家视角（FR-MK-04 流转可追踪）
    my_orders = Order.objects.filter(Q(buyer=user) | Q(seller=user)).order_by("-create_time")

    return render(request, "account/profile.html", {
        "my_lost": my_lost,
        "my_goods": my_goods,
        "my_claims": my_claims,
        "my_orders": my_orders,
    })
