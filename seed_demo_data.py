"""校园失物招领平台 · 演示示例数据种子脚本（幂等，可重复执行，不删除已有记录）。

用法（项目根目录）：
    D:\\python\\python.exe seed_demo_data.py

覆盖：用户、招领条目、认领申请、二手商品、订单、举报。
校区/分类字典沿用迁移 0002 已灌入的初始数据，按名称关联。
"""
import os
from datetime import timedelta

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "campus.settings")
django.setup()

from django.utils import timezone

from apps.account.models import User
from apps.lostfound.models import Campus, Category, LostItem, Claim
from apps.market.models import Goods, Order
from apps.report.models import Report

DEMO_PWD = "123456"
today = timezone.now()


def _day(n):
    return (today - timedelta(days=n)).date()


def get_or_create_user(nickname, role=User.ROLE_USER, admin=False):
    user, _ = User.objects.get_or_create(
        nickname=nickname,
        defaults={"role": role, "is_staff": admin, "is_superuser": admin},
    )
    user.set_password(DEMO_PWD)
    user.role = role
    if admin:
        user.is_staff = True
        user.is_superuser = True
    user.save(update_fields=["password", "role", "is_staff", "is_superuser"])
    return user


def main():
    # ---------- 1. 账号 ----------
    admin = get_or_create_user("admin01", User.ROLE_ADMIN, admin=True)
    u1 = get_or_create_user("user01", User.ROLE_USER)
    u2 = get_or_create_user("user02", User.ROLE_USER)
    # 保留此前已有的普通账号，重置为演示密码便于登录
    for name in ("student01",):
        try:
            u = User.objects.get(nickname=name)
            u.set_password(DEMO_PWD)
            u.save(update_fields=["password"])
        except User.DoesNotExist:
            pass

    campus_map = {c.name: c for c in Campus.objects.all()}
    cat_map = {c.name: c for c in Category.objects.all()}

    # ---------- 2. 招领条目 ----------
    # (标题, 类型, 分类, 校区, 地点, 描述, 状态, 负责人, 酬谢, 事件天数)
    lost_rows = [
        ("拾获一张校园卡", LostItem.TYPE_FOUND, "证件", "主校区", "图书馆三楼",
         "捡到一张校园卡，卡面姓名略模糊，凭学号或卡号核对后归还。",
         LostItem.STATUS_OPEN, u1, "归还后请饮一杯奶茶", 1),
        ("丢失黑色钱包", LostItem.TYPE_LOST, "生活用品", "东校区", "食堂二楼",
         "钱包内有身份证和学生证，捡到请站内联系，万分感谢。",
         LostItem.STATUS_OPEN, u2, "酬谢 50 元", 2),
        ("捡到一串钥匙", LostItem.TYPE_FOUND, "钥匙", "主校区", "实验楼门口",
         "钥匙共四把，含宿舍门禁钥匙，已临时收存。",
         LostItem.STATUS_CLAIMED, u1, "", 5),
        ("丢失蓝牙耳机", LostItem.TYPE_LOST, "电子", "南校区", "操场看台",
         "白色无线耳机盒，左耳指示灯正常，型号 AirPods 系列。",
         LostItem.STATUS_OPEN, User.objects.get(nickname="student01"), "", 3),
        ("拾获一本教材", LostItem.TYPE_FOUND, "书本", "主校区", "自习室",
         "《高等数学》上册，扉页有手写签名，已联系失主。",
         LostItem.STATUS_CLOSED, u2, "", 8),
        ("丢失折叠雨伞", LostItem.TYPE_LOST, "衣物/雨具", "东校区", "教学楼 B 座",
         "黑色折叠伞，挂在课桌旁，雨天急用。",
         LostItem.STATUS_CLAIMED, u1, "", 4),
        ("捡到充电宝", LostItem.TYPE_FOUND, "电子数码", "南校区", "宿舍区门口",
         "20000 毫安白色充电宝，品牌不详，认领需描述容量与接口。",
         LostItem.STATUS_OPEN, u2, "", 1),
        ("丢失近视眼镜", LostItem.TYPE_LOST, "生活用品", "主校区", "体育馆",
         "黑框近视眼镜，镜腿有轻微划痕，镜盒一并遗失。",
         LostItem.STATUS_CLOSED, User.objects.get(nickname="student01"), "", 10),
    ]

    lost_items = []
    for title, item_type, cat, campus, place, desc, status, owner, reward, days in lost_rows:
        item, created = LostItem.objects.get_or_create(
            title=title,
            defaults={
                "item_type": item_type,
                "category": cat_map[cat],
                "desc": desc,
                "event_date": _day(days),
                "campus": campus_map[campus],
                "place": place,
                "contact": "站内留言",
                "reward": reward,
                "status": status,
                "owner": owner,
            },
        )
        if not created:
            # 已有记录也补齐关键字段，避免早期数据缺字段
            item.item_type = item_type
            item.category = cat_map[cat]
            item.desc = desc
            item.campus = campus_map[campus]
            item.place = place
            item.reward = reward
            item.save(update_fields=["item_type", "category", "desc", "campus", "place", "reward"])
        lost_items.append(item)

    # ---------- 3. 认领申请 ----------
    # 已认领条目：一条已通过的申请
    claimed_item = next(i for i in lost_items if i.title == "捡到一串钥匙")
    Claim.objects.get_or_create(
        item=claimed_item, applicant=u2,
        defaults={
            "message": "钥匙是我的，四把含宿舍门禁，钥匙扣为蓝色。",
            "contact": "站内留言",
            "status": Claim.STATUS_APPROVED,
            "reviewer": claimed_item.owner,
            "review_time": today,
        },
    )
    # 认领中条目：一条待确认
    open_item = next(i for i in lost_items if i.title == "拾获一张校园卡")
    Claim.objects.get_or_create(
        item=open_item, applicant=u2,
        defaults={
            "message": "校园卡是我的，学号尾号 3210，卡面照片可核对。",
            "contact": "站内留言",
            "status": Claim.STATUS_PENDING,
        },
    )
    # 另一条待确认（学生申请钱包）
    wallet_item = next(i for i in lost_items if i.title == "丢失黑色钱包")
    Claim.objects.get_or_create(
        item=wallet_item, applicant=User.objects.get(nickname="student01"),
        defaults={
            "message": "钱包内身份证姓名可核对，附学生证照片。",
            "contact": "站内留言",
            "status": Claim.STATUS_PENDING,
        },
    )

    # ---------- 4. 二手商品 ----------
    # (标题, 分类, 校区, 地点, 描述, 价格, 成色, 状态, 卖家)
    goods_rows = [
        ("九成新高数教材（上下册）", "书本教材", "主校区", "图书馆旧书店旁",
         "无明显笔记，期末出，可面交。", 25.00, Goods.CONDITION_9, Goods.STATUS_ON, u1),
        ("二手自行车 变速", "出行", "东校区", "宿舍车棚",
         "骑了一年，刹车灵敏，带车锁，车架有掉漆。", 180.00, Goods.CONDITION_7, Goods.STATUS_ON, u2),
        ("闲置机械键盘 87 键", "电子数码", "南校区", "实验楼",
         "青轴，敲击手感清脆，换设备后出。", 120.00, Goods.CONDITION_9, Goods.STATUS_DEAL, u1),
        ("羽毛球拍 入门款", "运动器材", "主校区", "体育馆",
         "碳素拍，拉线 24 磅，配手胶和拍套。", 60.00, Goods.CONDITION_USED, Goods.STATUS_ON, u2),
        ("计算器 卡西欧 FX-82", "电子数码", "东校区", "教学楼",
         "考研用，功能完好，附说明书。", 35.00, Goods.CONDITION_9, Goods.STATUS_DEAL,
         User.objects.get(nickname="student01")),
        ("帆布双肩包", "生活用品", "主校区", "食堂门口",
         "大容量，拉链顺滑，颜色卡其，已清洗。", 45.00, Goods.CONDITION_7, Goods.STATUS_CLOSED, u1),
        ("台灯 LED 可折叠", "电子数码", "南校区", "宿舍",
         "三档调光，USB 供电，宿舍熄灯后可用。", 28.00, Goods.CONDITION_9, Goods.STATUS_ON, u2),
    ]

    goods_items = []
    for title, cat, campus, place, desc, price, condition, status, seller in goods_rows:
        goods, created = Goods.objects.get_or_create(
            title=title,
            defaults={
                "category": cat_map[cat],
                "desc": desc,
                "price": price,
                "condition": condition,
                "campus": campus_map[campus],
                "place": place,
                "contact": "站内留言",
                "status": status,
                "owner": seller,
            },
        )
        if not created:
            goods.category = cat_map[cat]
            goods.desc = desc
            goods.price = price
            goods.condition = condition
            goods.campus = campus_map[campus]
            goods.place = place
            goods.status = status
            goods.save(update_fields=["category", "desc", "price", "condition", "campus", "place", "status"])
        goods_items.append(goods)

    # ---------- 5. 订单 ----------
    # 已成交订单：对应已成交商品
    deal_goods = [g for g in goods_items if g.status == Goods.STATUS_DEAL]
    for idx, g in enumerate(deal_goods):
        buyer = u2 if idx % 2 == 0 else u1
        if Order.objects.filter(goods=g).exists():
            continue
        Order.objects.create(
            goods=g, buyer=buyer, seller=g.owner, amount=g.price,
            status=Order.STATUS_DEAL, confirm_time=today,
        )
    # 待确认订单：对应在售商品
    on_goods = [g for g in goods_items if g.status == Goods.STATUS_ON]
    for g in on_goods[:2]:
        if Order.objects.filter(goods=g).exists():
            continue
        Order.objects.create(
            goods=g, buyer=u2, seller=g.owner, amount=g.price,
            status=Order.STATUS_PENDING,
        )
    # 已取消订单
    if on_goods:
        g = on_goods[-1]
        if not Order.objects.filter(goods=g, status=Order.STATUS_CANCEL).exists():
            Order.objects.create(
                goods=g, buyer=u1, seller=g.owner, amount=g.price,
                status=Order.STATUS_CANCEL, close_time=today,
            )

    # ---------- 6. 举报 ----------
    pending_goods = next(g for g in goods_items if g.status == Goods.STATUS_ON)
    Reviewer = admin
    Report.objects.get_or_create(
        reporter=u2, target_type=Report.TARGET_GOODS, target_id=pending_goods.id,
        defaults={
            "report_type": Report.TYPE_SCAM,
            "reason": "价格明显低于行情，怀疑引流诈骗，要求先私下转账。",
            "contact": "站内留言",
            "status": Report.STATUS_PENDING,
        },
    )
    Report.objects.get_or_create(
        reporter=u1, target_type=Report.TARGET_LOST, target_id=lost_items[1].id,
        defaults={
            "report_type": Report.TYPE_FALSE,
            "reason": "描述信息与实际物品不符，疑似重复发布。",
            "contact": "站内留言",
            "status": Report.STATUS_REVIEWING,
            "handler": Reviewer,
        },
    )
    Report.objects.get_or_create(
        reporter=User.objects.get(nickname="student01"), target_type=Report.TARGET_GOODS,
        target_id=goods_items[0].id,
        defaults={
            "report_type": Report.TYPE_OTHER,
            "reason": "疑似违规商品，已提交管理员复核。",
            "contact": "站内留言",
            "status": Report.STATUS_REJECTED,
            "handler": Reviewer,
            "handle_note": "核实为正常二手教材，举报不成立。",
            "handle_time": today,
        },
    )

    # ---------- 汇总 ----------
    summary = {
        "User": User.objects.count(),
        "LostItem": LostItem.objects.count(),
        "Claim": Claim.objects.count(),
        "Goods": Goods.objects.count(),
        "Order": Order.objects.count(),
        "Report": Report.objects.count(),
    }
    print("=== 示例数据写入完成（幂等，未删除已有记录）===")
    for k, v in summary.items():
        print(f"  {k:<12} {v}")
    print("\n演示账号：admin01 / 123456（管理员）；user01 / 123456、user02 / 123456（普通用户）")


if __name__ == "__main__":
    main()
