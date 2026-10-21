"""Общая настройка Django для запуска тестов через pytest."""
import os
import sys
from pathlib import Path

import django
from django.test.utils import setup_test_environment

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "equipment_service.settings",
)
django.setup()
setup_test_environment()
