"""看板统计口径与后台权限测试（FR-DB-01/02/03，AC-DB-01/02/03）。"""
from datetime import date
from decimal import Decimal
from django.test import Client, TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem, Claim
from apps.market.models import Goods, Order
from apps.report.models import Report
from apps.dashboard import services


class DashboardStatsTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.owner = User.objects.create_user("dstats", "secret123")
        # 2 条已发布招领，其中 1 条已认领
        LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="在挂条目",
            category=self.category, desc="描述", event_date=date(2026, 1, 1),
            campus=self.campus, place="图书馆", contact="13800000041",
            status=LostItem.STATUS_OPEN,
        )
        claimed = LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_FOUND, title="已认领条目",
            category=self.category, desc="描述", event_date=date(2026, 1, 2),
            campus=self.campus, place="食堂", contact="13800000042",
            status=LostItem.STATUS_CLAIMED,
        )
        # 草稿不计入找回率分母
        LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="草稿条目",
            category=self.category, desc="草稿", event_date=date(2026, 1, 3),
            campus=self.campus, place="宿舍", contact="13800000043",
            status=LostItem.STATUS_DRAFT,
        )
        Claim.objects.create(
            item=claimed, applicant=self.owner, message="凭证",
            contact="13800000044", status=Claim.STATUS_PENDING,
        )
        # 商品：1 在售、1 成交
        Goods.objects.create(
            owner=self.owner, title="在售商品", category=self.category, desc="描述",
            price=Decimal("40.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="宿舍区", contact="13800000045", status=Goods.STATUS_ON,
        )
        Goods.objects.create(
            owner=self.owner, title="成交商品", category=self.category, desc="描述",
            price=Decimal("90.00"), condition=Goods.CONDITION_NEW, campus=self.campus,
            place="教学楼", contact="13800000046", status=Goods.STATUS_DEAL,
        )
        Order.objects.create(
            goods=Goods.objects.get(title="成交商品"), buyer=self.owner, seller=self.owner,
            amount=Decimal("90.00"), status=Order.STATUS_DEAL,
        )
        Order.objects.create(
            goods=Goods.objects.get(title="在售商品"), buyer=self.owner, seller=self.owner,
            amount=Decimal("40.00"), status=Order.STATUS_PENDING,
        )
        Report.objects.create(
            reporter=self.owner, target_type=Report.TARGET_GOODS, target_id=1,
            report_type="1", reason="待处理举报", status=Report.STATUS_PENDING,
        )

    def test_stats_match_raw_records(self):
        """AC-DB-01/02 看板数值与原始记录一致。"""
        stats = services.dashboard_stats()
        self.assertEqual(stats["lost_open"], 1)
        self.assertEqual(stats["lost_claimed"], 1)
        self.assertEqual(stats["goods_on"], 1)
        self.assertEqual(stats["goods_deal"], 1)
        self.assertEqual(stats["order_pending"], 1)
        self.assertEqual(stats["claim_pending"], 1)
        self.assertEqual(stats["report_pending"], 1)
        self.assertEqual(stats["user_total"], 1)
        # FR-DB-02：成交额与成交订单数
        self.assertEqual(stats["deal_order_count"], 1)
        self.assertEqual(stats["deal_amount"], Decimal("90.00"))
        # FR-DB-01：近 7 日发布趋势
        self.assertEqual(len(stats["trend"]), 7)

    def test_recovery_rate_excludes_draft(self):
        """AC-DB-03 找回率 = 已认领 / 已发布（排除草稿）。"""
        stats = services.dashboard_stats()
        self.assertEqual(stats["recovery"], 50.0)

    def test_empty_stats_no_division_error(self):
        """AC-DB-03 边界：无数据周期不除零，返回合法空态数值。"""
        Order.objects.all().delete()
        Claim.objects.all().delete()
        Report.objects.all().delete()
        Goods.objects.all().delete()
        LostItem.objects.all().delete()
        stats = services.dashboard_stats()
        self.assertEqual(stats["recovery"], 0)
        self.assertEqual(stats["lost_open"], 0)
        self.assertEqual(stats["goods_on"], 0)

    def test_dashboard_page_accessible_to_login(self):
        """登录用户可查看看板；普通用户不被 403 拦截。"""
        client = Client(); client.force_login(self.owner)
        resp = client.get("/dashboard/")
        self.assertEqual(resp.status_code, 200)
        # FR-DB-01/02：成交额、成交订单数、趋势区在页面呈现
        self.assertContains(resp, "成交额")
        self.assertContains(resp, "成交订单数")
        self.assertContains(resp, "近 7 日发布趋势")
