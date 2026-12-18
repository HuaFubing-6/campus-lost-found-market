"""初始字典数据：校区与分类（数据契约 §4.1 / §4.2）。"""
from django.db import migrations


def seed_dict(apps, schema_editor):
    Campus = apps.get_model("lostfound", "Campus")
    Category = apps.get_model("lostfound", "Category")

    campuses = [("主校区", 1), ("东校区", 2), ("南校区", 3)]
    for name, sort in campuses:
        Campus.objects.get_or_create(name=name, defaults={"sort": sort})

    categories = [
        ("证件", 3), ("电子", 3), ("钥匙", 1), ("衣物/雨具", 1), ("生活用品", 3),
        ("书本", 3), ("电子数码", 2), ("书本教材", 2), ("出行", 2), ("运动器材", 2),
        ("其他", 3),
    ]
    for name, scope in categories:
        Category.objects.get_or_create(name=name, defaults={"scope": scope})


def unseed_dict(apps, schema_editor):
    Campus = apps.get_model("lostfound", "Campus")
    Category = apps.get_model("lostfound", "Category")
    Campus.objects.filter(name__in=["主校区", "东校区", "南校区"]).delete()
    Category.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("lostfound", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_dict, unseed_dict),
    ]
