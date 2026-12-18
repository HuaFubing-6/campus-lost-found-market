"""认领申请与审批、条目关闭（FR-LF-03/04/06）。"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect

from common.decorators import login_required
from ..models import Claim, LostItem
from .. import services


@login_required
def apply_claim_view(request, pk):
    item = get_object_or_404(LostItem, pk=pk)
    if request.user.is_blocked:
        messages.error(request, "账号已被限制操作，请联系管理员")
        return redirect(f"/lost/{pk}/")
    if request.method == "POST":
        message = request.POST.get("message", "").strip()
        contact = request.POST.get("contact", "").strip()
        if not message or not contact:
            messages.error(request, "请填写认领说明与联系方式")
            return redirect(f"/lost/{pk}/")
        try:
            services.apply_claim(item, request.user, message, contact)
            messages.success(request, "认领申请已提交，等待发布人确认")
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect(f"/lost/{pk}/")


@login_required
def review_claim_view(request, claim_pk):
    claim = get_object_or_404(Claim, pk=claim_pk)
    if request.method == "POST":
        decision = request.POST.get("decision", "")
        note = request.POST.get("note", "").strip()
        try:
            services.review_claim(claim, request.user, decision, note)
            messages.success(request, "审批已提交")
        except PermissionError as exc:
            messages.error(request, str(exc))
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect(f"/lost/{claim.item_id}/")


@login_required
def close_view(request, pk):
    item = get_object_or_404(LostItem, pk=pk)
    if item.owner_id != request.user.id:
        messages.error(request, "仅条目发布人可关闭")
        return redirect(f"/lost/{pk}/")
    if request.method == "POST":
        services.close_item(item, request.user, request.POST.get("reason", ""))
        messages.success(request, "条目已关闭")
    return redirect(f"/lost/{pk}/")
