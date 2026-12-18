"""权限装饰器：登录校验与管理员校验（服务端二次鉴权）。"""
from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def login_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            next_url = request.get_full_path()
            return redirect(f"/login/?next={next_url}")
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("/login/?next=" + request.get_full_path())
        if not request.user.is_admin:
            raise PermissionDenied("仅管理员可执行该操作")
        return view_func(request, *args, **kwargs)
    return _wrapped
