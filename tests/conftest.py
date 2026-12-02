"""Общая настройка Django для запуска тестов через pytest."""
import os
import sys
from pathlib import Path

import django
import pytest
from django.test.utils import (
    setup_databases,
    setup_test_environment,
    teardown_databases,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "equipment_service.settings",
)
django.setup()
setup_test_environment()


@pytest.fixture(scope="session")
def django_database():
    """Запустить миграции на временной базе тестов Django."""
    config = setup_databases(verbosity=0, interactive=False)
    try:
        yield
    finally:
        teardown_databases(config, verbosity=0)
