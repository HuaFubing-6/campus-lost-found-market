"""发布招领（FR-LF-01）。"""
from django.contrib import messages
from django.shortcuts import redirect, render

from common.decorators import login_required
from ..forms import LostItemForm
from .. import services


@login_required
def publish_view(request):
    if request.user.is_blocked:
        messages.error(request, "账号已被限制发布，请联系管理员")
        return redirect("/lost/")
    if request.method == "POST":
        form = LostItemForm(request.POST, request.FILES)
        if form.is_valid():
            images = request.FILES.getlist("images")
            services.create_lost_item(request.user, form, images)
            messages.success(request, "发布成功，已进入招领列表")
            return redirect("/me/")
    else:
        form = LostItemForm()
    return render(request, "lostfound/change.html", {"form": form, "mode": "publish"})
