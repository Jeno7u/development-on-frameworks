"""Журнал выдач, карточки и статистика через Django ORM."""
import re

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import render

from equipment.models import Equipment

from .forms import ISSUANCE_SORTS, IssuanceFilterForm, IssuanceStatisticsForm
from .models import Employee, Issuance

ISSUANCES_PER_PAGE = 10


def issuance_list(request):
    """Показать отсортированную страницу выдач по заданным фильтрам."""
    active_only = request.GET.get("active") == "1"
    params = request.GET.copy()
    params.setdefault("sort", "newest")
    form = IssuanceFilterForm(params)
    page = None
    if form.is_valid():
        filters = form.cleaned_data
        issuances = Issuance.objects.select_related("equipment", "employee")
        if active_only:
            issuances = issuances.exclude(is_returned=True)
        if filters["date"]:
            issuances = issuances.filter(issue_date=filters["date"])
        if filters["equipment"] is not None:
            issuances = issuances.filter(equipment_id=filters["equipment"])
        if filters["employee"] is not None:
            issuances = issuances.filter(employee_id=filters["employee"])
        if filters["q"]:
            pattern = re.escape(filters["q"])
            issuances = issuances.filter(
                Q(equipment__name__iregex=pattern)
                | Q(employee__name__iregex=pattern)
                | Q(employee__email__iregex=pattern)
            )
        issuances = issuances.order_by(*ISSUANCE_SORTS[filters["sort"]])
        page = Paginator(issuances, ISSUANCES_PER_PAGE).get_page(
            request.GET.get("page")
        )
    return render(
        request,
        "issuances/issuance_list.html",
        {
            "issuances": page.object_list if page is not None else [],
            "page_obj": page,
            "active_only": active_only,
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


def issuance_statistics(request):
    """Показать общие итоги и группировки по оборудованию и сотрудникам."""
    form = IssuanceStatisticsForm(
        request.GET if "minimum" in request.GET else {"minimum": 1}
    )
    totals = Issuance.objects.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(is_returned=False)),
        returned=Count("pk", filter=Q(is_returned=True)),
    )
    equipment = (
        Equipment.objects.values("id", "inventory_number", "name")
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
