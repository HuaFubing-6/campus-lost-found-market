"""注册 / 登录 / 退出（FR-AU-01）。"""
from django.contrib.auth import login, logout
from django.shortcuts import redirect, render
from django.contrib import messages

from ..forms import LoginForm, RegisterForm
from ..models import User


def register_view(request):
    if request.user.is_authenticated:
        return redirect("/me/")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            user = User.objects.create_user(
                nickname=data["nickname"], password=data["password"]
            )
            login(request, user)
            messages.success(request, "注册成功，已登录")
            return redirect("/me/")
    else:
        form = RegisterForm()
    return render(request, "account/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("/me/")
    next_url = request.GET.get("next", "/me/")
    if request.method == "POST":
        form = LoginForm(request.POST, request=request)
        if form.is_valid():
            login(request, form.cleaned_data["user"])
            messages.success(request, "登录成功")
            return redirect(next_url)
    else:
        form = LoginForm(request=request)
    return render(request, "account/login.html", {"form": form, "next_url": next_url})


def logout_view(request):
    logout(request)
    return redirect("/login/")
