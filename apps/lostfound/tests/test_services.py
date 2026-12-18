"""招领服务层规则与状态流转测试（FR-LF-03/04/05/06，AC-LF-03/04/05/06）。"""
from datetime import date
from django.test import TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem, Claim
from apps.lostfound import services


class FakeForm:
    """携带 cleaned_data 的最小表单替身，供服务层调用。"""
    def __init__(self, cleaned_data):
        self.cleaned_data = cleaned_data


class LostItemServiceTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.first()
        self.owner = User.objects.create_user("owner1", "secret123")
        self.other = User.objects.create_user("other1", "secret123")

    def _form_data(self, **over):
        data = dict(
            item_type=LostItem.TYPE_LOST, title="丢失校园卡", category=self.category,
            desc="蓝色卡套", event_date=date(2026, 1, 1), campus=self.campus,
            place="图书馆", contact="13800000001", reward="",
        )
        data.update(over)
        return data

    def test_create_item_opens_and_leaves_trace(self):
        """FR-LF-01 发布即认领中，并写留痕。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        self.assertEqual(item.status, LostItem.STATUS_OPEN)
        self.assertEqual(item.owner, self.owner)
        from common.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(action="lost.publish", target_id=item.id).exists())

    def test_cannot_claim_own_item(self):
        """AC-LF-03 不可认领自己发布的条目。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        with self.assertRaises(ValueError):
            services.apply_claim(item, self.owner, "凭证", "13800000002")

    def test_claim_only_when_open(self):
        """非认领中状态不可申请认领。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        services.close_item(item, self.owner)
        item.refresh_from_db()
        with self.assertRaises(ValueError):
            services.apply_claim(item, self.other, "凭证", "13800000002")

    def test_approve_claim_marks_claimed(self):
        """AC-LF-04 发布人通过：条目已认领、申请已通过，记录操作人与时间。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        claim = services.apply_claim(item, self.other, "卡内姓名可核对", "13800000002")
        services.review_claim(claim, self.owner, "approved")
        item.refresh_from_db(); claim.refresh_from_db()
        self.assertEqual(item.status, LostItem.STATUS_CLAIMED)
        self.assertEqual(claim.status, Claim.STATUS_APPROVED)
        self.assertIsNotNone(claim.review_time)
        self.assertEqual(claim.reviewer, self.owner)

    def test_reject_claim_keeps_item_open(self):
        """AC-LF-04 拒绝：申请已拒绝，条目保持认领中。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        claim = services.apply_claim(item, self.other, "凭证", "13800000002")
        services.review_claim(claim, self.owner, "rejected")
        item.refresh_from_db(); claim.refresh_from_db()
        self.assertEqual(claim.status, Claim.STATUS_REJECTED)
        self.assertEqual(item.status, LostItem.STATUS_OPEN)

    def test_non_owner_cannot_review(self):
        """AC-LF 异常：非发布人不可审批认领。"""
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        claim = services.apply_claim(item, self.other, "凭证", "13800000002")
        with self.assertRaises(PermissionError):
            services.review_claim(claim, self.other, "approved")

    def test_close_item(self):
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        services.close_item(item, self.owner, "无果")
        item.refresh_from_db()
        self.assertEqual(item.status, LostItem.STATUS_CLOSED)

    def test_remove_item_by_admin(self):
        """AC-LF-06 管理员下架条目并留痕。"""
        admin = User.objects.create_user("admin1", "secret123", role=User.ROLE_ADMIN)
        item = services.create_lost_item(self.owner, FakeForm(self._form_data()))
        services.remove_item(item, admin, "违规信息")
        item.refresh_from_db()
        self.assertEqual(item.status, LostItem.STATUS_REMOVED)
        from common.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(action="lost.remove", target_id=item.id).exists())
