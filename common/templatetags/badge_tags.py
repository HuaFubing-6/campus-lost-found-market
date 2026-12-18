"""模板过滤器：状态徽章样式映射，复用 common.helpers。"""
from django import template

from common import helpers

register = template.Library()

_MAPPINGS = {
    "lost": helpers.LOST_STATUS,
    "claim": helpers.CLAIM_STATUS,
    "goods": helpers.GOODS_STATUS,
    "order": helpers.ORDER_STATUS,
    "report": helpers.REPORT_STATUS,
}


@register.filter
def badge_class(status, kind):
    mapping = _MAPPINGS.get(kind, {})
    return helpers.badge(mapping, status)[1]


@register.filter
def badge_label(status, kind):
    mapping = _MAPPINGS.get(kind, {})
    return helpers.badge(mapping, status)[0]
