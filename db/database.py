"""Подключение к SQLite и чтение SQL-запросов предметной области."""
import sqlite3
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
DATABASE_PATH = DATA_DIR / "equipment.sqlite"
SQL_DIR = PROJECT_DIR / "sql"


def get_connection(*, read_only=False):
    """Открыть базу с именованными строками и проверкой внешних ключей."""
    database = DATABASE_PATH
    if read_only:
        database = DATABASE_PATH.as_uri() + "?mode=ro"
    connection = sqlite3.connect(database, uri=read_only)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _read_queries():
    """Прочитать именованные блоки из sql/queries.sql."""
    queries = {}
    for block in (SQL_DIR / "queries.sql").read_text(
        encoding="utf-8"
    ).split("-- name: ")[1:]:
        name, _, query = block.strip().partition("\n")
        queries[name] = query
    return queries


QUERIES = _read_queries()
