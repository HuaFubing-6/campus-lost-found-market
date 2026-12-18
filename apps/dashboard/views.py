"""看板、后台条目管理、用户处罚（FR-DB / FR-AU-03）。"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from common.decorators import admin_required, login_required
from apps.account.models import User
from apps.account import services as account_services
from apps.lostfound import services as lost_services
from apps.market import services as market_services
from . import services


@login_required
def dashboard_view(request):
    period = request.GET.get("period", "all")
    stats = services.dashboard_stats(period)
    return render(request, "dashboard/board.html", {"stats": stats, "period": period})


@admin_required
def admin_items_view(request):
    keyword = request.GET.get("kw", "").strip()
    lost, goods = services.admin_item_list(keyword=keyword)
    return render(request, "dashboard/items.html", {"lost": lost, "goods": goods, "kw": keyword})


@admin_required
def penalty_view(request, user_pk):
    target = get_object_or_404(User, pk=user_pk)
    if request.method == "POST":
        action = request.POST.get("action", "")
        if action == "unblock":
            account_services.unblock(target, request.user)
            messages.success(request, "已解封该用户")
        else:
            level = int(request.POST.get("level", User.PENALTY_WARN))
            reason = request.POST.get("reason", "").strip()
            days = request.POST.get("days", "7")
            expire_at = None
            if level == User.PENALTY_TEMP:
                expire_at = timezone.now() + timezone.timedelta(days=int(days or 7))
            account_services.apply_penalty(target, request.user, level, reason, expire_at)
            messages.success(request, "处罚已生效")
        return redirect("/admin/items/")
    return render(request, "dashboard/penalty.html", {"target": target})


@admin_required
def admin_lost_off_view(request, pk):
    from apps.lostfound.models import LostItem
    item = get_object_or_404(LostItem, pk=pk)
    if request.method == "POST":
        lost_services.remove_item(item, request.user, request.POST.get("reason", ""))
        messages.success(request, "招领条目已下架")
    return redirect("/admin/items/")


@admin_required
def admin_goods_off_view(request, pk):
    from apps.market.models import Goods
    goods = get_object_or_404(Goods, pk=pk)
    if request.method == "POST":
        market_services.remove_goods(goods, request.user, request.POST.get("reason", ""))
        messages.success(request, "商品已下架")
    return redirect("/admin/items/")
