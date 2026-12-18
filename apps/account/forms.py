"""账号表单：注册 / 登录。"""
from django import forms
from django.contrib.auth import authenticate

from .models import User


class RegisterForm(forms.Form):
    nickname = forms.CharField(label="账号昵称", max_length=20, min_length=2)
    password = forms.CharField(label="密码", min_length=6, widget=forms.PasswordInput)
    confirm = forms.CharField(label="确认密码", widget=forms.PasswordInput)

    def clean_nickname(self):
        name = self.cleaned_data["nickname"].strip()
        if User.objects.filter(nickname=name).exists():
            raise forms.ValidationError("该昵称已被使用")
        return name

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") and cleaned.get("confirm"):
            if cleaned["password"] != cleaned["confirm"]:
                raise forms.ValidationError("两次输入的密码不一致")
        return cleaned


class LoginForm(forms.Form):
    nickname = forms.CharField(label="昵称", max_length=20)
    password = forms.CharField(label="密码", widget=forms.PasswordInput)
    code = forms.CharField(label="图片验证码", max_length=5, min_length=4)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()

        # 1. 图形验证码校验（忽略大小写，60 秒内有效）
        code = (cleaned.get("code") or "").strip()
        session_code = self.request.session.get("image_code", "") if self.request else ""
        if code:
            if not session_code or code.upper() != session_code.upper():
                raise forms.ValidationError("验证码错误或已过期，请重新输入")

        # 2. 账号密码校验
        name = cleaned.get("nickname", "").strip()
        password = cleaned.get("password", "")
        if name and password:
            user = authenticate(nickname=name, password=password)
            if user is None:
                raise forms.ValidationError("账号或密码错误")
            if user.is_blocked:
                raise forms.ValidationError("账号已被限制，请联系管理员")
            cleaned["user"] = user
        return cleaned
