"""自定义表单控件：多文件上传。"""
from django.forms.widgets import FileInput


class MultipleFileInput(FileInput):
    """允许 multiple 属性的文件选择控件（配合 request.FILES.getlist 使用）。"""
    allow_multiple_selected = True
