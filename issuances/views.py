"""Журнал выдач, карточки и формы."""
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, ListView, UpdateView

from equipment.models import Equipment
from equipment_service.views import DataMixin, DetailPageView

from .forms import (
    ISSUANCE_SORTS,
    IssuanceFilterForm,
    IssuanceForm,
    IssuanceStatisticsForm,
)
from .models import Employee, Issuance

STATUS_TABS = [
    ("", "Все выдачи"),
    (Issuance.Status.ACTIVE, "Активные выдачи"),
    (Issuance.Status.CANCELLED, "Отменённые"),
    (Issuance.Status.COMPLETED, "Возвращённые"),
]


def can_manage_issuance(user, owner_id):
    """Проверить владельца записи."""
    return user.is_authenticated and user.pk == owner_id


class IssuanceListView(LoginRequiredMixin, DataMixin, ListView):
    model = Issuance
    template_name = "issuances/issuance_list.html"
    context_object_name = "issuances"
    title_page = "Выдачи оборудования"
    ordering = ISSUANCE_SORTS["newest"]
    allow_empty = True
    extra_context = {"status_tabs": STATUS_TABS}

    def get_queryset(self):
        params = self.request.GET.copy()
        params.setdefault("sort", "newest")
        params.setdefault("status", Issuance.Status.ACTIVE)
        if params.get("active") == "1":
            params.setdefault("status", Issuance.Status.ACTIVE)
        self.filter_form = IssuanceFilterForm(params)
        if not self.filter_form.is_valid():
            return Issuance.objects.none()

        filters = self.filter_form.cleaned_data
        rows = Issuance.objects.filter(owner=self.request.user)
        if filters["status"] == Issuance.Status.ACTIVE:
            rows = rows.active()
        elif filters["status"]:
            rows = rows.filter(status=filters["status"])
        if filters["date"]:
            rows = rows.for_date(filters["date"])
        if filters["equipment"] is not None:
            rows = rows.filter(equipment_id=filters["equipment"])
        if filters["employee"] is not None:
            rows = rows.filter(employee_id=filters["employee"])
        if filters["q"]:
            pattern = re.escape(filters["q"])
            rows = rows.filter(
                Q(equipment__name__iregex=pattern)
                | Q(employee__name__iregex=pattern)
                | Q(employee__email__iregex=pattern)
            )
        return rows.annotate(
            equipment_name=F("equipment__name"),
            employee_name=F("employee__name"),
        ).values(
            "id", "issue_date", "status", "equipment_name", "employee_name",
            "owner_id",
        ).order_by(*self.get_ordering())

    def get_ordering(self):
        sort = self.filter_form.cleaned_data["sort"]
        return self.ordering if sort == "newest" else ISSUANCE_SORTS[sort]

    def get_paginate_by(self, queryset):
        if self.filter_form.is_valid():
            return super().get_paginate_by(queryset)
        return None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        rows = list(context["issuances"])
        for row in rows:
            row["status_label"] = Issuance.Status(row["status"]).label
            row["can_manage"] = (
                row["status"] == Issuance.Status.ACTIVE
                and can_manage_issuance(self.request.user, row["owner_id"])
            )
        context.update(
            issuances=rows,
            selected_status=self.filter_form.cleaned_data.get("status", ""),
            form=self.filter_form,
        )
        return context


class IssuanceDetailView(LoginRequiredMixin, DetailPageView):
    model = Issuance
    queryset = Issuance.objects.select_related("equipment", "employee")
    template_name = "issuances/issuance_detail.html"
    context_object_name = "issuance"
    pk_url_kwarg = "issuance_id"

    def get_queryset(self):
        return super().get_queryset().filter(owner=self.request.user)

    def get_title(self):
        if self.object is None:
            return "Выдача не найдена"
        return f"Выдача №{self.object.pk}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["can_manage"] = (
            self.object is not None
            and self.object.status == Issuance.Status.ACTIVE
            and can_manage_issuance(self.request.user, self.object.owner_id)
        )
        return context


class IssuanceFormMixin(DataMixin, LoginRequiredMixin):
    model = Issuance
    form_class = IssuanceForm
    template_name = "issuances/issuance_form.html"
    context_object_name = "issuance"
    http_method_names = ["get", "post", "head", "options"]
    success_message = ""

    def post(self, request, *args, **kwargs):
        # SQLite резервирует запись до получения объекта и проверки формы.
        with transaction.atomic():
            return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        return response

    def get_success_url(self):
        return reverse("issuances:detail", args=[self.object.pk])


class IssuanceCreateView(IssuanceFormMixin, CreateView):
    title_page = "Новая выдача"
    success_message = "Выдача создана."

    def get_initial(self):
        initial = super().get_initial()
        initial["issue_date"] = localdate()
        return initial

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class IssuanceUpdateView(IssuanceFormMixin, UpdateView):
    queryset = Issuance.objects.active()
    pk_url_kwarg = "issuance_id"
    success_message = "Изменения сохранены."

    def get_object(self, queryset=None):
        issuance = super().get_object(queryset)
        if not can_manage_issuance(self.request.user, issuance.owner_id):
            raise Http404
        return issuance

    def get_title(self):
        return f"Изменить выдачу №{self.object.pk}"


@login_required
@require_POST
@transaction.atomic
def issuance_cancel(request, issuance_id):
    """Отменить активную выдачу с сохранением записи в журнале."""
    issuance = get_object_or_404(Issuance.objects.active(), pk=issuance_id)
    if not can_manage_issuance(request.user, issuance.owner_id):
        raise Http404
    if not issuance.cancel():
        raise Http404
    messages.success(request, "Выдача отменена.")
    return redirect("issuances:detail", issuance_id=issuance.pk)


def issuance_statistics(request):
    """Показать общие итоги и группировки по оборудованию и сотрудникам."""
    form = IssuanceStatisticsForm(
        request.GET if "minimum" in request.GET else {"minimum": 1}
    )
    totals = Issuance.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(status=Issuance.Status.ACTIVE)),
        cancelled=Count("pk", filter=Q(status=Issuance.Status.CANCELLED)),
        completed=Count("pk", filter=Q(status=Issuance.Status.COMPLETED)),
    )
    equipment = (
        Equipment.objects.values("id", "slug", "inventory_number", "name")
        .annotate(issuance_count=Count("issuances"))
        .order_by("-issuance_count", "inventory_number", "pk")
    )
    employees = Employee.objects.none()
    if form.is_valid():
        employees = (
            Employee.objects.values("id", "name")
            .annotate(issuance_count=Count("issuances"))
            .filter(issuance_count__gte=form.cleaned_data["minimum"])
            .order_by("-issuance_count", "name", "pk")
        )
    return render(
        request,
        "issuances/issuance_statistics.html",
        {
            "totals": totals,
            "equipment": equipment,
            "employees": employees,
            "form": form,
        },
    )
