"""账户路由。对齐接口契约 §账户 / §个人中心。"""
from django.urls import path

from .views import auth, captcha, profile

app_name = "account"

urlpatterns = [
    path("register/", auth.register_view, name="register"),
    path("login/", auth.login_view, name="login"),
    path("logout/", auth.logout_view, name="logout"),
    path("image/code/", captcha.image_code, name="image_code"),
    path("me/", profile.me_view, name="me"),
]
