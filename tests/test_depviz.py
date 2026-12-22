"""Тесты модуля depviz: параметры командной строки и запуск."""

import io
import os
import shutil
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import depviz
from render import RenderError
from tests.helpers import TempDirTestCase, make_document

DOCUMENTS = {
    "lib": make_document(
        {"1.0.0": {"dep-b": "^1.0.0", "dep-a": "~2.1.0"}, "2.0.0": {}},
        latest="1.0.0",
    ),
    "dep-a": make_document({"2.1.5": {"leaf": "*"}}, latest="2.1.5"),
    "dep-b": make_document({"1.0.0": {}, "1.3.0": {}}, latest="1.3.0"),
    "leaf": make_document({"3.0.0": {}}, latest="3.0.0"),
}


class ParseArgsTests(unittest.TestCase):
    """Проверки разбора командной строки."""

    def test_default_config_path(self):
        """Без параметров берётся config.json."""
        self.assertEqual(depviz.parse_args([]), "config.json")

    def test_explicit_config_path(self):
        """Параметр --config задаёт путь к конфигурации."""
        self.assertEqual(depviz.parse_args(["--config", "x.json"]), "x.json")

    def test_invalid_args_exit_with_code_2(self):
        """Неизвестный параметр, сокращение и пропущенное значение."""
        for argv in (["--bad"], ["--conf", "x"], ["--config"], ["extra"]):
            with self.subTest(argv=argv):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as context:
                        depviz.parse_args(argv)
                self.assertEqual(context.exception.code, 2)


