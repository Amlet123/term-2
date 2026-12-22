"""Граф зависимостей: обход в глубину (DFS) с рекурсией."""

from dataclasses import dataclass, field
from typing import Any, Optional

from repository import Package, RepositoryError

ROOT_DEPTH = 0
VERSION_SEPARATOR = "@"
ARROW = " -> "


@dataclass
class Graph:
    """Граф зависимостей, построенный от корневого пакета.

    edges: пакет и список его прямых зависимостей (только для пакетов,
    чьи зависимости разобраны); versions: выбранные версии; cycles:
    найденные циклы; truncated: пакеты, у которых зависимости не
    разобраны из-за предела глубины; unresolved: пакеты, данные о
    которых получить не удалось, и причина.
    """

    root: str
    max_depth: int
    edges: dict = field(default_factory=dict)
    versions: dict = field(default_factory=dict)
    cycles: list = field(default_factory=list)
    truncated: set = field(default_factory=set)
    unresolved: dict = field(default_factory=dict)


class GraphBuilder:
    """Строит граф зависимостей рекурсивным обходом в глубину."""

    def __init__(self, repository: Any, max_depth: int) -> None:
        """Запоминает репозиторий и предел глубины анализа."""
        self.repository = repository
        self.max_depth = max_depth
        self.graph = Graph("", max_depth)
        self.stack: list[str] = []
        self.depths: dict = {}

    def build(self, name: str, spec: str = "") -> Graph:
        """Строит граф для пакета. Ошибка корневого пакета не скрывается."""
        self.graph = Graph(name, self.max_depth)
        self.stack = []
        self.depths = {}
        self.visit(name, spec, ROOT_DEPTH)
        return self.graph

    def load(self, name: str, spec: str, depth: int) -> Optional[Package]:
        """Загружает пакет. Для зависимостей ошибка записывается в граф."""
        try:
            return self.repository.load(name, spec)
        except RepositoryError as error:
            if depth == ROOT_DEPTH:
                raise
            self.graph.unresolved[name] = str(error)
            self.graph.edges[name] = []
            return None

    def visit(self, name: str, spec: str, depth: int) -> None:
        """Рекурсивно обходит пакет и его зависимости до предела глубины."""
        self.depths[name] = depth
        self.graph.truncated.discard(name)
        package = self.load(name, spec, depth)
        if package is None:
            return
        self.graph.versions[name] = package.version
        if depth >= self.max_depth:
            self.graph.edges[name] = []
            if package.dependencies:
                self.graph.truncated.add(name)
            return
        self.graph.edges[name] = list(package.dependencies)
        self.stack.append(name)
        for dependency, dependency_spec in package.dependencies.items():
            self.follow(dependency, dependency_spec, depth + 1)
        self.stack.pop()

    def follow(self, name: str, spec: str, depth: int) -> None:
        """Переходит к зависимости: цикл запоминает, новый пакет обходит."""
        if name in self.stack:
            cycle = self.stack[self.stack.index(name):] + [name]
            if cycle not in self.graph.cycles:
                self.graph.cycles.append(cycle)
        elif name not in self.depths or depth < self.depths[name]:
            self.visit(name, spec, depth)


def collect_order(graph: Graph, name: str, seen: set, order: list) -> None:
    """Добавляет пакет в порядок загрузки после всех его зависимостей."""
    seen.add(name)
    for dependency in graph.edges.get(name, []):
        if dependency not in seen:
            collect_order(graph, dependency, seen, order)
    order.append(name)


def load_order(graph: Graph) -> list[str]:
    """Возвращает порядок загрузки: пакет идёт после своих зависимостей.

    Это обход в глубину с добавлением пакета после обхода его зависимостей
    (обратный топологический порядок). Обратные рёбра циклов пропускаются:
    у цикла нет корректного порядка, пакеты цикла идут в порядке обхода.
    """
    order: list[str] = []
    collect_order(graph, graph.root, set(), order)
    return order


def label(graph: Graph, name: str) -> str:
    """Возвращает имя пакета с версией, если версия известна."""
    version = graph.versions.get(name)
    return f"{name}{VERSION_SEPARATOR}{version}" if version else name


def format_node(graph: Graph, name: str) -> str:
    """Формирует строку графа для одного пакета."""
    if name in graph.unresolved:
        return f"{name} (недоступен: {graph.unresolved[name]})"
    dependencies = graph.edges[name]
    if name in graph.truncated:
        return f"{label(graph, name)} (глубина {graph.max_depth} достигнута)"
    if not dependencies:
        return label(graph, name)
    return f"{label(graph, name)} -> {' '.join(dependencies)}"


def format_load_order(graph: Graph) -> str:
    """Формирует нумерованный список порядка загрузки пакетов."""
    order = load_order(graph)
    lines = ["Порядок загрузки (зависимости раньше зависимых):"]
    width = len(str(len(order)))
    for number, name in enumerate(order, start=1):
        note = " (недоступен)" if name in graph.unresolved else ""
        lines.append(f"  {number:>{width}}. {label(graph, name)}{note}")
    if graph.cycles:
        lines.append("Внимание: в графе есть циклы, порядок для них условный.")
    return "\n".join(lines)


def format_graph(graph: Graph) -> str:
    """Формирует текстовое описание графа: узлы, циклы и итоги."""
    lines = [
        f"Граф зависимостей {label(graph, graph.root)} "
        f"(максимальная глубина {graph.max_depth}):"
    ]
    lines.extend(f"  {format_node(graph, name)}" for name in graph.edges)
    if graph.cycles:
        lines.append(f"Циклические зависимости ({len(graph.cycles)}):")
        lines.extend(f"  {ARROW.join(cycle)}" for cycle in graph.cycles)
    count = sum(len(targets) for targets in graph.edges.values())
    lines.append(f"Пакетов: {len(graph.edges)}, зависимостей: {count}")
    return "\n".join(lines)
