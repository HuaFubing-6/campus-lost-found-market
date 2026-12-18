"""首页广场聚合测试（P-02）：最新招领 + 在售商品落地入口。"""
from datetime import date
from decimal import Decimal

from django.test import Client, TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem
from apps.market.models import Goods


class HomeViewTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.user = User.objects.create_user("homeowner", "secret123")
        LostItem.objects.create(
            owner=self.user, item_type=LostItem.TYPE_LOST, title="首页招领",
            category=self.category, desc="描述", event_date=date(2026, 1, 1),
            campus=self.campus, place="图书馆", contact="13800000051",
            status=LostItem.STATUS_OPEN,
        )
        Goods.objects.create(
            owner=self.user, title="首页商品", category=self.category, desc="描述",
            price=Decimal("20.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="宿舍", contact="13800000052", status=Goods.STATUS_ON,
        )

    def test_home_renders_aggregates(self):
        resp = Client().get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["latest_lost"]), 1)
        self.assertEqual(len(resp.context["latest_goods"]), 1)
        self.assertContains(resp, "首页招领")
        self.assertContains(resp, "首页商品")
