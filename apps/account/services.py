"""账号处罚服务（FR-AU-03，仅管理员可处罚/解封）。"""
from django.utils import timezone

from common.audit import write_audit
from .models import User


def apply_penalty(target, actor, level, reason="", expire_at=None):
    target.penalty = level
    target.penalty_reason = reason
    if level == User.PENALTY_TEMP:
        target.expire_at = expire_at or (timezone.now() + timezone.timedelta(days=7))
    else:
        target.expire_at = None
    target.save(update_fields=["penalty", "penalty_reason", "expire_at"])
    write_audit(
        operator=actor, action="user.penalty", target_type="user", target_id=target.id,
        to_status=target.get_penalty_display(), note=reason,
    )
    return target


def unblock(target, actor):
    target.penalty = User.PENALTY_NONE
    target.penalty_reason = ""
    target.expire_at = None
    target.save(update_fields=["penalty", "penalty_reason", "expire_at"])
    write_audit(
        operator=actor, action="user.unblock", target_type="user", target_id=target.id,
        to_status=target.get_penalty_display(), note="解封",
    )
    return target
