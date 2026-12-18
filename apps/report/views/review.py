"""举报审核后台（RP-RP-02/03，仅管理员）。"""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from common.decorators import admin_required
from .. import services
from ..models import Report


@admin_required
def report_list(request):
    qs = Report.objects.all()
    status = request.GET.get("status", "")
    if status:
        qs = qs.filter(status=status)
    return render(request, "report/list.html", {"reports": qs, "status": status})


@admin_required
def take_view(request, pk):
    report = get_object_or_404(Report, pk=pk)
    if request.method == "POST":
        try:
            services.take_report(report, request.user)
            messages.success(request, "已受理，进入审核中")
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect("/admin/reports/")


@admin_required
def handle_view(request, pk):
    report = get_object_or_404(Report, pk=pk)
    if request.method == "POST":
        outcome = request.POST.get("outcome", "")
        note = request.POST.get("note", "").strip()
        penalty_level = request.POST.get("penalty_level", "")
        try:
            services.handle_report(report, request.user, outcome, note, penalty_level)
            messages.success(request, "处理完成")
        except ValueError as exc:
            messages.error(request, str(exc))
    return redirect("/admin/reports/")
