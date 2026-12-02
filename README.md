# Сервис учета рабочего оборудования

Учебное приложение на Python и Django для учета оборудования и его выдачи
сотрудникам. Веб-версия ПР7 читает данные из SQLite через стандартный модуль
`sqlite3`. Консольная версия ПР3 продолжает работать с JSON.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m db.import_json
python manage.py migrate
python manage.py runserver --insecure
```

Сайт доступен по адресу <http://127.0.0.1:8000/>. Ключ `--insecure` включает
раздачу статики сервером разработки при локальном `DEBUG = False`. Консольную
версию можно запустить отдельно командой `python main.py`.

## SQLite

База предметной области находится в `data/equipment.sqlite`. Таблицы создаёт
`sql/schema.sql`, соединение открывает `db/database.py`. Django использует
`db.sqlite3` для своих служебных таблиц, а предметные данные получает в
представлениях через прямые SQL-запросы и передаёт в шаблоны как строки
`sqlite3.Row` с именованными полями.

| Таблица | Поля |
| --- | --- |
| `equipment` | `id INTEGER` (PK), `name TEXT`, `inventory_number INTEGER`, `status TEXT`, `is_available INTEGER` |
| `employees` | `id INTEGER` (PK), `name TEXT`, `email TEXT` |
| `issuances` | `id INTEGER` (PK), `equipment_id INTEGER` (FK → `equipment.id`), `employee_id INTEGER` (FK → `employees.id`), `issue_date TEXT`, `is_returned INTEGER`, `return_date TEXT` |

Оборудование и сотрудники связаны с выдачами отношениями «один ко многим».
Проверка внешних ключей включена для каждого соединения. Логические значения
хранятся как 0 и 1, даты — как `YYYY-MM-DD`. `return_date` допускает `NULL`:
в исходных JSON фиксировался только факт возврата.

Команда `python -m db.import_json` создаёт схему и загружает исходные данные из
`data/*.json`. Исходные идентификаторы сохраняются. Импорт использует
`executemany()` и одну транзакцию для записей всех трёх таблиц. Повторный запуск
добавляет новые идентификаторы, сохраняя существующие строки в базе. Чтобы
пересобрать базу из актуального JSON, переместите существующий файл базы и
запустите импорт повторно.

## SQL-запросы

Десять именованных запросов находятся в `sql/queries.sql`. Представления
используют этот файл и передают значения параметрами `?`.

| № | Запрос | Применение |
| --- | --- | --- |
| 1 | `equipment_list` | Каталог с сортировкой по инвентарному номеру |
| 2 | `issuance_list` | Журнал выдач с оборудованием и сотрудниками через `JOIN` |
| 3 | `equipment_detail` | Оборудование по идентификатору |
| 4 | `equipment_by_inventory` | Поиск по инвентарному номеру |
| 5 | `active_issuances` | Выдачи без возврата с данными связанных объектов |
| 6 | `issuance_detail` | Карточка выдачи со сведениями об оборудовании и сотруднике |
| 7 | `availability_on_date` | Поиск свободных позиций по журналу выдач на заданную дату |
| 8 | `issuance_totals` | Общее число выдач, активных и возвращённых |
| 9 | `issuances_by_equipment` | Количество выдач по оборудованию, включая нулевые значения |
| 10 | `issuances_by_employee` | Количество выдач по сотрудникам с порогом через `HAVING` |

Поиск на дату считает позицию занятой с даты выдачи до даты возврата,
исключая день возврата. Открытая выдача считается действующей с даты выдачи.
При поиске за прошлый период возвращённые позиции без даты возврата выводятся
отдельно, если их успели выдать к выбранной дате. Для будущих дат результат
отражает внесённые в журнал выдачи.

## Страницы

| URL | Имя маршрута | Назначение |
| --- | --- | --- |
| `/` | `homepage:index` | Главная |
| `/equipment/` | `equipment:list` | Каталог, фильтр `?inventory_number=10002` |
| `/equipment/<id>/` | `equipment:detail` | Карточка оборудования |
| `/equipment/available/` | `equipment:available` | Доступность на дату, например `?date=2026-09-15` |
| `/issuances/` | `issuances:list` | Журнал, фильтр `?active=1` |
| `/issuances/<id>/` | `issuances:detail` | Карточка выдачи |
| `/issuances/statistics/` | `issuances:statistics` | Итоги и группировки, фильтр `?minimum=2` |

Страницы наследуют `templates/base.html`. Навигация и карточки подключены через
`include`, ссылки используют именованные URL. Несуществующие объекты и адреса
возвращают HTTP 404. Статика находится в `homepage/static/homepage/`.

## Проверка

```bash
sqlite3 -readonly data/equipment.sqlite '.tables'
sqlite3 -readonly data/equipment.sqlite 'PRAGMA integrity_check; PRAGMA foreign_key_check;'
python manage.py check
pytest -v
flake8 . --extend-exclude=.venv,venv
```

Для проверки отдельного параметризованного SQL-запроса через SQLite CLI
выполните `.parameter init`, затем, например, `.parameter set ?1 10002`, и
вставьте запрос `equipment_by_inventory` из `sql/queries.sql`. Тесты сайта
создают временную базу и загружают в неё исходные данные.
