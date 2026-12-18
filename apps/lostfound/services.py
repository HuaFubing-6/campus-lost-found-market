"""招领业务规则与状态流转（FR-LF-03/04/05/06）。

状态变更只经本模块方法执行，并写 AuditLog 留痕。
"""
from django.utils import timezone

from common.audit import write_audit
from .models import Claim, LostItem, LostItemImage


def create_lost_item(owner, form, images=None):
    """发布招领条目，状态置为认领中，写留痕。"""
    data = form.cleaned_data
    item = LostItem.objects.create(
        owner=owner,
        item_type=data["item_type"],
        title=data["title"],
        category=data["category"],
        desc=data["desc"],
        event_date=data["event_date"],
        campus=data["campus"],
        place=data["place"],
        contact=data["contact"],
        reward=data.get("reward", ""),
        status=LostItem.STATUS_OPEN,
    )
    for idx, img in enumerate(images or []):
        LostItemImage.objects.create(item=item, image=img, sort=idx + 1)
    write_audit(
        operator=owner, action="lost.publish", target_type="lost", target_id=item.id,
        to_status=item.get_status_display(), note="发布招领",
    )
    return item


def close_item(item, operator, reason=""):
    """发布人关闭条目。"""
    if item.status not in (LostItem.STATUS_OPEN,):
        return False
    item.status = LostItem.STATUS_CLOSED
    item.save(update_fields=["status", "update_time"])
    write_audit(
        operator=operator, action="lost.close", target_type="lost", target_id=item.id,
        from_status="认领中",
        to_status=item.get_status_display(), note=reason,
    )
    return True


def remove_item(item, operator, note=""):
    """管理员抽检/举报触发下架条目。"""
    item.status = LostItem.STATUS_REMOVED
    item.save(update_fields=["status", "update_time"])
    write_audit(
        operator=operator, action="lost.remove", target_type="lost", target_id=item.id,
        to_status=item.get_status_display(), note=note,
    )
    return True


def apply_claim(item, applicant, message, contact):
    """提交认领申请；不可认领自己发布的条目。"""
    if item.owner_id == applicant.id:
        raise ValueError("不能认领自己发布的条目")
    if item.status != LostItem.STATUS_OPEN:
        raise ValueError("当前条目不可认领")
    claim = Claim.objects.create(
        item=item, applicant=applicant, message=message, contact=contact,
        status=Claim.STATUS_PENDING,
    )
    write_audit(
        operator=applicant, action="claim.apply", target_type="claim", target_id=claim.id,
        to_status=claim.get_status_display(), note=f"条目 {item.title}",
    )
    return claim


def review_claim(claim, reviewer, decision, note=""):
    """条目发布人审批认领申请。decision: approved / rejected。"""
    if claim.item.owner_id != reviewer.id:
        raise PermissionError("仅条目发布人可审批")
    if decision == "approved":
        claim.status = Claim.STATUS_APPROVED
        claim.item.status = LostItem.STATUS_CLAIMED
        claim.item.save(update_fields=["status", "update_time"])
    else:
        claim.status = Claim.STATUS_REJECTED
    claim.reviewer = reviewer
    claim.review_time = timezone.now()
    claim.save(update_fields=["status", "reviewer", "review_time"])
    write_audit(
        operator=reviewer, action="claim.review", target_type="claim", target_id=claim.id,
        to_status=claim.get_status_display(), note=note,
    )
    return claim
