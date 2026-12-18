"""看板与后台统计（FR-DB）。"""
from collections import defaultdict
from datetime import timedelta

from django.db.models import Q, Sum
from django.utils import timezone

from apps.account.models import User
from apps.lostfound.models import LostItem, Claim
from apps.market.models import Goods, Order
from apps.report.models import Report
from common.helpers import recovery_rate


def _period_filter(queryset, field, period):
    if period == "7":
        return queryset.filter(**{f"{field}__gte": timezone.now() - timezone.timedelta(days=7)})
    if period == "30":
        return queryset.filter(**{f"{field}__gte": timezone.now() - timezone.timedelta(days=30)})
    return queryset


def _daily_trend(lost_qs, goods_qs, days=7):
    """近 days 日发布趋势：每日招领 / 商品计数，缺失日补 0。"""
    today = timezone.now().date()
    dates = [today - timedelta(days=i) for i in range(days - 1, -1, -1)]
    lost_map = defaultdict(int)
    goods_map = defaultdict(int)
    for item in lost_qs:
        lost_map[item.create_time.date()] += 1
    for g in goods_qs:
        goods_map[g.create_time.date()] += 1
    return [
        {"date": d.strftime("%m-%d"), "lost": lost_map.get(d, 0), "goods": goods_map.get(d, 0)}
        for d in dates
    ]


def dashboard_stats(period="all"):
    lost = _period_filter(LostItem.objects.all(), "create_time", period)
    goods = _period_filter(Goods.objects.all(), "create_time", period)
    orders = _period_filter(Order.objects.all(), "create_time", period)
    claims = _period_filter(Claim.objects.all(), "create_time", period)

    published = lost.exclude(status=LostItem.STATUS_DRAFT)
    claimed = lost.filter(status=LostItem.STATUS_CLAIMED)

    deal_orders = orders.filter(status=Order.STATUS_DEAL)
    deal_amount = deal_orders.aggregate(total=Sum("amount"))["total"] or 0
    trend = _daily_trend(lost, goods)
    trend_max = max((max(p["lost"], p["goods"]) for p in trend), default=0)
    for p in trend:
        p["lost_pct"] = round(p["lost"] / trend_max * 100, 1) if trend_max else 0
        p["goods_pct"] = round(p["goods"] / trend_max * 100, 1) if trend_max else 0

    return {
        "lost_open": lost.filter(status=LostItem.STATUS_OPEN).count(),
        "lost_claimed": claimed.count(),
        "goods_on": goods.filter(status=Goods.STATUS_ON).count(),
        "goods_deal": goods.filter(status=Goods.STATUS_DEAL).count(),
        "order_pending": orders.filter(status=Order.STATUS_PENDING).count(),
        "claim_pending": claims.filter(status=Claim.STATUS_PENDING).count(),
        "report_pending": Report.objects.filter(status=Report.STATUS_PENDING).count(),
        "user_total": User.objects.count(),
        "user_blocked": User.objects.filter(penalty__in=(User.PENALTY_TEMP, User.PENALTY_PERM)).count(),
        "recovery": recovery_rate(claimed.count(), published.count()),
        # FR-DB-02：成交额与成交订单数
        "deal_order_count": deal_orders.count(),
        "deal_amount": deal_amount,
        # FR-DB-01：近 7 日发布趋势（招领 / 商品）
        "trend": trend,
        "trend_max": trend_max,
    }


def admin_item_list(scope="", keyword=""):
    lost = LostItem.objects.all()
    goods = Goods.objects.all()
    if keyword:
        lost = lost.filter(Q(title__contains=keyword) | Q(desc__contains=keyword))
        goods = goods.filter(Q(title__contains=keyword) | Q(desc__contains=keyword))
    return lost, goods
