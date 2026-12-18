"""全局模板上下文：登录态、角色与导航所需数据。"""


def nav_context(request):
    user = getattr(request, "user", None)
    is_admin = bool(user and user.is_authenticated and user.is_admin)
    return {
        "current_user": user if (user and user.is_authenticated) else None,
        "is_admin": is_admin,
        "active_path": request.path if hasattr(request, "path") else "",
    }
