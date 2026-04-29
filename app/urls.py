from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("book.urls")),
    path("users/", include("users.urls")),
    path("cart/", include("order.urls")),
    path("recommendations/", include("recommendations.urls")),
    path("staff/", include("staff_panel.urls")),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
