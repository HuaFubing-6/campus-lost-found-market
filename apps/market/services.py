"""二手交易业务规则与状态流转（FR-MK-03/04/05）。"""
from django.utils import timezone

from common.audit import write_audit
from .models import Goods, GoodsImage, Order


def create_goods(owner, form, images=None):
    data = form.cleaned_data
    goods = Goods.objects.create(
        owner=owner, title=data["title"], category=data["category"], desc=data["desc"],
        price=data["price"], condition=data["condition"], campus=data["campus"],
        place=data["place"], contact=data["contact"], status=Goods.STATUS_ON,
    )
    for idx, img in enumerate(images or []):
        GoodsImage.objects.create(goods=goods, image=img, sort=idx + 1)
    write_audit(
        operator=owner, action="goods.publish", target_type="goods", target_id=goods.id,
        to_status=goods.get_status_display(), note="发布二手商品",
    )
    return goods


def place_order(goods, buyer):
    if goods.owner_id == buyer.id:
        raise ValueError("不能购买自己发布的商品")
    if goods.status != Goods.STATUS_ON:
        raise ValueError("该商品已不可交易")
    order = Order.objects.create(
        goods=goods, buyer=buyer, seller=goods.owner,
        amount=goods.price, status=Order.STATUS_PENDING,
    )
    write_audit(
        operator=buyer, action="order.create", target_type="order", target_id=order.id,
        to_status=order.get_status_display(), note=f"商品 {goods.title}",
    )
    return order


def confirm_order(order, seller):
    if order.seller_id != seller.id:
        raise PermissionError("仅卖家可确认成交")
    if order.status != Order.STATUS_PENDING:
        raise ValueError("订单当前状态不可确认")
    order.status = Order.STATUS_DEAL
    order.confirm_time = timezone.now()
    order.save(update_fields=["status", "confirm_time"])
    order.goods.status = Goods.STATUS_DEAL
    order.goods.save(update_fields=["status", "update_time"])
    write_audit(
        operator=seller, action="order.confirm", target_type="order", target_id=order.id,
        to_status=order.get_status_display(), note="确认成交",
    )
    return order


def cancel_order(order, actor):
    if order.buyer_id != actor.id and order.seller_id != actor.id:
        raise PermissionError("仅订单参与方可取消")
    if order.status != Order.STATUS_PENDING:
        raise ValueError("订单当前状态不可取消")
    order.status = Order.STATUS_CANCEL
    order.close_time = timezone.now()
    order.save(update_fields=["status", "close_time"])
    if order.goods.status == Goods.STATUS_ON:
        pass  # 商品保持在售
    write_audit(
        operator=actor, action="order.close", target_type="order", target_id=order.id,
        to_status=order.get_status_display(), note="取消订单",
    )
    return order


def remove_goods(goods, operator, note=""):
    goods.status = Goods.STATUS_REMOVED
    goods.save(update_fields=["status", "update_time"])
    write_audit(
        operator=operator, action="goods.off_shelf", target_type="goods", target_id=goods.id,
        to_status=goods.get_status_display(), note=note,
    )
    return goods
