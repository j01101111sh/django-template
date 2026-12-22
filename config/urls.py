"""Root URL configuration."""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("", include("core.urls")),
    path("users/", include("accounts.urls")),
    path("notifications/", include("notifications.urls")),
    path("blog/", include("blog.urls", namespace="blog")),
]

# Custom Error Handlers
handler400 = "core.views.bad_request.bad_request"
handler403 = "core.views.permission_denied.permission_denied"
handler404 = "core.views.page_not_found.page_not_found"
handler500 = "core.views.server_error.server_error"
