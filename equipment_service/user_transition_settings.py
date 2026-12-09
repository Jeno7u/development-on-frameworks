"""Однократное обновление базы ПР13 перед сменой AUTH_USER_MODEL."""

from .settings import *  # noqa: F403,F401

AUTH_USER_MODEL = "auth.User"
SILENCED_SYSTEM_CHECKS = ["fields.E304"]
