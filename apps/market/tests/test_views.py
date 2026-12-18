"""二手商品视图与下单流程测试（FR-MK-01/02/03，AC-MK-01/02/03，AC-GEN-01）。"""
from decimal import Decimal
from django.test import Client, TestCase

from apps.account.models import User
from apps.lostfound.models import Campus, Category
from apps.market.models import Goods


class MarketListViewTests(TestCase):
    """FR-MK-02 组合检索（价格筛选仅作用于商品）。"""

    def setUp(self):
        self.client = Client()
        self.campus = Campus.objects.first()
        self.category = Category.objects.filter(scope__in=[Category.SCOPE_GOODS, Category.SCOPE_BOTH]).first()
        self.seller = User.objects.create_user("mowner", "secret123")
        Goods.objects.create(
            owner=self.seller, title="台灯", category=self.category, desc="护眼",
            price=Decimal("50.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="宿舍区", contact="13800000021",
        )
        Goods.objects.create(
            owner=self.seller, title="书包", category=self.category, desc="双肩包",
            price=Decimal("120.00"), condition=Goods.CONDITION_7, campus=self.campus,
            place="教学楼", contact="13800000022",
        )

    def test_price_range_filter(self):
        resp = self.client.get("/market/", {"price_min": "40", "price_max": "60"})
        titles = [g.title for g in resp.context["goods"]]
        self.assertEqual(titles, ["台灯"])

    def test_condition_filter(self):
        resp = self.client.get("/market/", {"condition": "3"})
        titles = [g.title for g in resp.context["goods"]]
        self.assertEqual(titles, ["书包"])

    def test_keyword_filter(self):
        resp = self.client.get("/market/", {"kw": "书包"})
        titles = [g.title for g in resp.context["goods"]]
        self.assertEqual(titles, ["书包"])

    def test_category_filter(self):
        """FR-MK-02 分类组合检索。"""
        cat_a = Category.objects.create(name="数码甲", scope=Category.SCOPE_GOODS)
        cat_b = Category.objects.create(name="文具乙", scope=Category.SCOPE_GOODS)
        Goods.objects.create(
            owner=self.seller, title="鼠标", category=cat_a, desc="d",
            price=Decimal("20.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="x", contact="13800000031",
        )
        Goods.objects.create(
            owner=self.seller, title="笔记本", category=cat_b, desc="d",
            price=Decimal("20.00"), condition=Goods.CONDITION_9, campus=self.campus,
            place="x", contact="13800000032",
        )
        resp = self.client.get("/market/", {"category": str(cat_a.id)})
        titles = [g.title for g in resp.context["goods"]]
        self.assertEqual(titles, ["鼠标"])

    def test_empty_result_empty_state(self):
        resp = self.client.get("/market/", {"kw": "不存在商品xyz"})
        self.assertEqual(len(resp.context["goods"]), 0)


class MarketPublishOrderTests(TestCase):

    def setUp(self):
        self.campus = Campus.objects.first()
        self.category = Category.objects.filter(scope__in=[Category.SCOPE_GOODS, Category.SCOPE_BOTH]).first()
        self.seller = User.objects.create_user("pseller", "secret123")
        self.buyer = User.objects.create_user("pbuyer2", "secret123")
        self.seller_client = Client(); self.seller_client.force_login(self.seller)
        self.buyer_client = Client(); self.buyer_client.force_login(self.buyer)

    def test_anonymous_cannot_publish_or_order(self):
        self.assertEqual(Client().get("/market/publish/").status_code, 302)

    def test_publish_success(self):
        resp = self.seller_client.post("/market/publish/", {
            "title": "二手键盘", "category": self.category.id, "desc": "机械键盘",
            "price": "80.00", "condition": "2", "campus": self.campus.id,
            "place": "宿舍区", "contact": "13800000023",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(Goods.objects.filter(title="二手键盘").exists())

    def test_invalid_price_rejected(self):
        """AC-MK-01 异常：价格非法不可提交。"""
        resp = self.seller_client.post("/market/publish/", {
            "title": "坏商品", "category": self.category.id, "desc": "描述",
            "price": "-10", "condition": "2", "campus": self.campus.id,
            "place": "宿舍", "contact": "13800000024",
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.context["form"].is_valid())

    def test_order_flow_and_own_goods_blocked(self):
        goods = Goods.objects.create(
            owner=self.seller, title="在售商品", category=self.category, desc="描述",
            price=Decimal("30.00"), condition=Goods.CONDITION_NEW, campus=self.campus,
            place="操场", contact="13800000025",
        )
        # 自己不可下单
        self.seller_client.post(f"/market/{goods.id}/order/")
        self.assertEqual(goods.order_set.count(), 0)
        # 买家下单
        resp = self.buyer_client.post(f"/market/{goods.id}/order/")
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(goods.order_set.count(), 1)

    def test_deal_goods_cannot_order_again(self):
        goods = Goods.objects.create(
            owner=self.seller, title="已成交商品", category=self.category, desc="描述",
            price=Decimal("30.00"), condition=Goods.CONDITION_NEW, campus=self.campus,
            place="操场", contact="13800000026", status=Goods.STATUS_DEAL,
        )
        self.buyer_client.post(f"/market/{goods.id}/order/")
        self.assertEqual(goods.order_set.count(), 0)
