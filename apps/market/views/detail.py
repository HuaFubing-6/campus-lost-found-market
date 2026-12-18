"""商品详情（FR-MK-03/04）。"""
from django.shortcuts import get_object_or_404, render

from common.models import AuditLog
from ..models import Goods


def detail_view(request, pk):
    goods = get_object_or_404(Goods, pk=pk)
    if goods.status == Goods.STATUS_REMOVED:
        is_owner = request.user.is_authenticated and goods.owner_id == request.user.id
        if not (is_owner or (request.user.is_authenticated and request.user.is_admin)):
            goods = None
    logs = []
    if goods is not None:
        logs = AuditLog.objects.filter(target_type="goods", target_id=pk)
    return render(request, "market/detail.html", {"goods": goods, "logs": logs})
