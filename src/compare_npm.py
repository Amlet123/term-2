"""Сравнение графа depviz с результатом npm install для того же пакета.

Проверочный инструмент: основная программа npm не использует. Нужны
Node.js, npm и доступ в интернет.

Запуск: python3 src/compare_npm.py ПАКЕТ[@ВЕРСИЯ] [--registry URL]
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from typing import Callable, Optional

from compare import Comparison, compare, fetch_order, lock_packages
from compare import order_violations
from config import split_package_spec
from graph import Graph, GraphBuilder, load_order
from registry import RegistryRepository
from repository import RepositoryError

DEFAULT_REGISTRY = "https://registry.npmjs.org"
ANALYSIS_DEPTH = 100
NPM_TIMEOUT = 600
SHOWN_ITEMS = 12
WRAP_WIDTH = 78
EXIT_OK = 0
EXIT_REPOSITORY_ERROR = 3
EXIT_NPM_ERROR = 5
NO_ITEMS = 0
NPM_OPTIONS = (
    "--ignore-scripts", "--no-audit", "--no-fund", "--loglevel", "http",
)


class NpmError(Exception):
    """npm не найден или завершился с ошибкой."""


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    """Разбирает параметры командной строки."""
    parser = argparse.ArgumentParser(
        prog="compare_npm",
        description="Сравнение графа depviz с результатом npm install.",
        allow_abbrev=False,
    )
    parser.add_argument("package", help="пакет, например express@4.21.2")
    parser.add_argument(
        "--registry", default=DEFAULT_REGISTRY, metavar="URL",
        help=f"реестр npm (по умолчанию {DEFAULT_REGISTRY})",
    )
    return parser.parse_args(argv)


def run_npm(
    spec: str, registry: str, runner: Callable = subprocess.run
) -> tuple[dict, str]:
    """Ставит пакет npm в пустую папку, возвращает lock-файл и лог npm."""
    npm = shutil.which("npm")
    if npm is None:
        raise NpmError("npm не найден: установите Node.js")
    with tempfile.TemporaryDirectory() as folder:
        manifest_path = os.path.join(folder, "package.json")
        with open(manifest_path, "w", encoding="utf-8") as manifest:
            json.dump({"name": "probe", "version": "1.0.0"}, manifest)
        command = [npm, "install", spec, "--registry", registry, *NPM_OPTIONS]
        try:
            result = runner(
                command, cwd=folder, capture_output=True, text=True,
                encoding="utf-8", timeout=NPM_TIMEOUT,
            )
        except subprocess.TimeoutExpired as error:
            raise NpmError("npm не завершился за отведённое время") from error
        if result.returncode:
            raise NpmError(f"npm завершился с ошибкой: {result.stderr.strip()}")
        lock_path = os.path.join(folder, "package-lock.json")
        with open(lock_path, encoding="utf-8") as handle:
            lock = json.load(handle)
    return lock, result.stdout + result.stderr


def shown(items: list) -> str:
    """Показывает первые элементы списка и число остальных."""
    if not items:
        return "нет"
    text = ", ".join(str(item) for item in items[:SHOWN_ITEMS])
    rest = len(items) - SHOWN_ITEMS
    return f"{text} и ещё {rest}" if rest > NO_ITEMS else text


def wrapped(label: str, items: list) -> str:
    """Формирует строку «подпись: элементы» с переносом длинного списка."""
    return textwrap.fill(
        f"{label}: {shown(items)}", width=WRAP_WIDTH, subsequent_indent="    "
    )


def format_sets(graph: Graph, lock: dict, result: Comparison) -> list[str]:
    """Формирует строки сравнения наборов пакетов и версий."""
    installed = lock_packages(lock)
    copies = sum(len(versions) for versions in installed.values())
    lines = [
        f"Пакетов в нашем графе (без корня): {len(graph.versions) - 1}",
        f"Имён пакетов у npm: {len(installed) - 1}, установленных копий: "
        f"{copies - 1}",
        f"Общих имён: {len(result.common)}",
        wrapped("Только в нашем графе", result.only_ours),
        wrapped("Только у npm", result.only_npm),
    ]
    for name, (ours, theirs) in result.other_versions.items():
        lines.append(f"Версия отличается: {name}: у нас {ours}, у npm {theirs}")
    return lines


def format_order(graph: Graph, log: str) -> list[str]:
    """Формирует строки сравнения порядка загрузки."""
    ours = load_order(graph)
    theirs = fetch_order(log)
    edges = sum(len(children) for children in graph.edges.values())
    ours_bad = order_violations(ours, graph.edges)
    theirs_bad = order_violations(theirs, graph.edges)
    return [
        f"Порядок depviz: нарушающих порядок рёбер {len(ours_bad)} из {edges}",
        f"Порядок скачивания npm: {len(theirs)} архивов, нарушений: "
        f"{len(theirs_bad)} из {edges}",
        wrapped("Первые у npm", theirs),
        wrapped("Первые у depviz", ours),
    ]


def compare_with_npm(spec: str, registry: str, runner: Callable) -> str:
    """Строит граф и сравнивает его с npm, возвращая текст отчёта."""
    name, version = split_package_spec(spec)
    graph = GraphBuilder(RegistryRepository(registry), ANALYSIS_DEPTH).build(
        name, version or ""
    )
    lock, log = run_npm(spec, registry, runner)
    result = compare(graph.versions, lock, name)
    header = f"Сравнение для {name}@{graph.versions[name]}"
    lines = [header] + format_sets(graph, lock, result)
    return "\n".join(lines + format_order(graph, log))


def main(argv: Optional[list[str]] = None) -> int:
    """Точка входа: печатает отчёт сравнения с npm."""
    args = parse_args(argv)
    try:
        print(compare_with_npm(args.package, args.registry, subprocess.run))
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return EXIT_REPOSITORY_ERROR
    except NpmError as error:
        print(f"Ошибка npm: {error}", file=sys.stderr)
        return EXIT_NPM_ERROR
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
