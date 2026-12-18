"""二手商品发布表单。"""
from django import forms

from common.widgets import MultipleFileInput
from apps.lostfound.models import Campus, Category
from .models import Goods


class GoodsForm(forms.Form):
    title = forms.CharField(label="标题", max_length=30)
    category = forms.ModelChoiceField(
        label="分类", queryset=Category.objects.filter(is_enabled=True, scope__in=(Category.SCOPE_GOODS, Category.SCOPE_BOTH))
    )
    desc = forms.CharField(label="描述", max_length=300, widget=forms.Textarea)
    price = forms.DecimalField(label="价格（元）", min_value=0, max_digits=10, decimal_places=2)
    condition = forms.ChoiceField(label="成色", choices=Goods.CONDITION_CHOICES)
    campus = forms.ModelChoiceField(label="校区", queryset=Campus.objects.filter(is_enabled=True))
    place = forms.CharField(label="交易地点", max_length=50)
    contact = forms.CharField(label="联系方式", max_length=50)
    images = forms.FileField(label="图片（可选）", required=False, widget=MultipleFileInput)

    def clean_contact(self):
        from common.validators import validate_contact
        return validate_contact(self.cleaned_data["contact"])
