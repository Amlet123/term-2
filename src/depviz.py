"""Визуализация графа зависимостей npm-пакета. Этап 1: конфигурация."""

import argparse
import sys
from typing import Optional

from config import ConfigError, format_config, load_config

DEFAULT_CONFIG = "config.json"
EXIT_OK = 0
EXIT_CONFIG_ERROR = 1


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


def main(argv: Optional[list[str]] = None) -> int:
    """Точка входа: читает конфигурацию и выводит её параметры."""
    path = parse_args(argv)
    try:
        config = load_config(path)
    except ConfigError as error:
        report_config_error(path, error)
        return EXIT_CONFIG_ERROR
    print(format_config(config))
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
