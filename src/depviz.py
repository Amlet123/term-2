"""Визуализация графа зависимостей npm-пакета. Этап 2: сбор данных."""

import argparse
import sys
from typing import Optional

from config import Config, ConfigError, load_config, split_package_spec
from registry import RegistryRepository
from repository import Package, RepositoryError

DEFAULT_CONFIG = "config.json"
EXIT_OK = 0
EXIT_CONFIG_ERROR = 1
EXIT_REPOSITORY_ERROR = 3


def parse_args(argv: Optional[list[str]] = None) -> str:
    """Разбирает параметры командной строки и возвращает путь к конфигу.

    При неверных параметрах argparse печатает подсказку и завершает
    программу с кодом 2.
    """
    parser = argparse.ArgumentParser(
        prog="depviz",
        description="Визуализация графа зависимостей npm-пакета.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--config",
        metavar="ПУТЬ",
        default=DEFAULT_CONFIG,
        help=f"JSON-файл с параметрами (по умолчанию {DEFAULT_CONFIG})",
    )
    return parser.parse_args(argv).config


def report_config_error(path: str, error: ConfigError) -> None:
    """Печатает все проблемы конфигурации в stderr."""
    print(f"Ошибка конфигурации ({path}):", file=sys.stderr)
    for problem in error.problems:
        print(f"  - {problem}", file=sys.stderr)


def create_repository(config: Config) -> RegistryRepository:
    """Создаёт репозиторий по конфигурации (пока только реестр npm)."""
    if config.test_mode:
        raise RepositoryError("тестовый репозиторий появится на этапе 3")
    return RegistryRepository(config.repository)


def format_dependencies(package: Package) -> str:
    """Формирует список прямых зависимостей пакета: имя и диапазон."""
    title = f"{package.name}@{package.version}"
    if not package.dependencies:
        return f"У пакета {title} нет прямых зависимостей."
    lines = [f"Прямые зависимости {title} ({len(package.dependencies)}):"]
    for name, spec in package.dependencies.items():
        lines.append(f"  {name} {spec}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    """Точка входа: читает конфигурацию и выводит прямые зависимости."""
    path = parse_args(argv)
    try:
        config = load_config(path)
    except ConfigError as error:
        report_config_error(path, error)
        return EXIT_CONFIG_ERROR
    name, spec = split_package_spec(config.package_name)
    try:
        package = create_repository(config).load(name, spec or "")
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return EXIT_REPOSITORY_ERROR
    print(format_dependencies(package))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
