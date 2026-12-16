"""Тесты модуля depviz: параметры командной строки и запуск."""

import io
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

import depviz
from tests.helpers import TempDirTestCase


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
    """Проверки запуска целиком."""

    def run_main(self, argv):
        """Запускает main и возвращает код, stdout и stderr."""
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = depviz.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_prints_all_parameters(self):
        """Корректный конфиг: код 0 и вывод всех пяти параметров."""
        path = self.write_config()
        code, out, err = self.run_main(["--config", path])
        self.assertEqual(code, depviz.EXIT_OK)
        self.assertEqual(err, "")
        for key in ("package_name", "repository", "test_mode",
                    "output_file", "max_depth"):
            self.assertIn(f"{key} = ", out)

    def test_config_errors_go_to_stderr(self):
        """Ошибки конфигурации: код 1, каждая проблема в stderr."""
        path = self.write_config(max_depth=0, package_name="")
        code, out, err = self.run_main(["--config", path])
        self.assertEqual(code, depviz.EXIT_CONFIG_ERROR)
        self.assertEqual(out, "")
        self.assertIn("max_depth", err)
        self.assertIn("package_name", err)

    def test_missing_config_file(self):
        """Отсутствующий файл конфигурации даёт код 1."""
        path = os.path.join(self.make_folder(), "none.json")
        code, _, err = self.run_main(["--config", path])
        self.assertEqual(code, depviz.EXIT_CONFIG_ERROR)
        self.assertIn("не удалось прочитать", err)


if __name__ == "__main__":
    unittest.main()
