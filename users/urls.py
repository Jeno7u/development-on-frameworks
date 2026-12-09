from django.contrib.auth import views as auth
from django.urls import path

from . import views

app_name = "users"
urlpatterns = [
    path("signup/", views.SignUpView.as_view(), name="signup"),
    path("signup/done/", views.SignUpDoneView.as_view(), name="signup_done"),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path(
        "profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"
    ),
    path(
        "password/change/",
        auth.PasswordChangeView.as_view(
            template_name="users/form.html",
            success_url="/accounts/password/change/done/",
            extra_context={"title": "Изменить пароль"},
        ),
        name="password_change",
    ),
    path(
        "password/change/done/",
        auth.PasswordChangeDoneView.as_view(
            template_name="users/message.html",
            extra_context={
                "title": "Пароль изменён",
                "text": "Используйте новый пароль при следующем входе.",
            },
        ),
        name="password_change_done",
    ),
    path(
        "password/reset/",
        auth.PasswordResetView.as_view(
            template_name="users/form.html",
            email_template_name="users/reset_email.txt",
            subject_template_name="users/reset_subject.txt",
            success_url="/accounts/password/reset/done/",
            extra_context={"title": "Восстановить пароль"},
        ),
        name="password_reset",
    ),
    path(
        "password/reset/done/",
        auth.PasswordResetDoneView.as_view(
            template_name="users/message.html",
            extra_context={
                "title": "Проверьте почту",
                "text": "Если аккаунт существует, письмо со ссылкой "
                "восстановления сформировано.",
            },
        ),
        name="password_reset_done",
    ),
    path(
        "reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(
            template_name="users/form.html",
            success_url="/accounts/reset/complete/",
            extra_context={"title": "Новый пароль"},
        ),
        name="password_reset_confirm",
    ),
    path(
        "reset/complete/",
        auth.PasswordResetCompleteView.as_view(
            template_name="users/message.html",
            extra_context={
                "title": "Пароль восстановлен",
                "text": "Теперь можно войти с новым паролем.",
            },
        ),
        name="password_reset_complete",
    ),
]
