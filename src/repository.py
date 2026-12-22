"""Общие типы для репозиториев пакетов."""

from dataclasses import dataclass, field
from typing import Optional


class RepositoryError(Exception):
    """Ошибка получения данных о пакете из репозитория."""


@dataclass(frozen=True)
class Package:
    """Описание пакета: имя, версия и его прямые зависимости.

    Зависимости хранятся как словарь имя пакета и требуемая версия
    (диапазон). Для тестового репозитория версия не задана (None).
    """

    name: str
    version: Optional[str]
    dependencies: dict = field(default_factory=dict)
