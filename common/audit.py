"""留痕写入封装。所有关键动作经此写 AuditLog。"""
from common.models import AuditLog


def write_audit(*, operator, action, target_type, target_id,
                from_status="", to_status="", note=""):
    """记录一条操作留痕。

    :param operator: 操作人 User（可为 None，系统动作）
    :param action: AuditLog.ACTION_CHOICES 键
    :param target_type: AuditLog.TARGET_CHOICES 键
    :param target_id: 对象 ID
    """
    return AuditLog.objects.create(
        operator=operator if getattr(operator, "is_authenticated", False) else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        from_status=from_status or "",
        to_status=to_status or "",
        note=note or "",
    )
