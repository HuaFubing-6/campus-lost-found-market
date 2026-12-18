"""图形验证码接口（FR-AU-01 登录校验）。"""
from django.http import HttpResponse

from common.check_code import check_code, encode_png


def image_code(request):
    """生成验证码图片：验证码字符串写入 session（60 秒有效），返回 PNG。"""
    img, code = check_code()
    request.session["image_code"] = code
    request.session.set_expiry(60)
    return HttpResponse(encode_png(img), content_type="image/png")
