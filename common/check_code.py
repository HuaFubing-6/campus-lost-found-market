"""图形验证码生成工具（Pillow）。

返回 `(PIL.Image, 验证码字符串)`，视图层再编码成 PNG 字节流返回浏览器。
字符集剔除易混淆的 0/O、1/I，兼顾可读性与可用性。
"""
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont, ImageFilter

# 剔除易混淆字符 0、O、1、I
_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _random_color():
    return (
        random.randint(60, 200),
        random.randint(60, 200),
        random.randint(60, 200),
    )


def _load_font(font_size):
    """加载字体，系统字体缺失时回退到 Pillow 内置位图字体。"""
    candidates = ["arial.ttf", "msyh.ttc", "DejaVuSans.ttf"]
    for name in candidates:
        try:
            return ImageFont.truetype(name, font_size)
        except OSError:
            continue
    return ImageFont.load_default()


def check_code(width=120, height=36, char_length=5, font_size=26):
    """生成一张带干扰点/线的验证码图片。

    :return: (image, code_string)
    """
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img, mode="RGB")
    font = _load_font(font_size)

    code = []
    for i in range(char_length):
        ch = random.choice(_CHARS)
        code.append(ch)
        h = random.randint(0, 4)
        draw.text([i * width / char_length + 6, h], ch, font=font, fill=_random_color())

    # 干扰点
    for _ in range(40):
        draw.point(
            [random.randint(0, width), random.randint(0, height)],
            fill=_random_color(),
        )

    # 干扰线
    for _ in range(5):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        draw.line((x1, y1, x2, y2), fill=_random_color())

    img = img.filter(ImageFilter.EDGE_ENHANCE_MORE)
    return img, "".join(code)


def encode_png(img):
    """把 PIL 图片编码成 PNG 字节流。"""
    stream = BytesIO()
    img.save(stream, "png")
    return stream.getvalue()
