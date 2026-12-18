"""举报业务规则（RP-RP）。report 可调用 lostfound/market 的下架动作（依赖方向允许）。"""
from django.utils import timezone

from common.audit import write_audit
from apps.lostfound.models import LostItem
from apps.lostfound import services as lost_services
from apps.market.models import Goods
from apps.market import services as market_services
from .models import Report


def _target_exists(target_type, target_id):
    if target_type == Report.TARGET_LOST:
        return LostItem.objects.filter(pk=target_id).exists()
    if target_type == Report.TARGET_GOODS:
        return Goods.objects.filter(pk=target_id).exists()
    return False


def submit_report(reporter, target_type, target_id, report_type, reason, contact=""):
    if not _target_exists(target_type, target_id):
        raise ValueError("被举报内容不存在或已下架")
    report = Report.objects.create(
        reporter=reporter, target_type=target_type, target_id=target_id,
        report_type=report_type, reason=reason, contact=contact,
        status=Report.STATUS_PENDING,
    )
    write_audit(
        operator=reporter, action="report.submit", target_type="report", target_id=report.id,
        to_status=report.get_status_display(), note="提交举报",
    )
    return report


def take_report(report, admin):
    if report.status != Report.STATUS_PENDING:
        raise ValueError("该举报已被受理")
    report.status = Report.STATUS_REVIEWING
    report.handler = admin
    report.save(update_fields=["status", "handler"])
    write_audit(
        operator=admin, action="report.review", target_type="report", target_id=report.id,
        to_status=report.get_status_display(), note="受理举报",
    )
    return report


def handle_report(report, admin, outcome, note="", penalty_level=None):
    """outcome: upheld（成立）/ rejected（不成立）。

    成立联动下架被举报目标；可选 penalty_level 联动处罚违规内容发布者
    （FR-RP-03：违规用户可被封禁，仅管理员可解封 Q-10）。
    """
    if report.status not in (Report.STATUS_REVIEWING, Report.STATUS_PENDING):
        raise ValueError("该举报已处理完毕")
    if outcome == "upheld":
        report.status = Report.STATUS_UPHELD
        target_owner = None
        # 联动下架被举报目标
        if report.target_type == Report.TARGET_LOST:
            target = LostItem.objects.filter(pk=report.target_id).first()
            if target:
                lost_services.remove_item(target, admin, note)
                target_owner = target.owner
        elif report.target_type == Report.TARGET_GOODS:
            target = Goods.objects.filter(pk=report.target_id).first()
            if target:
                market_services.remove_goods(target, admin, note)
                target_owner = target.owner
        # 联动处罚违规内容发布者（警告 / 临时封禁 / 永久封禁）
        if penalty_level and str(penalty_level) not in ("", "0") and target_owner:
            from apps.account.services import apply_penalty
            apply_penalty(target_owner, admin, int(penalty_level), reason=note or "举报成立处置")
        report.status = Report.STATUS_HANDLED
    else:
        report.status = Report.STATUS_REJECTED
    report.handler = admin
    report.handle_note = note
    report.handle_time = timezone.now()
    report.save(update_fields=["status", "handler", "handle_note", "handle_time"])
    write_audit(
        operator=admin, action="report.handle", target_type="report", target_id=report.id,
        to_status=report.get_status_display(), note=note,
    )
    return report
