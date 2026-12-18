"""提交举报（RP-RP-01）。"""
from django.contrib import messages
from django.shortcuts import redirect

from common.decorators import login_required
from .. import services


@login_required
def submit_view(request, target_type, target_id):
    if request.method == "POST":
        report_type = request.POST.get("report_type", "")
        reason = request.POST.get("reason", "").strip()
        contact = request.POST.get("contact", "").strip()
        if not reason:
            messages.error(request, "请填写举报理由")
        else:
            try:
                services.submit_report(
                    request.user, int(target_type), int(target_id),
                    report_type, reason, contact,
                )
                messages.success(request, "举报已提交，等待管理员审核")
            except ValueError as exc:
                messages.error(request, str(exc))
    # 回到原详情页
    if int(target_type) == 1:
        return redirect(f"/lost/{target_id}/")
    return redirect(f"/market/{target_id}/")
