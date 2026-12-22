"""Тесты модуля compare_npm: сравнение с npm на подставном запуске."""

import io
import json
import os
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import compare_npm
from tests.helpers import TempDirTestCase, make_document

LOCK = {
    "packages": {
        "": {"name": "probe"},
        "node_modules/app": {"version": "1.0.0"},
        "node_modules/lib": {"version": "1.4.0"},
    }
}
LOG = (
    "GET 200 https://r.example/lib/-/lib-1.4.0.tgz 3ms\n"
    "GET 200 https://r.example/app/-/app-1.0.0.tgz 5ms\n"
)
DOCUMENTS = {
    "app": make_document({"1.0.0": {"lib": "^1.0.0"}}, latest="1.0.0"),
    "lib": make_document({"1.0.0": {}, "1.4.0": {}}, latest="1.4.0"),
}


class FakeNpm:
    """Подставной запуск npm: пишет lock-файл и возвращает заданный лог."""

    def __init__(self, lock=None, log=LOG, code=0, error=None) -> None:
        """Запоминает, что должен вернуть npm."""
        self.lock = LOCK if lock is None else lock
        self.log = log
        self.code = code
        self.error = error
        self.commands: list = []

    def __call__(self, command, **kwargs):
        """Имитирует subprocess.run: пишет lock-файл в рабочую папку."""
        self.commands.append(command)
        if self.error is not None:
            raise self.error
        path = os.path.join(kwargs["cwd"], "package-lock.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.lock, handle)
        return subprocess.CompletedProcess(command, self.code, self.log, "boom")


class HelperTests(unittest.TestCase):
    """Проверки вспомогательных функций."""

    def test_parse_args(self):
        """Пакет обязателен, реестр по умолчанию npmjs."""
        args = compare_npm.parse_args(["express@4"])
        self.assertEqual(args.package, "express@4")
        self.assertEqual(args.registry, compare_npm.DEFAULT_REGISTRY)

    def test_parse_args_requires_package(self):
        """Без пакета argparse завершает работу с кодом 2."""
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as context:
                compare_npm.parse_args([])
        self.assertEqual(context.exception.code, 2)

    def test_shown(self):
        """Длинный список сокращается с указанием остатка."""
        self.assertEqual(compare_npm.shown([]), "нет")
        self.assertEqual(compare_npm.shown(["a", "b"]), "a, b")
        names = [str(index) for index in range(compare_npm.SHOWN_ITEMS + 3)]
        self.assertTrue(compare_npm.shown(names).endswith("и ещё 3"))


class RunNpmTests(unittest.TestCase):
    """Проверки запуска npm."""

    def setUp(self):
        """Подменяет поиск npm в системе."""
        patcher = mock.patch("shutil.which", return_value="npm")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_returns_lock_and_log(self):
        """Возвращаются lock-файл и лог, команда содержит пакет и реестр."""
        runner = FakeNpm()
        lock, log = compare_npm.run_npm("app@1", "https://r.example", runner)
        self.assertEqual(lock, LOCK)
        self.assertEqual(log, LOG + "boom")
        command = runner.commands[0]
        self.assertEqual(command[1:3], ["install", "app@1"])
        self.assertIn("https://r.example", command)

    def test_npm_failure(self):
        """Ненулевой код npm приводит к NpmError."""
        with self.assertRaisesRegex(compare_npm.NpmError, "boom"):
            compare_npm.run_npm("app", "https://r", FakeNpm(code=1))

    def test_timeout(self):
        """Превышение времени приводит к NpmError."""
        runner = FakeNpm(error=subprocess.TimeoutExpired("npm", 1))
        with self.assertRaisesRegex(compare_npm.NpmError, "время"):
            compare_npm.run_npm("app", "https://r", runner)

    def test_npm_not_installed(self):
        """Если npm не найден, сообщается об этом."""
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(compare_npm.NpmError, "не найден"):
                compare_npm.run_npm("app", "https://r", FakeNpm())


class ReportTests(TempDirTestCase):
    """Проверки отчёта и точки входа на локальном реестре."""

    def test_report_for_matching_results(self):
        """Совпадающие результаты: нет расхождений, порядок без нарушений."""
        url = self.start_registry(DOCUMENTS).url
        text = compare_npm.compare_with_npm("app", url, FakeNpm())
        self.assertIn("Сравнение для app@1.0.0", text)
        self.assertIn("Общих имён: 1", text)
        self.assertIn("Только в нашем графе: нет", text)
        self.assertIn("Только у npm: нет", text)
        self.assertNotIn("Версия отличается", text)
        self.assertIn("нарушающих порядок рёбер 0 из 1", text)
        self.assertIn("нарушений: 0 из 1", text)

    def test_report_shows_differences(self):
        """Расхождения по пакетам и версиям попадают в отчёт."""
        lock = {"packages": {
            "": {}, "node_modules/app": {"version": "1.0.0"},
            "node_modules/lib": {"version": "1.0.0"},
            "node_modules/extra": {"version": "2.0.0"},
        }}
        url = self.start_registry(DOCUMENTS).url
        text = compare_npm.compare_with_npm("app", url, FakeNpm(lock))
        self.assertIn("Только у npm: extra", text)
        self.assertIn("Версия отличается: lib: у нас 1.4.0", text)

    def test_main_prints_report(self):
        """main печатает отчёт и возвращает код 0."""
        url = self.start_registry(DOCUMENTS).url
        out = io.StringIO()
        with mock.patch("shutil.which", return_value="npm"):
            with mock.patch("compare_npm.subprocess.run", FakeNpm()):
                with redirect_stdout(out):
                    code = compare_npm.main(["app", "--registry", url])
        self.assertEqual(code, compare_npm.EXIT_OK)
        self.assertIn("Сравнение для app@1.0.0", out.getvalue())

    def test_main_repository_error(self):
        """Пакета нет в реестре: код 3."""
        url = self.start_registry({}).url
        err = io.StringIO()
        with redirect_stderr(err):
            code = compare_npm.main(["app", "--registry", url])
        self.assertEqual(code, compare_npm.EXIT_REPOSITORY_ERROR)
        self.assertIn("Ошибка репозитория", err.getvalue())

    def test_main_npm_error(self):
        """npm не найден: код 5."""
        url = self.start_registry(DOCUMENTS).url
        err = io.StringIO()
        with mock.patch("shutil.which", return_value=None):
            with redirect_stderr(err):
                code = compare_npm.main(["app", "--registry", url])
        self.assertEqual(code, compare_npm.EXIT_NPM_ERROR)
        self.assertIn("Ошибка npm", err.getvalue())


if __name__ == "__main__":
    unittest.main()
