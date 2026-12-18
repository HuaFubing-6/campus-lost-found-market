"""招领详情（FR-LF-03/04/05）。"""
from django.shortcuts import get_object_or_404, render

from common.models import AuditLog
from ..models import LostItem


def detail_view(request, pk):
    item = get_object_or_404(LostItem, pk=pk)
    # 下架条目仅本人或管理员可见
    if item.status == LostItem.STATUS_REMOVED:
        is_owner = request.user.is_authenticated and item.owner_id == request.user.id
        if not (is_owner or (request.user.is_authenticated and request.user.is_admin)):
            item = None
    logs = []
    if item is not None:
        logs = AuditLog.objects.filter(target_type="lost", target_id=pk)
    return render(request, "lostfound/detail.html", {"item": item, "logs": logs})
