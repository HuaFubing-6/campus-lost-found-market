"""横切留痕模型 AuditLog（NFR-01）。"""
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """关键动作留痕：操作人、动作、对象、前后状态、时间。"""

    ACTION_CHOICES = (
        ("lost.publish", "发布招领"),
        ("lost.close", "关闭条目"),
        ("lost.remove", "下架条目"),
        ("claim.apply", "提交认领"),
        ("claim.review", "审批认领"),
        ("goods.publish", "发布商品"),
        ("goods.off_shelf", "下架商品"),
        ("order.create", "创建订单"),
        ("order.confirm", "确认成交"),
        ("order.close", "关闭订单"),
        ("report.submit", "提交举报"),
        ("report.review", "审核举报"),
        ("report.handle", "处置举报"),
        ("user.penalty", "处罚/封禁"),
        ("user.unblock", "解封"),
    )

    TARGET_CHOICES = (
        ("lost", "招领条目"),
        ("goods", "商品"),
        ("claim", "认领申请"),
        ("order", "订单"),
        ("report", "举报"),
        ("user", "用户"),
    )

    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="操作人",
    )
    action = models.CharField(max_length=40, choices=ACTION_CHOICES, verbose_name="动作")
    target_type = models.CharField(max_length=20, choices=TARGET_CHOICES, verbose_name="对象类型")
    target_id = models.IntegerField(verbose_name="对象 ID")
    from_status = models.CharField(max_length=20, blank=True, default="", verbose_name="动作前状态")
    to_status = models.CharField(max_length=20, blank=True, default="", verbose_name="动作后状态")
    note = models.CharField(max_length=200, blank=True, default="", verbose_name="备注/原因")
    create_time = models.DateTimeField(auto_now_add=True, verbose_name="操作时间")

    class Meta:
        verbose_name = "操作留痕"
        verbose_name_plural = "操作留痕"
        indexes = [
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["operator"]),
            models.Index(fields=["create_time"]),
        ]
        ordering = ["-create_time"]

    def __str__(self):
        return f"{self.action}#{self.target_id}@{self.create_time:%Y-%m-%d %H:%M}"