class MainTests(TempDirTestCase):
    """Проверки запуска целиком на локальном сервере-имитации реестра."""

    def setUp(self):
        """Подменяет сохранение PNG, чтобы тесты не требовали Graphviz."""
        patcher = mock.patch("depviz.render_png")
        self.render = patcher.start()
        self.addCleanup(patcher.stop)

    def run_main(self, **changes):
        """Запускает main с конфигурацией и возвращает код и потоки."""
        path = self.write_config(**changes)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = depviz.main(["--config", path])
        return code, out.getvalue(), err.getvalue()

    def test_prints_graph(self):
        """Выводится граф с версиями, выбранными по диапазонам."""
        url = self.start_registry(DOCUMENTS).url
        code, out, err = self.run_main(package_name="lib", repository=url)
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertEqual(err, "")
        self.assertIn("lib@1.0.0 -> dep-a dep-b", out)
        self.assertIn("dep-a@2.1.5 -> leaf", out)
        self.assertIn("dep-b@1.3.0", out)
        self.assertIn("Пакетов: 4, зависимостей: 3", out)

    def test_max_depth_is_applied(self):
        """Параметр max_depth ограничивает обход."""
        url = self.start_registry(DOCUMENTS).url
        code, out, _ = self.run_main(
            package_name="lib", repository=url, max_depth=1
        )
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertIn("dep-a@2.1.5 (глубина 1 достигнута)", out)
        self.assertNotIn("leaf", out)

    def test_version_in_package_name(self):
        """Версия из имени пакета выбирает нужное описание."""
        url = self.start_registry(DOCUMENTS).url
        code, out, _ = self.run_main(package_name="lib@2.0.0", repository=url)
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertIn("Пакетов: 1, зависимостей: 0", out)

    def test_test_mode(self):
        """Тестовый режим читает граф из файла, версий нет."""
        repo = self.write_file("A: B C\nB: C\nC:\n", "repo.txt")
        code, out, err = self.run_main(
            package_name="A", test_mode=True, repository=repo
        )
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertEqual(err, "")
        self.assertIn("  A -> B C\n  B -> C\n  C\n", out)

    def test_dot_is_printed_and_png_requested(self):
        """Выводится текст DOT и запрашивается PNG в output_file."""
        repo = self.write_file("A: B\nB:\n", "repo.txt")
        output = os.path.join(self.make_folder(), "picture.png")
        code, out, _ = self.run_main(
            package_name="A", test_mode=True, repository=repo,
            output_file=output,
        )
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertIn("digraph dependencies {", out)
        self.assertIn('"A" -> "B";', out)
        self.assertIn(f"Изображение графа сохранено: {output}", out)
        dot_text, path = self.render.call_args.args
        self.assertTrue(dot_text.startswith("digraph dependencies"))
        self.assertEqual(path, output)

    def test_render_error(self):
        """Ошибка Graphviz: сообщение в stderr, код 4, текст DOT выведен."""
        self.render.side_effect = RenderError("нет dot")
        repo = self.write_file("A:\n", "repo.txt")
        code, out, err = self.run_main(
            package_name="A", test_mode=True, repository=repo
        )
        self.assertEqual(code, depviz.EXIT_RENDER_ERROR)
        self.assertIn("digraph dependencies", out)
        self.assertIn("Ошибка визуализации: нет dot", err)

    def test_png_is_not_created_on_repository_error(self):
        """Если граф построить не удалось, PNG не запрашивается."""
        self.run_main(package_name="A", test_mode=True,
                      repository=self.write_file("B:\n", "repo.txt"))
        self.render.assert_not_called()

    def test_load_order_is_printed_on_request(self):
        """При show_load_order после графа выводится порядок загрузки."""
        repo = self.write_file("A: B C\nB: C\nC:\n", "repo.txt")
        code, out, _ = self.run_main(
            package_name="A", test_mode=True, repository=repo,
            show_load_order=True,
        )
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertIn("Порядок загрузки", out)
        self.assertIn("  1. C\n  2. B\n  3. A", out)

    def test_load_order_is_off_by_default(self):
        """Без show_load_order порядок загрузки не выводится."""
        repo = self.write_file("A: B\nB:\n", "repo.txt")
        _, out, _ = self.run_main(
            package_name="A", test_mode=True, repository=repo
        )
        self.assertNotIn("Порядок загрузки", out)

    def test_test_mode_cycle(self):
        """Цикл в тестовом репозитории выводится и не зацикливает работу."""
        repo = self.write_file("A: B\nB: A\n", "repo.txt")
        _, out, _ = self.run_main(
            package_name="A", test_mode=True, repository=repo
        )
        self.assertIn("A -> B -> A", out)

    def test_test_repository_errors(self):
        """Неверный тестовый файл и неизвестный корень: код 3."""
        broken = self.write_file("A B\n", "broken.txt")
        good = self.write_file("A:\n", "good.txt")
        cases = (("A", broken, "ожидалось"), ("Z", good, "'Z' не найден"))
        for name, repo, text in cases:
            with self.subTest(name=name):
                code, out, err = self.run_main(
                    package_name=name, test_mode=True, repository=repo
                )
                self.assertEqual(code, depviz.EXIT_REPOSITORY_ERROR)
                self.assertEqual(out, "")
                self.assertIn(text, err)

    def test_package_not_found(self):
        """Неизвестный пакет: ошибка репозитория, код 3."""
        url = self.start_registry(DOCUMENTS).url
        code, out, err = self.run_main(package_name="nope", repository=url)
        self.assertEqual(code, depviz.EXIT_REPOSITORY_ERROR)
        self.assertEqual(out, "")
        self.assertIn("404", err)

    def test_version_not_found(self):
        """Нет подходящей версии: код 3."""
        url = self.start_registry(DOCUMENTS).url
        code, _, err = self.run_main(package_name="lib@^9", repository=url)
        self.assertEqual(code, depviz.EXIT_REPOSITORY_ERROR)
        self.assertIn("нет версии", err)

    def test_repository_unreachable(self):
        """Недоступный репозиторий: код 3."""
        url = self.closed_registry_url()
        code, _, err = self.run_main(package_name="lib", repository=url)
        self.assertEqual(code, depviz.EXIT_REPOSITORY_ERROR)
        self.assertIn("нет связи", err)

    def test_config_errors_go_to_stderr(self):
        """Ошибки конфигурации: код 1, каждая проблема в stderr."""
        code, out, err = self.run_main(max_depth=0, package_name="")
        self.assertEqual(code, depviz.EXIT_CONFIG_ERROR)
        self.assertEqual(out, "")
        self.assertIn("max_depth", err)
        self.assertIn("package_name", err)

    def test_missing_config_file(self):
        """Отсутствующий файл конфигурации даёт код 1."""
        path = os.path.join(self.make_folder(), "none.json")
        err = io.StringIO()
        with redirect_stderr(err):
            code = depviz.main(["--config", path])
        self.assertEqual(code, depviz.EXIT_CONFIG_ERROR)
        self.assertIn("не удалось прочитать", err.getvalue())


@unittest.skipUnless(shutil.which("dot"), "Graphviz (dot) не установлен")
class RealRunTests(TempDirTestCase):
    """Запуск целиком с настоящим Graphviz, пропускается без него."""

    def test_png_file_is_written(self):
        """Программа создаёт PNG-файл по параметру output_file."""
        repo = self.write_file("A: B C\nB: C\nC:\n", "repo.txt")
        output = os.path.join(self.make_folder(), "graph.png")
        path = self.write_config(
            package_name="A", test_mode=True, repository=repo,
            output_file=output,
        )
        with redirect_stdout(io.StringIO()):
            code = depviz.main(["--config", path])
        self.assertEqual(code, depviz.EXIT_OK)
        with open(output, "rb") as handle:
            self.assertEqual(handle.read(4), b"\x89PNG")


if __name__ == "__main__":
    unittest.main()
