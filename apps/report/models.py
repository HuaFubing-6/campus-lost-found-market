"""举报模型（RP-RP）。目标为通用外键式 target_type + target_id。"""
from django.conf import settings
from django.db import models


class Report(models.Model):
    TARGET_LOST = 1
    TARGET_GOODS = 2
    TARGET_CHOICES = ((TARGET_LOST, "招领条目"), (TARGET_GOODS, "商品"))

    TYPE_FALSE = 1
    TYPE_VIOLATION = 2
    TYPE_SCAM = 3
    TYPE_OTHER = 4
    TYPE_CHOICES = (
        (TYPE_FALSE, "不实信息"),
        (TYPE_VIOLATION, "违规物品"),
        (TYPE_SCAM, "疑似诈骗"),
        (TYPE_OTHER, "其他"),
    )

    STATUS_PENDING = 1
    STATUS_REVIEWING = 2
    STATUS_UPHELD = 3
    STATUS_REJECTED = 4
    STATUS_HANDLED = 5
    STATUS_CHOICES = (
        (STATUS_PENDING, "待处理"),
        (STATUS_REVIEWING, "审核中"),
        (STATUS_UPHELD, "成立"),
        (STATUS_REJECTED, "不成立"),
        (STATUS_HANDLED, "已处置"),
    )

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="举报人", related_name="reports",
    )
    target_type = models.SmallIntegerField("目标类型", choices=TARGET_CHOICES)
    target_id = models.IntegerField("目标ID")
    report_type = models.SmallIntegerField("举报类型", choices=TYPE_CHOICES)
    reason = models.TextField("举报理由", max_length=300)
    contact = models.CharField("联系方式", max_length=50, blank=True, default="")
    status = models.SmallIntegerField("状态", choices=STATUS_CHOICES, default=STATUS_PENDING)
    handler = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name="处理人",
    )
    handle_note = models.TextField("处理备注", max_length=300, blank=True, default="")
    create_time = models.DateTimeField("提交时间", auto_now_add=True)
    handle_time = models.DateTimeField("处理时间", null=True, blank=True)

    class Meta:
        verbose_name = "举报"
        verbose_name_plural = "举报"
        indexes = [
            models.Index(fields=["target_type", "target_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["create_time"]),
        ]
        ordering = ["-create_time"]

    def __str__(self):
        return f"举报#{self.id} 类型{self.get_report_type_display()}"
