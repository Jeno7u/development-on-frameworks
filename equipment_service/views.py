"""Общие настройки классовых представлений."""
from django.http import Http404
from django.views.generic import DetailView


class DataMixin:
    """Единый заголовок и настройки постраничного вывода."""

    title_page = None
    paginate_by = 10

    def get_title(self):
        return self.title_page

    def get_mixin_context(self, context):
        context["title"] = self.get_title()
        return context

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(super().get_context_data(**kwargs))

    def paginate_queryset(self, queryset, page_size):
        """Сохранить поведение журнала при некорректном номере страницы."""
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        number = self.kwargs.get(self.page_kwarg) or self.request.GET.get(
            self.page_kwarg
        )
        page = paginator.get_page(number)
        return paginator, page, page.object_list, page.has_other_pages()


class DetailPageView(DataMixin, DetailView):
    """Отрисовать собственный шаблон карточки при отсутствии объекта."""

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            self.object = None
            context = self.get_context_data(**{self.context_object_name: None})
            return self.render_to_response(context, status=404)
