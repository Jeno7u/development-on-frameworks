# Сервис учета рабочего оборудования

Учебное приложение на Python и Django для учета оборудования и его выдачи
сотрудникам. В ПР9 веб-версия перешла на Django ORM. Консольная версия ПР3
работает с исходными JSON-файлами.

## Запуск

```bash
git clone -b pr9-django-orm https://github.com/Jeno7u/development-on-frameworks.git
cd development-on-frameworks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py import_pr7_data
python manage.py runserver --insecure
```

Сайт доступен по адресу <http://127.0.0.1:8000/>. Ключ `--insecure` включает
раздачу статики сервером разработки при локальном `DEBUG = False`. Команда
`python main.py` запускает консольную версию.

## Модели и миграции

Миграции `equipment.0001_initial` и `issuances.0001_initial` создают предметные
таблицы в локальной базе Django `db.sqlite3`. Первичный ключ всех моделей
генерируется полем `BigAutoField`.

| Модель | Поля |
| --- | --- |
| `equipment.Equipment` | `name`, положительный `inventory_number`, `status`, `is_available` (по умолчанию `True`) |
| `issuances.Employee` | `name`, `email` |
| `issuances.Issuance` | `equipment`, `employee`, `issue_date`, `is_returned` (по умолчанию `False`), необязательная `return_date` |

Оборудование и сотрудники связаны с выдачами отношениями «один ко многим».
Внешние ключи `equipment` и `employee` используют `on_delete=PROTECT` для
защиты истории. Через `related_name="issuances"` доступны обратные выборки.
Известную дату возврата можно указать для завершённой выдачи, начиная с даты её
оформления.

## Перенос данных ПР7

Исходный файл `data/equipment.sqlite` хранится в репозитории. Команда
`python manage.py import_pr7_data` читает его в режиме read-only. Можно
указать другой исходный файл параметром `--source /path/to/equipment.sqlite`.

Импорт проверяет внешние ключи источника, преобразует даты и признаки возврата
и записывает данные через ORM одной транзакцией. Сначала импортируются
оборудование и сотрудники, затем выдачи. Идентификаторы и связи сохраняются.
Повторный импорт совпадающих записей обходится без дублирования. При
расхождении данных с тем же идентификатором вся транзакция откатывается.

Для экспорта предметных данных можно выполнить
`python manage.py dumpdata equipment issuances --indent 2 > equipment-fixture.json`.
Загрузить эту выгрузку в пустую мигрированную базу Django можно командой
`python manage.py loaddata equipment-fixture.json`.

## Страницы и запросы ORM

| URL | Назначение |
| --- | --- |
| `/` | Главная страница |
| `/equipment/` | Каталог. Поиск по `inventory_number` и `q` (названию) |
| `/equipment/<id>/` | Карточка оборудования |
| `/equipment/available/?date=2026-09-15` | Поиск свободных позиций по истории выдач |
| `/issuances/` | Журнал. Фильтры `active=1`, `date`, `equipment`, `employee`, `q`. Сортировка `sort=newest\|oldest\|equipment\|employee`, постраничный вывод `page` |
| `/issuances/<id>/` | Карточка выдачи со связанными данными |
| `/issuances/statistics/?minimum=2` | Итоги выдач и группировки, порог для сотрудников |

В каталоге работают отдельные выборки списка, карточки, поиск по номеру и
поиск по части названия. Поиск на дату исключает занятые позиции через
`exclude(Exists(...))`. День возврата считается свободным. Для прошлых дат
позиции с неизвестной датой возврата отображаются отдельно.

Журнал загружает оборудование и сотрудников через `select_related()`.
Выборку можно ограничить статусом, датой, оборудованием и сотрудником. Поиск
`q` проверяет название, имя сотрудника и email. Текстовый поиск находит
кириллицу и латиницу без учёта регистра.
Поля сортировки выбираются из фиксированного списка. `Paginator` выводит по
10 записей, ссылки между страницами сохраняют параметры запроса.

Карточка выдачи получает связанные объекты через `select_related().get()`.
Списки для фильтров запрашивают только нужные поля через `values_list()`.
Статистика использует `aggregate(Count(...))` для общих итогов и
`values().annotate(Count(...))` для группировки по оборудованию и сотрудникам.
В статистике по оборудованию учитываются позиции с нулём выдач.

## Проверка и CRUD

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations
pytest -v
flake8 . --extend-exclude=.venv,venv
```

Создание, чтение, обновление и удаление можно показать в `python manage.py shell`
на отдельной записи:

```python
from django.db import transaction
from equipment.models import Equipment

with transaction.atomic():
    item = Equipment.objects.create(
        name="Учебный образец", inventory_number=123, status="Рабочее"
    )
    item = Equipment.objects.get(pk=item.pk)
    item.status = "Ремонт"
    item.save(update_fields=["status"])
    item.refresh_from_db()
    print(item.status)
    item.delete()
    transaction.set_rollback(True)
```

Тесты применяют миграции к временной базе, проверяют перенос, связи, CRUD,
фильтры, сортировку и пагинацию.

## Структура проекта

- `equipment/` — модель оборудования, каталог, карточка и поиск на дату.
- `issuances/` — модели сотрудника и выдачи, журнал, статистика и импорт ПР7.
- `homepage/`, `templates/` — главная страница, общие шаблоны и статика.
- `db/`, `sql/`, `data/` — SQL-слой ПР7 и исходные данные для переноса.
- `models/`, `storage.py`, `main.py` — консольная версия ПР3.
- `tests/` — проверки консольной логики, ORM и веб-страниц.

Автор проекта — Миронов Борис Константинович, ЭФБО-16-24.
