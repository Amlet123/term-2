"""Тесты модуля render: язык Graphviz (DOT) и сохранение PNG."""

import os
import shutil
import subprocess
import unittest
from unittest import mock

import graph
import render
from testrepo import FileRepository
from tests.helpers import TempDirTestCase

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def build(packages: dict, root="A", depth=10) -> graph.Graph:
    """Строит граф тестового репозитория."""
    return graph.GraphBuilder(FileRepository(packages), depth).build(root)


class QuoteTests(unittest.TestCase):
    """Проверки экранирования."""

    def test_escape_and_quote(self):
        """Кавычки и обратная косая черта экранируются."""
        self.assertEqual(render.escape('a"b\\c'), 'a\\"b\\\\c')
        self.assertEqual(render.quote("@types/node"), '"@types/node"')

    def test_cycle_edges(self):
        """Рёбра циклов собираются из пар соседних пакетов."""
        result = build({"A": ["B"], "B": ["A"]})
        self.assertEqual(render.cycle_edges(result), {("A", "B"), ("B", "A")})
        self.assertEqual(render.cycle_edges(build({"A": []})), set())


class DotTests(unittest.TestCase):
    """Проверки текста на языке DOT."""

    def test_diamond(self):
        """Полный текст графа «ромб»."""
        dot = render.to_dot(
            build({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []})
        )
        self.assertEqual(
            dot.splitlines(),
            [
                "digraph dependencies {",
                "  rankdir=LR;",
                '  node [shape=box, fontname="Helvetica"];',
                '  "A" [label="A", style=filled, fillcolor=lightblue];',
                '  "B" [label="B"];',
                '  "D" [label="D"];',
                '  "C" [label="C"];',
                '  "A" -> "B";',
                '  "A" -> "C";',
                '  "B" -> "D";',
                '  "C" -> "D";',
                "}",
            ],
        )

    def test_cycle_edges_are_red(self):
        """Рёбра цикла и самозависимость выделены красным."""
        dot = render.to_dot(build({"A": ["B"], "B": ["A", "C"], "C": ["C"]}))
        self.assertIn('"B" -> "A" [color=red, penwidth=2];', dot)
        self.assertIn('"C" -> "C" [color=red, penwidth=2];', dot)
        self.assertIn('"A" -> "B" [color=red, penwidth=2];', dot)
        self.assertIn('"B" -> "C";', dot)

    def test_truncated_node_is_dashed(self):
        """Пакет на пределе глубины нарисован штрихом."""
        dot = render.to_dot(build({"A": ["B"], "B": ["C"], "C": []}, depth=1))
        self.assertIn('"B" [label="B", style=dashed];', dot)
        self.assertNotIn('"C"', dot)

    def test_unresolved_node_is_dotted_gray(self):
        """Недоступный пакет нарисован серым пунктиром."""
        dot = render.to_dot(build({"A": ["Z"]}))
        self.assertIn(
            '"Z" [label="Z", style=dotted, color=gray50, fontcolor=gray50];',
            dot,
        )

    def test_version_goes_to_second_line(self):
        """Версия пакета пишется в подписи с новой строки."""
        result = graph.Graph("lib", 1, edges={"lib": []})
        result.versions["lib"] = "1.2.3"
        dot = render.to_dot(result)
        self.assertIn('"lib" [label="lib\\n1.2.3", style=filled', dot)

    def test_special_characters_are_escaped(self):
        """Кавычки в имени пакета не ломают DOT."""
        result = graph.Graph('we"ird', 1, edges={'we"ird': []})
        self.assertIn('"we\\"ird" [label="we\\"ird"', render.to_dot(result))


class FakeRunner:
    """Подставной запуск dot: запоминает вызов и возвращает результат."""

    def __init__(self, code=0, stderr=b"", error=None) -> None:
        """Запоминает, что должен вернуть запуск."""
        self.code = code
        self.stderr = stderr
        self.error = error
        self.calls: list = []

    def __call__(self, command, **kwargs):
        """Имитирует subprocess.run."""
        self.calls.append((command, kwargs))
        if self.error is not None:
            raise self.error
        return subprocess.CompletedProcess(command, self.code, b"", self.stderr)


class RenderPngTests(unittest.TestCase):
    """Проверки запуска Graphviz на подставном запуске."""

    def setUp(self):
        """Подменяет поиск dot в системе."""
        patcher = mock.patch("shutil.which", return_value="dot")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_command_and_input(self):
        """dot получает текст графа и путь к файлу PNG."""
        runner = FakeRunner()
        render.render_png("digraph {}", "out.png", runner)
        command, kwargs = runner.calls[0]
        self.assertEqual(command, ["dot", "-Tpng", "-o", "out.png"])
        self.assertEqual(kwargs["input"], b"digraph {}")

    def test_dot_failure(self):
        """Ошибка dot превращается в RenderError с его сообщением."""
        runner = FakeRunner(code=1, stderr="Error: syntax".encode("utf-8"))
        with self.assertRaisesRegex(render.RenderError, "syntax"):
            render.render_png("bad", "out.png", runner)

    def test_timeout_and_start_failure(self):
        """Превышение времени и сбой запуска."""
        for error in (subprocess.TimeoutExpired("dot", 1), OSError("нет")):
            with self.subTest(error=error):
                with self.assertRaises(render.RenderError):
                    render.render_png("g", "o.png", FakeRunner(error=error))

    def test_graphviz_not_installed(self):
        """Если dot не найден, подсказка по установке."""
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(render.RenderError, "Graphviz"):
                render.render_png("g", "o.png", FakeRunner())


@unittest.skipUnless(shutil.which("dot"), "Graphviz (dot) не установлен")
class RealGraphvizTests(TempDirTestCase):
    """Проверки с настоящим Graphviz, пропускаются без него."""

    def test_png_is_created(self):
        """Настоящий dot создаёт корректный PNG-файл."""
        path = os.path.join(self.make_folder(), "graph.png")
        dot = render.to_dot(build({"A": ["B"], "B": ["A"]}))
        render.render_png(dot, path)
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(len(PNG_SIGNATURE)), PNG_SIGNATURE)

    def test_invalid_dot_is_reported(self):
        """Некорректный текст DOT даёт RenderError."""
        path = os.path.join(self.make_folder(), "graph.png")
        with self.assertRaises(render.RenderError):
            render.render_png("digraph {", path)


if __name__ == "__main__":
    unittest.main()
