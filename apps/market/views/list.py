"""二手商品列表与检索（FR-MK-02，价格筛选仅作用于商品）。"""
from django.db.models import Q
from django.shortcuts import render

from common.helpers import paginate_queryset
from apps.lostfound.models import Campus, Category
from ..models import Goods


def list_view(request):
    campus = request.GET.get("campus", "")
    kw = request.GET.get("kw", "").strip()
    price_min = request.GET.get("price_min", "")
    price_max = request.GET.get("price_max", "")
    condition = request.GET.get("condition", "")
    category = request.GET.get("category", "")

    qs = Goods.objects.exclude(status=Goods.STATUS_REMOVED)
    if campus:
        qs = qs.filter(campus__name=campus)
    if category:
        qs = qs.filter(category_id=category)
    if kw:
        qs = qs.filter(Q(title__contains=kw) | Q(desc__contains=kw) | Q(place__contains=kw))
    if price_min:
        qs = qs.filter(price__gte=price_min)
    if price_max:
        qs = qs.filter(price__lte=price_max)
    if condition:
        qs = qs.filter(condition=condition)

    page = request.GET.get("page", 1)
    page_obj, num_pages, ranges = paginate_queryset(qs, page)
    campus_list = Campus.objects.filter(is_enabled=True)
    category_list = Category.objects.filter(
        is_enabled=True,
        scope__in=(Category.SCOPE_GOODS, Category.SCOPE_BOTH),
    )

    return render(request, "market/list.html", {
        "goods": page_obj,
        "page_obj": page_obj,
        "num_pages": num_pages,
        "ranges": ranges,
        "campus": campus, "kw": kw, "price_min": price_min,
        "price_max": price_max, "condition": condition, "category": category,
        "campus_list": campus_list, "category_list": category_list,
    })
