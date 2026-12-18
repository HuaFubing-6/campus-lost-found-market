"""总路由分发。对齐 docs/03-接口契约.md。"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from apps.home.views import home_view

urlpatterns = [
    # 根路径：首页广场（最新招领 + 在售商品聚合）
    path("", home_view, name="home"),
    path("", include("apps.account.urls")),
    path("lost/", include("apps.lostfound.urls")),
    path("market/", include("apps.market.urls")),
    path("report/", include("apps.report.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("admin/", include("apps.dashboard.admin_urls")),
    path("admin/reports/", include("apps.report.review_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
