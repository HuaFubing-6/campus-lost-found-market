"""二手商品与订单模型（FR-MK）。"""
from django.conf import settings
from django.db import models

from apps.lostfound.models import Campus, Category


class Goods(models.Model):
    CONDITION_NEW = 1
    CONDITION_9 = 2
    CONDITION_7 = 3
    CONDITION_USED = 4
    CONDITION_CHOICES = (
        (CONDITION_NEW, "全新"),
        (CONDITION_9, "九成新"),
        (CONDITION_7, "七成新"),
        (CONDITION_USED, "有使用痕迹"),
    )

    STATUS_ON = 1
    STATUS_DEAL = 2
    STATUS_CLOSED = 3
    STATUS_REMOVED = 4
    STATUS_CHOICES = (
        (STATUS_ON, "在售"),
        (STATUS_DEAL, "已成交"),
        (STATUS_CLOSED, "已关闭"),
        (STATUS_REMOVED, "已下架"),
    )

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="卖家", related_name="goods",
    )
    title = models.CharField("标题", max_length=30)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name="分类")
    desc = models.TextField("描述", max_length=300)
    price = models.DecimalField("价格", max_digits=10, decimal_places=2, default=0)
    condition = models.SmallIntegerField("成色", choices=CONDITION_CHOICES, default=CONDITION_9)
    campus = models.ForeignKey(Campus, on_delete=models.PROTECT, verbose_name="校区")
    place = models.CharField("交易地点", max_length=50)
    contact = models.CharField("联系方式", max_length=50)
    status = models.SmallIntegerField("状态", choices=STATUS_CHOICES, default=STATUS_ON)
    create_time = models.DateTimeField("发布时间", auto_now_add=True)
    update_time = models.DateTimeField("最近更新", auto_now=True)

    class Meta:
        verbose_name = "商品"
        verbose_name_plural = "商品"
        indexes = [
            models.Index(fields=["campus", "status", "price"]),
            models.Index(fields=["status"]),
            models.Index(fields=["price"]),
            models.Index(fields=["create_time"]),
        ]
        ordering = ["-create_time"]

    def __str__(self):
        return self.title


class GoodsImage(models.Model):
    goods = models.ForeignKey(Goods, on_delete=models.CASCADE, related_name="images", verbose_name="商品")
    image = models.ImageField("图片", upload_to="goods/", blank=True)
    sort = models.IntegerField("排序", default=1)

    class Meta:
        verbose_name = "商品图集"
        verbose_name_plural = "商品图集"


class Order(models.Model):
    STATUS_PENDING = 1
    STATUS_DEAL = 2
    STATUS_CANCEL = 3
    STATUS_CLOSED = 4
    STATUS_CHOICES = (
        (STATUS_PENDING, "待确认"),
        (STATUS_DEAL, "已成交"),
        (STATUS_CANCEL, "已取消"),
        (STATUS_CLOSED, "已关闭"),
    )

    goods = models.ForeignKey(Goods, on_delete=models.PROTECT, verbose_name="成交商品")
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="买家", related_name="buy_orders",
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        verbose_name="卖家", related_name="sell_orders",
    )
    amount = models.DecimalField("成交金额", max_digits=10, decimal_places=2)
    status = models.SmallIntegerField("状态", choices=STATUS_CHOICES, default=STATUS_PENDING)
    create_time = models.DateTimeField("下单时间", auto_now_add=True)
    confirm_time = models.DateTimeField("成交时间", null=True, blank=True)
    close_time = models.DateTimeField("关闭时间", null=True, blank=True)

    class Meta:
        verbose_name = "订单"
        verbose_name_plural = "订单"
        indexes = [
            models.Index(fields=["buyer", "status"]),
            models.Index(fields=["seller", "status"]),
            models.Index(fields=["status"]),
        ]
        ordering = ["-create_time"]

    def __str__(self):
        return f"订单#{self.id} - {self.goods.title}"
