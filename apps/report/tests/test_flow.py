"""举报提交与审核处置测试（FR-RP-01~04，AC-RP-01~04）。"""
from datetime import date
from decimal import Decimal
from django.test import Client, TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem
from apps.market.models import Goods
from apps.report.models import Report
from apps.report import services


class ReportSubmitTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.user = User.objects.create_user("reporter", "secret123")
        self.client = Client(); self.client.force_login(self.user)
        self.item = LostItem.objects.create(
            owner=User.objects.create_user("itemowner", "secret123"),
            item_type=LostItem.TYPE_LOST, title="待举报条目", category=self.category,
            desc="描述", event_date=date(2026, 1, 1), campus=self.campus,
            place="图书馆", contact="13800000031",
        )

    def test_submit_report_success(self):
        """AC-RP-01 登录用户可提交举报。"""
        resp = self.client.post(f"/report/{Report.TARGET_LOST}/{self.item.id}/", {
            "report_type": "3", "reason": "疑似诈骗", "contact": "13800000032",
        })
        self.assertEqual(resp.status_code, 302)
        report = Report.objects.first()
        self.assertEqual(report.target_type, Report.TARGET_LOST)
        self.assertEqual(report.status, Report.STATUS_PENDING)

    def test_anonymous_cannot_report(self):
        """AC-RP-01 异常：未登录不可举报。"""
        resp = Client().post(f"/report/{Report.TARGET_LOST}/{self.item.id}/", {
            "report_type": "1", "reason": "不实",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Report.objects.count(), 0)

    def test_empty_reason_rejected(self):
        """AC-RP-01 异常：举报理由为空不可提交（视图层校验后重定向）。"""
        resp = self.client.post(f"/report/{Report.TARGET_LOST}/{self.item.id}/", {
            "report_type": "1", "reason": "",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(Report.objects.count(), 0)

    def test_report_nonexistent_target_rejected(self):
        """服务层拦截不存在/已下架目标。"""
        with self.assertRaises(ValueError):
            services.submit_report(self.user, Report.TARGET_LOST, 99999, "1", "理由")


class ReportReviewTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user("adminrp", "secret123", role=User.ROLE_ADMIN)
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.seller = User.objects.create_user("gowner", "secret123")
        self.goods = Goods.objects.create(
            owner=self.seller, title="待举报商品", category=self.category, desc="描述",
            price=Decimal("60.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="宿舍区", contact="13800000033",
        )
        self.report = services.submit_report(
            User.objects.create_user("rp2", "secret123"), Report.TARGET_GOODS,
            self.goods.id, "2", "违规物品",
        )
        self.admin_client = Client(); self.admin_client.force_login(self.admin)

    def test_take_report(self):
        """AC-RP-02 受理后转审核中。"""
        services.take_report(self.report, self.admin)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, Report.STATUS_REVIEWING)
        self.assertEqual(self.report.handler, self.admin)

    def test_upheld_report_takes_down_goods(self):
        """AC-RP-03 成立联动下架商品、举报已处置。"""
        services.take_report(self.report, self.admin)
        services.handle_report(self.report, self.admin, "upheld", "核实违规")
        self.report.refresh_from_db(); self.goods.refresh_from_db()
        self.assertEqual(self.report.status, Report.STATUS_HANDLED)
        self.assertEqual(self.goods.status, Goods.STATUS_REMOVED)

    def test_upheld_report_penalizes_owner(self):
        """FR-RP-03 成立并联动封禁违规内容发布者，动作留痕。"""
        services.take_report(self.report, self.admin)
        services.handle_report(self.report, self.admin, "upheld", "违规商品", penalty_level="3")
        self.goods.refresh_from_db()
        self.seller.refresh_from_db()
        self.assertEqual(self.goods.status, Goods.STATUS_REMOVED)
        self.assertEqual(self.seller.penalty, User.PENALTY_PERM)

    def test_rejected_report_keeps_target(self):
        """AC-RP-03 边界：不成立则商品保留。"""
        services.take_report(self.report, self.admin)
        services.handle_report(self.report, self.admin, "rejected", "未发现违规")
        self.report.refresh_from_db(); self.goods.refresh_from_db()
        self.assertEqual(self.report.status, Report.STATUS_REJECTED)
        self.assertEqual(self.goods.status, Goods.STATUS_ON)

    def test_report_traceable(self):
        """AC-RP-04 举报可追溯举报人、审核人、结论与时间。"""
        services.take_report(self.report, self.admin)
        services.handle_report(self.report, self.admin, "rejected")
        self.report.refresh_from_db()
        self.assertIsNotNone(self.report.reporter)
        self.assertEqual(self.report.handler, self.admin)
        self.assertIsNotNone(self.report.handle_time)
        from common.models import AuditLog
        self.assertGreaterEqual(AuditLog.objects.filter(target_type="report").count(), 2)
