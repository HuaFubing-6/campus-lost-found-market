"""招领列表与检索（FR-LF-02）。"""
from django.db.models import Q
from django.shortcuts import render

from common.helpers import paginate_queryset
from ..models import Campus, LostItem


def list_view(request):
    type_ = request.GET.get("type", "")
    campus = request.GET.get("campus", "")
    kw = request.GET.get("kw", "").strip()

    qs = LostItem.objects.exclude(status=LostItem.STATUS_REMOVED)
    if type_:
        qs = qs.filter(item_type=type_)
    if campus:
        qs = qs.filter(campus__name=campus)
    if kw:
        qs = qs.filter(Q(title__contains=kw) | Q(desc__contains=kw) | Q(place__contains=kw))

    page = request.GET.get("page", 1)
    page_obj, num_pages, ranges = paginate_queryset(qs, page)
    campus_list = Campus.objects.filter(is_enabled=True)

    return render(request, "lostfound/list.html", {
        "items": page_obj,
        "page_obj": page_obj,
        "num_pages": num_pages,
        "ranges": ranges,
        "type": type_, "campus": campus, "kw": kw,
        "campus_list": campus_list,
    })
