"""二手交易服务层规则与订单流转测试（FR-MK-03/04/05，AC-MK-03/04/05）。"""
from decimal import Decimal
from django.test import TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category
from apps.market.models import Goods, Order
from apps.market import services


class FakeForm:
    def __init__(self, cleaned_data):
        self.cleaned_data = cleaned_data


class OrderServiceTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.filter(scope__in=[Category.SCOPE_GOODS, Category.SCOPE_BOTH]).first()
        self.seller = User.objects.create_user("seller1", "secret123")
        self.buyer = User.objects.create_user("buyer1", "secret123")
        self.goods = services.create_goods(self.seller, FakeForm({
            "title": "二手台灯", "category": self.category, "desc": "护眼台灯",
            "price": Decimal("50.00"), "condition": Goods.CONDITION_9,
            "campus": self.campus, "place": "宿舍区", "contact": "13800000011",
        }))

    def test_order_snapshot_amount(self):
        """AC-MK-03 下单生成订单，金额按商品价快照，归属买卖双方正确。"""
        order = services.place_order(self.goods, self.buyer)
        self.assertEqual(order.amount, Decimal("50.00"))
        self.assertEqual(order.buyer, self.buyer)
        self.assertEqual(order.seller, self.seller)
        self.assertEqual(order.status, Order.STATUS_PENDING)

    def test_cannot_buy_own_goods(self):
        """AC-MK-03 异常：不可购买自己发布的商品。"""
        with self.assertRaises(ValueError):
            services.place_order(self.goods, self.seller)

    def test_order_only_when_on_sale(self):
        """AC-MK-03 异常：已成交/下架商品不可再下单。"""
        services.remove_goods(self.goods, self.seller)
        self.goods.refresh_from_db()
        with self.assertRaises(ValueError):
            services.place_order(self.goods, self.buyer)

    def test_confirm_order_deals(self):
        """AC-MK-04 卖家确认成交：订单已成交、商品已成交，记录时间。"""
        order = services.place_order(self.goods, self.buyer)
        services.confirm_order(order, self.seller)
        order.refresh_from_db(); self.goods.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_DEAL)
        self.assertEqual(self.goods.status, Goods.STATUS_DEAL)
        self.assertIsNotNone(order.confirm_time)

    def test_non_seller_cannot_confirm(self):
        order = services.place_order(self.goods, self.buyer)
        with self.assertRaises(PermissionError):
            services.confirm_order(order, self.buyer)

    def test_cancel_order(self):
        """AC-MK-04 成交前可由买家/卖家取消。"""
        order = services.place_order(self.goods, self.buyer)
        services.cancel_order(order, self.buyer)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCEL)
        self.assertIsNotNone(order.close_time)

    def test_non_participant_cannot_cancel(self):
        order = services.place_order(self.goods, self.buyer)
        stranger = User.objects.create_user("stranger", "secret123")
        with self.assertRaises(PermissionError):
            services.cancel_order(order, stranger)

    def test_remove_goods_leaves_trace(self):
        admin = User.objects.create_user("admin9", "secret123", role=User.ROLE_ADMIN)
        services.remove_goods(self.goods, admin, "违规")
        self.goods.refresh_from_db()
        self.assertEqual(self.goods.status, Goods.STATUS_REMOVED)
        from common.models import AuditLog
        self.assertTrue(AuditLog.objects.filter(action="goods.off_shelf", target_id=self.goods.id).exists())
