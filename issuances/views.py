"""Журнал выдач, карточки и статистика через Django ORM."""
import re
from contextlib import nullcontext

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, F, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_http_methods, require_POST

from equipment.models import Equipment

from .forms import (
    ISSUANCE_SORTS,
    IssuanceFilterForm,
    IssuanceForm,
    IssuanceStatisticsForm,
)
from .models import Employee, Issuance

ISSUANCES_PER_PAGE = 10
STATUS_TABS = [
    ("", "Все выдачи"),
    (Issuance.Status.ACTIVE, "Активные выдачи"),
    (Issuance.Status.CANCELLED, "Отменённые"),
    (Issuance.Status.COMPLETED, "Возвращённые"),
]


def issuance_list(request):
    """Показать отсортированную страницу выдач по заданным фильтрам."""
    params = request.GET.copy()
    params.setdefault("sort", "newest")
    legacy_active = params.get("active") == "1"
    if legacy_active:
        params.setdefault("status", Issuance.Status.ACTIVE)
    form = IssuanceFilterForm(params)
    issuances = []
    page = None
    if form.is_valid():
        filters = form.cleaned_data
        rows = Issuance.objects.all()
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
        rows = rows.annotate(
            equipment_name=F("equipment__name"),
            employee_name=F("employee__name"),
        ).values(
            "id", "issue_date", "status", "equipment_name", "employee_name"
        ).order_by(*ISSUANCE_SORTS[filters["sort"]])
        page = Paginator(rows, ISSUANCES_PER_PAGE).get_page(
            request.GET.get("page")
        )
        issuances = list(page.object_list)
        for row in issuances:
            row["status_label"] = Issuance.Status(row["status"]).label
    return render(
        request,
        "issuances/issuance_list.html",
        {
            "issuances": issuances,
            "page_obj": page,
            "selected_status": form.cleaned_data.get("status", ""),
            "status_tabs": STATUS_TABS,
            "form": form,
        },
    )


def issuance_detail(request, issuance_id):
    """Показать карточку выдачи или ответ 404."""
    try:
        issuance = Issuance.objects.select_related(
            "equipment", "employee"
        ).get(pk=issuance_id)
    except Issuance.DoesNotExist:
        issuance = None
    return render(
        request,
        "issuances/issuance_detail.html",
        {"issuance": issuance},
        status=404 if issuance is None else 200,
    )


@require_http_methods(["GET", "POST"])
def issuance_form(request, issuance_id=None):
    """Создать или изменить активную выдачу через одну форму."""
    is_post = request.method == "POST"
    # На SQLite транзакция начинается с резерва записи до проверки занятости.
    with transaction.atomic() if is_post else nullcontext():
        issuance = None
        if issuance_id is not None:
            issuance = get_object_or_404(
                Issuance.objects.active(), pk=issuance_id
            )
        form = IssuanceForm(
            request.POST if is_post else None,
            instance=issuance,
            initial={"issue_date": localdate()} if issuance is None else None,
        )
        if is_post and form.is_valid():
            saved = form.save()
            message = "Изменения сохранены." if issuance else "Выдача создана."
            messages.success(request, message)
            return redirect("issuances:detail", issuance_id=saved.pk)
    return render(
        request, "issuances/issuance_form.html",
        {"form": form, "issuance": issuance},
    )


@require_POST
def issuance_cancel(request, issuance_id):
    """Отменить активную выдачу с сохранением записи в журнале."""
    issuance = get_object_or_404(Issuance.objects.active(), pk=issuance_id)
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
