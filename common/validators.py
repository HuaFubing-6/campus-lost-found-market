"""公共字段校验。"""
import re

from django.core.exceptions import ValidationError

CONTACT_RE = re.compile(r"^[0-9A-Za-z_\-@\.]{5,50}$")


def validate_contact(value):
    """联系方式：手机号 / 邮箱 / 微信号，5~50 位。"""
    if not value or not CONTACT_RE.match(value.strip()):
        raise ValidationError("联系方式格式不正确")
    return value.strip()


def validate_price(value):
    """价格：非负数字，最多两位小数。"""
    try:
        price = float(value)
    except (TypeError, ValueError):
        raise ValidationError("价格须为数字")
    if price < 0:
        raise ValidationError("价格不能为负数")
    return round(price, 2)


def validate_image_ext(name, allowed):
    """校验图片扩展名。"""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in allowed:
        raise ValidationError("仅支持 jpg / png 图片")
    return ext
