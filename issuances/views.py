"""Веб-представления журнала и статистики выдач из SQLite."""
from contextlib import closing

from django.shortcuts import render

from db.database import QUERIES, get_connection

from .forms import IssuanceStatisticsForm


def issuance_list(request):
    """Показать журнал выдач или только открытые выдачи."""
    active_only = request.GET.get("active") == "1"
    query = "active_issuances" if active_only else "issuance_list"
    with closing(get_connection(read_only=True)) as connection:
        issuances = connection.execute(QUERIES[query]).fetchall()
    context = {
        "issuances": issuances,
        "active_only": active_only,
    }
    return render(
        request,
        "issuances/issuance_list.html",
        context,
    )


def issuance_detail(request, issuance_id):
    """Показать карточку выдачи или ответ 404."""
    with closing(get_connection(read_only=True)) as connection:
        issuance = connection.execute(
            QUERIES["issuance_detail"], (str(issuance_id),)
        ).fetchone()
    context = {
        "issuance": issuance,
    }
    return render(
        request,
        "issuances/issuance_detail.html",
        context,
        status=404 if issuance is None else 200,
    )


def issuance_statistics(request):
    """Показать общие итоги и группировки по оборудованию и сотрудникам."""
    form = IssuanceStatisticsForm(
        request.GET if "minimum" in request.GET else {"minimum": 1}
    )
    with closing(get_connection(read_only=True)) as connection:
        totals = connection.execute(QUERIES["issuance_totals"]).fetchone()
        equipment = connection.execute(
            QUERIES["issuances_by_equipment"]
        ).fetchall()
        employees = []
        if form.is_valid():
            employees = connection.execute(
                QUERIES["issuances_by_employee"],
                (form.cleaned_data["minimum"],),
            ).fetchall()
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
