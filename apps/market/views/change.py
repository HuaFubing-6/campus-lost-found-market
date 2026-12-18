"""发布二手商品（FR-MK-01）。"""
from django.contrib import messages
from django.shortcuts import redirect, render

from common.decorators import login_required
from .. import services
from ..forms import GoodsForm


@login_required
def publish_view(request):
    if request.user.is_blocked:
        messages.error(request, "账号已被限制发布，请联系管理员")
        return redirect("/market/")
    if request.method == "POST":
        form = GoodsForm(request.POST, request.FILES)
        if form.is_valid():
            images = request.FILES.getlist("images")
            services.create_goods(request.user, form, images)
            messages.success(request, "发布成功，已进入商品列表")
            return redirect("/me/")
    else:
        form = GoodsForm()
    return render(request, "market/change.html", {"form": form, "mode": "publish"})
