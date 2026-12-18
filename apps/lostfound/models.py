"""招领模块模型：校区/分类字典、招领条目、图集、认领申请（FR-LF）。"""
from django.conf import settings
from django.db import models


class Campus(models.Model):
    """校区字典（Q-11，管理员维护）。"""
    name = models.CharField("校区名称", max_length=30, unique=True)
    sort = models.IntegerField("排序", default=1)
    is_enabled = models.BooleanField("启用", default=True)

    class Meta:
        verbose_name = "校区"
        verbose_name_plural = "校区字典"
        ordering = ["sort", "id"]

    def __str__(self):
        return self.name


class Category(models.Model):
    """物品分类字典。"""
    SCOPE_LOST = 1
    SCOPE_GOODS = 2
    SCOPE_BOTH = 3
    SCOPE_CHOICES = (
        (SCOPE_LOST, "招领"),
        (SCOPE_GOODS, "商品"),
        (SCOPE_BOTH, "通用"),
    )

    name = models.CharField("分类名", max_length=30)
    scope = models.SmallIntegerField("适用范围", choices=SCOPE_CHOICES, default=SCOPE_BOTH)
    is_enabled = models.BooleanField("启用", default=True)

    class Meta:
        verbose_name = "分类"
        verbose_name_plural = "分类字典"
        ordering = ["id"]

    def __str__(self):
        return self.name


class LostItem(models.Model):
    TYPE_LOST = 1
    TYPE_FOUND = 2
    TYPE_CHOICES = ((TYPE_LOST, "失物"), (TYPE_FOUND, "拾获"))

    STATUS_DRAFT = 1
    STATUS_OPEN = 2
    STATUS_CLAIMED = 3
    STATUS_CLOSED = 4
    STATUS_REMOVED = 5
    STATUS_CHOICES = (
        (STATUS_DRAFT, "草稿"),
        (STATUS_OPEN, "认领中"),
        (STATUS_CLAIMED, "已认领"),
        (STATUS_CLOSED, "已关闭"),
        (STATUS_REMOVED, "已下架"),
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="发布人", related_name="lost_items",
    )
    item_type = models.SmallIntegerField("类型", choices=TYPE_CHOICES, default=TYPE_LOST)
    title = models.CharField("标题", max_length=30)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="分类")
    desc = models.TextField("描述", max_length=300)
    event_date = models.DateField("丢失/拾获日期")
    campus = models.ForeignKey(Campus, on_delete=models.PROTECT, verbose_name="校区")
    place = models.CharField("具体地点", max_length=50)
    contact = models.CharField("联系方式", max_length=50)
    reward = models.CharField("酬谢说明", max_length=100, blank=True, default="")
    status = models.SmallIntegerField("状态", choices=STATUS_CHOICES, default=STATUS_DRAFT)
    create_time = models.DateTimeField("发布时间", auto_now_add=True)
    update_time = models.DateTimeField("最近更新", auto_now=True)

    class Meta:
        verbose_name = "招领条目"
        verbose_name_plural = "招领条目"
        indexes = [
            models.Index(fields=["campus", "status", "item_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["create_time"]),
        ]
        ordering = ["-create_time"]

    def __str__(self):
        return self.title


class LostItemImage(models.Model):
    item = models.ForeignKey(LostItem, on_delete=models.CASCADE, related_name="images", verbose_name="条目")
    image = models.ImageField("图片", upload_to="lost/", blank=True)
    sort = models.IntegerField("排序", default=1)

    class Meta:
        verbose_name = "招领图集"
        verbose_name_plural = "招领图集"


class Claim(models.Model):
    STATUS_PENDING = 1
    STATUS_APPROVED = 2
    STATUS_REJECTED = 3
    STATUS_CHOICES = (
        (STATUS_PENDING, "待确认"),
        (STATUS_APPROVED, "已通过"),
        (STATUS_REJECTED, "已拒绝"),
    )

    item = models.ForeignKey(LostItem, on_delete=models.CASCADE, related_name="claims", verbose_name="条目")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="认领人", related_name="claims",
    )
    message = models.TextField("认领说明/凭证", max_length=300)
    contact = models.CharField("联系方式", max_length=50)
    status = models.SmallIntegerField("状态", choices=STATUS_CHOICES, default=STATUS_PENDING)
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name="审批人",
    )
    create_time = models.DateTimeField("申请时间", auto_now_add=True)
    review_time = models.DateTimeField("审批时间", null=True, blank=True)

    class Meta:
        verbose_name = "认领申请"
        verbose_name_plural = "认领申请"
        ordering = ["-create_time"]

    def __str__(self):
        return f"认领#{self.id} - {self.item.title}"
