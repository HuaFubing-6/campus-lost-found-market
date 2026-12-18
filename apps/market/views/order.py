"""下单、确认成交、取消、下架（FR-MK-04/05/06）。"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect

from common.decorators import login_required
from .. import services
from ..models import Goods, Order


@login_required
def place_order_view(request, pk):
    goods = get_object_or_404(Goods, pk=pk)
    if request.user.is_blocked:
        messages.error(request, "账号已被限制操作，请联系管理员")
        return redirect(f"/market/{pk}/")
    if request.method == "POST":
        try:
            services.place_order(goods, request.user)
            messages.success(request, "下单成功，等待卖家确认")
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect(f"/market/{pk}/")


@login_required
def confirm_order_view(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    if request.method == "POST":
        try:
            services.confirm_order(order, request.user)
            messages.success(request, "已确认成交")
        except PermissionError as exc:
            messages.error(request, str(exc))
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect(f"/market/{order.goods_id}/")


@login_required
def cancel_order_view(request, order_pk):
    order = get_object_or_404(Order, pk=order_pk)
    if request.method == "POST":
        try:
            services.cancel_order(order, request.user)
            messages.success(request, "订单已取消")
        except PermissionError as exc:
            messages.error(request, str(exc))
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect(f"/market/{order.goods_id}/")


@login_required
def off_shelf_view(request, pk):
    goods = get_object_or_404(Goods, pk=pk)
    is_owner = goods.owner_id == request.user.id
    is_admin = request.user.is_admin
    if not (is_owner or is_admin):
        messages.error(request, "无权限下架该商品")
        return redirect(f"/market/{pk}/")
    if request.method == "POST":
        services.remove_goods(goods, request.user, request.POST.get("reason", ""))
        messages.success(request, "商品已下架")
    return redirect(f"/market/{pk}/")
