"""Визуализация графа: текст на языке Graphviz (DOT) и изображение PNG."""

import shutil
import subprocess
from typing import Callable

from graph import Graph

GRAPHVIZ_COMMAND = "dot"
RENDER_TIMEOUT = 120
ROOT_COLOR = "lightblue"
CYCLE_COLOR = "red"
MUTED_COLOR = "gray50"
NEWLINE = "\\n"


class RenderError(Exception):
    """Не удалось получить изображение: нет Graphviz или он вернул ошибку."""


def escape(text: str) -> str:
    """Экранирует обратную косую черту и кавычки для строки DOT."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def quote(text: str) -> str:
    """Возвращает строку DOT в кавычках."""
    return f'"{escape(text)}"'


def cycle_edges(graph: Graph) -> set:
    """Собирает рёбра, замыкающие циклы: пары (пакет, зависимость)."""
    edges = set()
    for cycle in graph.cycles:
        edges.update(zip(cycle, cycle[1:]))
    return edges


def node_label(graph: Graph, name: str) -> str:
    """Подпись узла: имя, а с новой строки версия, если она известна."""
    version = graph.versions.get(name)
    if not version:
        return escape(name)
    return f"{escape(name)}{NEWLINE}{escape(version)}"


def node_attributes(graph: Graph, name: str) -> str:
    """Формирует атрибуты узла: подпись и оформление по его состоянию."""
    attributes = [f'label="{node_label(graph, name)}"']
    if name == graph.root:
        attributes += ["style=filled", f"fillcolor={ROOT_COLOR}"]
    elif name in graph.unresolved:
        attributes += ["style=dotted", f"color={MUTED_COLOR}"]
        attributes.append(f"fontcolor={MUTED_COLOR}")
    elif name in graph.truncated:
        attributes.append("style=dashed")
    return ", ".join(attributes)


def to_dot(graph: Graph) -> str:
    """Строит текстовое представление графа на языке Graphviz (DOT).

    Корень закрашен, пакеты на пределе глубины нарисованы штрихом,
    недоступные пунктиром и серым, рёбра циклов красные.
    """
    loops = cycle_edges(graph)
    lines = [
        "digraph dependencies {",
        "  rankdir=LR;",
        '  node [shape=box, fontname="Helvetica"];',
    ]
    for name in graph.edges:
        lines.append(f"  {quote(name)} [{node_attributes(graph, name)}];")
    for name, dependencies in graph.edges.items():
        for dependency in dependencies:
            style = ""
            if (name, dependency) in loops:
                style = f" [color={CYCLE_COLOR}, penwidth=2]"
            lines.append(f"  {quote(name)} -> {quote(dependency)}{style};")
    lines.append("}")
    return "\n".join(lines)


def render_png(
    dot_text: str, path: str, runner: Callable = subprocess.run
) -> None:
    """Сохраняет изображение графа в PNG-файл программой Graphviz (dot)."""
    command = shutil.which(GRAPHVIZ_COMMAND)
    if command is None:
        raise RenderError(
            "Graphviz не найден: установите его и добавьте dot в PATH"
        )
    try:
        result = runner(
            [command, "-Tpng", "-o", path],
            input=dot_text.encode("utf-8"),
            capture_output=True,
            timeout=RENDER_TIMEOUT,
        )
    except subprocess.TimeoutExpired as error:
        raise RenderError("dot не завершился за отведённое время") from error
    except OSError as error:
        raise RenderError(f"не удалось запустить dot: {error}") from error
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise RenderError(f"dot завершился с ошибкой: {message}")
