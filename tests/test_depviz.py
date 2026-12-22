"""Тесты модуля depviz: параметры командной строки и запуск."""

import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

import depviz
from repository import Package
from tests.helpers import TempDirTestCase, make_document

DOCUMENTS = {
    "lib": make_document(
        {"1.0.0": {"dep-b": "^1.0.0", "dep-a": "~2.1.0"}, "2.0.0": {}},
        latest="1.0.0",
    ),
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


class FormatTests(unittest.TestCase):
    """Проверки вывода зависимостей."""

    def test_lists_name_and_range(self):
        """Выводятся заголовок с числом и строки имя и диапазон."""
        package = Package("lib", "1.0.0", {"a": "^1", "b": "~2"})
        text = depviz.format_dependencies(package)
        self.assertEqual(
            text.splitlines(),
            ["Прямые зависимости lib@1.0.0 (2):", "  a ^1", "  b ~2"],
        )

    def test_no_dependencies(self):
        """Для пакета без зависимостей выводится пояснение."""
        text = depviz.format_dependencies(Package("leaf", "3.0.0"))
        self.assertIn("нет прямых зависимостей", text)


class MainTests(TempDirTestCase):
    """Проверки запуска целиком на локальном сервере-имитации реестра."""

    def run_main(self, **changes):
        """Запускает main с конфигурацией и возвращает код и потоки."""
        path = self.write_config(**changes)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = depviz.main(["--config", path])
        return code, out.getvalue(), err.getvalue()

    def test_prints_direct_dependencies(self):
        """Выводятся прямые зависимости версии latest."""
        url = self.start_registry(DOCUMENTS).url
        code, out, err = self.run_main(package_name="lib", repository=url)
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertEqual(err, "")
        self.assertIn("lib@1.0.0 (2)", out)
        self.assertIn("dep-a ~2.1.0", out)

    def test_version_in_package_name(self):
        """Версия из имени пакета выбирает нужное описание."""
        url = self.start_registry(DOCUMENTS).url
        code, out, _ = self.run_main(package_name="lib@2.0.0", repository=url)
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertIn("нет прямых зависимостей", out)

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

    def test_test_mode_is_not_supported_yet(self):
        """Тестовый репозиторий на этом этапе ещё не поддержан."""
        repo = self.write_file("A:\n")
        code, _, err = self.run_main(
            package_name="A", test_mode=True, repository=repo
        )
        self.assertEqual(code, depviz.EXIT_REPOSITORY_ERROR)
        self.assertIn("этапе 3", err)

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


if __name__ == "__main__":
    unittest.main()
