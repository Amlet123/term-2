"""Визуализация графа зависимостей npm-пакета. Этап 5: визуализация."""

import argparse
import sys
from typing import Optional, Union

from config import Config, ConfigError, load_config, split_package_spec
from graph import Graph, GraphBuilder, format_graph, format_load_order
from registry import RegistryRepository
from render import RenderError, render_png, to_dot
from repository import RepositoryError
from testrepo import FileRepository, read_repository

Repository = Union[RegistryRepository, FileRepository]
DEFAULT_CONFIG = "config.json"
EXIT_OK = 0
EXIT_CONFIG_ERROR = 1
EXIT_REPOSITORY_ERROR = 3
EXIT_RENDER_ERROR = 4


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


def create_repository(config: Config) -> Repository:
    """Создаёт репозиторий по конфигурации: реестр npm или тестовый файл."""
    if config.test_mode:
        return read_repository(config.repository)
    return RegistryRepository(config.repository)


def visualize(graph: Graph, output_file: str) -> int:
    """Печатает граф на языке Graphviz и сохраняет изображение PNG."""
    dot_text = to_dot(graph)
    print()
    print("Граф на языке Graphviz (DOT):")
    print(dot_text)
    try:
        render_png(dot_text, output_file)
    except RenderError as error:
        print(f"Ошибка визуализации: {error}", file=sys.stderr)
        return EXIT_RENDER_ERROR
    print(f"Изображение графа сохранено: {output_file}")
    return EXIT_OK


def main(argv: Optional[list[str]] = None) -> int:
    """Точка входа: читает конфигурацию, строит и выводит граф."""
    path = parse_args(argv)
    try:
        config = load_config(path)
    except ConfigError as error:
        report_config_error(path, error)
        return EXIT_CONFIG_ERROR
    name, spec = split_package_spec(config.package_name)
    try:
        repository = create_repository(config)
        builder = GraphBuilder(repository, config.max_depth)
        graph = builder.build(name, spec or "")
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return EXIT_REPOSITORY_ERROR
    print(format_graph(graph))
    if config.show_load_order:
        print()
        print(format_load_order(graph))
    return visualize(graph, config.output_file)


if __name__ == "__main__":
    sys.exit(main())
