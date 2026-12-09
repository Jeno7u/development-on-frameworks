from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from equipment_service.views import DataMixin
from .forms import ProfileForm, SignUpForm


class SignUpView(DataMixin, CreateView):
    form_class = SignUpForm
    template_name = "users/form.html"
    title_page = "Регистрация"
    success_url = reverse_lazy("users:signup_done")


class SignUpDoneView(DataMixin, TemplateView):
    template_name = "users/signup_done.html"
    title_page = "Регистрация завершена"


class ProfileView(DataMixin, LoginRequiredMixin, TemplateView):
    template_name = "users/profile.html"
    title_page = "Мой профиль"


class ProfileUpdateView(DataMixin, LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/form.html"
    title_page = "Изменить профиль"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user
