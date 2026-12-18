"""招领视图与流程测试（FR-LF-01/02/03，AC-LF-01/02/03，AC-GEN-01）。"""
from datetime import date
from django.test import Client, TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem


class LostListViewTests(TestCase):
    """FR-LF-02 组合检索与空态。"""

    def setUp(self):
        self.client = Client()
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.owner = User.objects.create_user("lowner", "secret123")
        LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="丢失校园卡",
            category=self.category, desc="蓝色卡套", event_date=date(2026, 1, 1),
            campus=self.campus, place="图书馆", contact="13800000001",
        )
        LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_FOUND, title="捡到钥匙串",
            category=self.category, desc="银色钥匙", event_date=date(2026, 1, 2),
            campus=self.campus, place="食堂", contact="13800000002",
        )

    def test_filter_by_type(self):
        resp = self.client.get("/lost/", {"type": "1"})
        self.assertEqual(resp.status_code, 200)
        titles = [i.title for i in resp.context["items"]]
        self.assertEqual(titles, ["丢失校园卡"])

    def test_filter_by_keyword(self):
        resp = self.client.get("/lost/", {"kw": "钥匙"})
        titles = [i.title for i in resp.context["items"]]
        self.assertEqual(titles, ["捡到钥匙串"])

    def test_empty_keyword_shows_empty_state(self):
        """AC-LF-02 边界：无匹配结果展示空态，不报错。"""
        resp = self.client.get("/lost/", {"kw": "不存在的物品xyz"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["items"]), 0)

    def test_removed_item_not_visible_to_public(self):
        """AC-LF-06 已下架条目不在普通用户列表。"""
        removed = LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="违规条目",
            category=self.category, desc="下架", event_date=date(2026, 1, 3),
            campus=self.campus, place="操场", contact="13800000003",
            status=LostItem.STATUS_REMOVED,
        )
        resp = self.client.get("/lost/")
        self.assertNotIn(removed, list(resp.context["items"]))


class LostPublishClaimTests(TestCase):
    """FR-LF-01/03 发布与认领流程。"""

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.owner = User.objects.create_user("powner", "secret123")
        self.buyer = User.objects.create_user("pbuyer", "secret123")
        self.owner_client = Client(); self.owner_client.force_login(self.owner)
        self.buyer_client = Client(); self.buyer_client.force_login(self.buyer)

    def test_anonymous_cannot_publish(self):
        """AC-GEN-01 未登录不可发布。"""
        resp = Client().get("/lost/publish/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp.url)

    def test_publish_success(self):
        """AC-LF-01 正常发布并入库。"""
        resp = self.owner_client.post("/lost/publish/", {
            "item_type": "1", "title": "丢失钱包", "category": self.category.id,
            "desc": "黑色钱包", "event_date": date(2026, 1, 4), "campus": self.campus.id,
            "place": "教学楼", "contact": "13800000004", "reward": "",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(LostItem.objects.filter(title="丢失钱包").exists())

    def test_publish_missing_required(self):
        """AC-LF-01 异常：必填缺失不可提交。"""
        resp = self.owner_client.post("/lost/publish/", {
            "item_type": "1", "title": "", "category": self.category.id,
            "desc": "", "event_date": "", "campus": self.campus.id,
            "place": "", "contact": "",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context["form"].is_valid())

    def test_claim_flow(self):
        """AC-LF-03 他人提交认领，发布人可见申请记录。"""
        item = LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="失物",
            category=self.category, desc="描述", event_date=date(2026, 1, 5),
            campus=self.campus, place="图书馆", contact="13800000005",
            status=LostItem.STATUS_OPEN,
        )
        resp = self.buyer_client.post(f"/lost/{item.id}/claim/", {
            "message": "可核对特征", "contact": "13800000006",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(item.claims.count(), 1)

    def test_detail_shows_audit_timeline(self):
        """AC-LF-05 详情页展示流转记录（操作人 + 动作 + 时间）。"""
        from common.models import AuditLog
        item = LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="时间线条目",
            category=self.category, desc="描述", event_date=date(2026, 1, 7),
            campus=self.campus, place="宿舍", contact="13800000009",
            status=LostItem.STATUS_OPEN,
        )
        AuditLog.objects.create(
            operator=self.owner, action="lost.publish",
            target_type="lost", target_id=item.id, to_status="认领中",
        )
        resp = Client().get(f"/lost/{item.id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["logs"]), 1)
        self.assertIn("发布招领", resp.content.decode())

    def test_cannot_claim_own_item(self):
        item = LostItem.objects.create(
            owner=self.owner, item_type=LostItem.TYPE_LOST, title="自有条目",
            category=self.category, desc="描述", event_date=date(2026, 1, 6),
            campus=self.campus, place="宿舍", contact="13800000007",
            status=LostItem.STATUS_OPEN,
        )
        resp = self.owner_client.post(f"/lost/{item.id}/claim/", {
            "message": "自测", "contact": "13800000008",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(item.claims.count(), 0)
