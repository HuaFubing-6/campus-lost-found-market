"""招领发布表单。"""
from django import forms

from common.widgets import MultipleFileInput
from .models import Campus, Category, LostItem


class LostItemForm(forms.Form):
    item_type = forms.ChoiceField(label="条目类型", choices=LostItem.TYPE_CHOICES)
    title = forms.CharField(label="标题", max_length=30)
    category = forms.ModelChoiceField(label="分类", queryset=Category.objects.filter(is_enabled=True))
    desc = forms.CharField(label="描述", max_length=300, widget=forms.Textarea)
    event_date = forms.DateField(label="丢失/拾获日期")
    campus = forms.ModelChoiceField(label="校区", queryset=Campus.objects.filter(is_enabled=True))
    place = forms.CharField(label="具体地点", max_length=50)
    contact = forms.CharField(label="联系方式", max_length=50)
    reward = forms.CharField(label="酬谢说明（可选）", max_length=100, required=False)
    images = forms.FileField(label="图片（可选）", required=False, widget=MultipleFileInput)

    def clean_contact(self):
        from common.validators import validate_contact
        return validate_contact(self.cleaned_data["contact"])

    def clean_event_date(self):
        from django.utils import timezone
        d = self.cleaned_data["event_date"]
        if d > timezone.now().date():
            raise forms.ValidationError("日期不能晚于今天")
        return d
