"""Корневая маршрутизация Django-проекта."""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import LoginView, LogoutView
from users.forms import LoginForm
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", LoginView.as_view(
        authentication_form=LoginForm,
        extra_context={"site_name": "Сервис учета оборудования"},
    ), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("accounts/", include("users.urls")),
    path("", include("homepage.urls")),
    path("equipment/", include("equipment.urls")),
    path("issuances/", include("issuances.urls")),
]

handler404 = "homepage.views.page_not_found"
handler403 = "homepage.views.permission_denied"

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
    )

if settings.ENABLE_DEBUG_TOOLBAR:
    from debug_toolbar.toolbar import debug_toolbar_urls

    urlpatterns += debug_toolbar_urls()
