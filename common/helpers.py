"""公共助手：状态徽章映射、分页、统计口径。"""

# 招领条目状态（LostItem.status）
LOST_STATUS = {
    1: ("草稿", "badge-neutral"),
    2: ("认领中", "badge-info"),
    3: ("已认领", "badge-success"),
    4: ("已关闭", "badge-neutral"),
    5: ("已下架", "badge-danger"),
}

# 认领申请状态（Claim.status）
CLAIM_STATUS = {
    1: ("待确认", "badge-warn"),
    2: ("已通过", "badge-success"),
    3: ("已拒绝", "badge-neutral"),
}

# 商品状态（Goods.status）
GOODS_STATUS = {
    1: ("在售", "badge-info"),
    2: ("已成交", "badge-success"),
    3: ("已关闭", "badge-neutral"),
    4: ("已下架", "badge-danger"),
}

# 订单状态（Order.status）
ORDER_STATUS = {
    1: ("待确认", "badge-info"),
    2: ("已成交", "badge-success"),
    3: ("已取消", "badge-neutral"),
    4: ("已关闭", "badge-danger"),
}

# 举报状态（Report.status）
REPORT_STATUS = {
    1: ("待处理", "badge-warn"),
    2: ("审核中", "badge-warn"),
    3: ("成立", "badge-success"),
    4: ("不成立", "badge-neutral"),
    5: ("已处置", "badge-danger"),
}


def badge(mapping, status):
    """返回 (标签, 徽章样式类)。"""
    return mapping.get(status, ("未知", "badge-neutral"))


def paginate_queryset(queryset, page, per_page=12):
    """简易分页，返回 (当前页对象列表, 总页数, 页码列表)。"""
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

    paginator = Paginator(queryset, per_page)
    try:
        page_obj = paginator.page(page)
    except (PageNotAnInteger, EmptyPage):
        page_obj = paginator.page(1)
    return page_obj, paginator.num_pages, list(paginator.page_range)


def recovery_rate(claimed_count, published_count):
    """找回率 = 已认领条目数 / 已发布招领条目数（Q-08）；分母为 0 返回 0。"""
    if not published_count:
        return 0
    return round(claimed_count / published_count * 100, 1)
