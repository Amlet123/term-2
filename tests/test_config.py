"""Тесты модуля config: чтение и проверка JSON-конфигурации."""

import os
import unittest

import config
from tests.helpers import TempDirTestCase


class SplitSpecTests(unittest.TestCase):
    """Проверки разбора строки имя@версия."""

    def test_plain_and_versioned(self):
        """Имя без версии и с версией."""
        self.assertEqual(config.split_package_spec("lodash"), ("lodash", None))
        self.assertEqual(
            config.split_package_spec("lodash@4.17.21"), ("lodash", "4.17.21")
        )

    def test_scoped(self):
        """Имя с областью @scope/имя."""
        self.assertEqual(
            config.split_package_spec("@types/node"), ("@types/node", None)
        )
        self.assertEqual(
            config.split_package_spec("@types/node@^20"), ("@types/node", "^20")
        )

    def test_empty_version(self):
        """Пустая версия после @ отличается от отсутствующей."""
        self.assertEqual(config.split_package_spec("lodash@"), ("lodash", ""))


class LoadConfigTests(TempDirTestCase):
    """Проверки загрузки корректной конфигурации."""

    def test_valid_config(self):
        """Корректный файл превращается в Config."""
        path = self.write_config()
        result = config.load_config(path)
        self.assertEqual(result.package_name, "express")
        self.assertFalse(result.test_mode)
        self.assertEqual(result.max_depth, 3)

    def test_bom_is_accepted(self):
        """Файл с BOM (Блокнот Windows) читается."""
        with open(self.write_config(), encoding="utf-8") as handle:
            text = handle.read()
        path = self.write_file(text, "bom.json", "utf-8-sig")
        self.assertEqual(config.load_config(path).package_name, "express")

    def test_versioned_and_scoped_names(self):
        """Версия и область допустимы в имени npm-пакета."""
        for name in ("lodash@4.17.21", "@types/node@^20", "chalk@latest"):
            with self.subTest(name=name):
                path = self.write_config(package_name=name)
                self.assertEqual(config.load_config(path).package_name, name)

    def test_show_load_order_defaults_to_false(self):
        """Параметр show_load_order необязателен, по умолчанию false."""
        result = config.load_config(self.write_config())
        self.assertFalse(result.show_load_order)

    def test_show_load_order_true(self):
        """Параметр show_load_order можно включить."""
        path = self.write_config(show_load_order=True)
        self.assertTrue(config.load_config(path).show_load_order)

    def test_test_mode_with_existing_file(self):
        """В тестовом режиме нужны файл и заглавное имя пакета."""
        repo = self.write_file("A: B\nB:\n")
        path = self.write_config(
            test_mode=True, package_name="AB", repository=repo
        )
        result = config.load_config(path)
        self.assertTrue(result.test_mode)
        self.assertEqual(result.repository, repo)


class ProblemTests(TempDirTestCase):
    """Проверки обработки ошибок для каждого параметра."""

    def problems(self, **changes) -> list[str]:
        """Возвращает список проблем для конфигурации с заменой полей."""
        path = self.write_config(**changes)
        with self.assertRaises(config.ConfigError) as context:
            config.load_config(path)
        return context.exception.problems

    def assert_problem(self, problems, key):
        """Проверяет, что среди проблем есть упоминание параметра."""
        self.assertTrue(
            any(f"'{key}'" in problem for problem in problems), problems
        )

    def test_package_name(self):
        """Неверные имена пакетов."""
        for value in ("", "  ", 42, None, "Bad Name!", "a@", "a@1 2", "@/x"):
            with self.subTest(value=value):
                problems = self.problems(package_name=value)
                self.assert_problem(problems, "package_name")

    def test_test_package_name(self):
        """В тестовом режиме имя должно состоять из заглавных букв."""
        repo = self.write_file("A:\n")
        for value in ("a", "A1", "express", "A@1"):
            with self.subTest(value=value):
                problems = self.problems(
                    package_name=value, test_mode=True, repository=repo
                )
                self.assert_problem(problems, "package_name")

    def test_repository_url(self):
        """URL должен быть http или https с адресом."""
        for value in ("", 5, "ftp://x.org", "registry.npmjs.org", "https://"):
            with self.subTest(value=value):
                problems = self.problems(repository=value)
                self.assert_problem(problems, "repository")

    def test_repository_file(self):
        """В тестовом режиме нужен существующий файл, а не папка."""
        folder = self.make_folder()
        missing = os.path.join(folder, "none.txt")
        for value in (missing, folder):
            with self.subTest(value=value):
                problems = self.problems(
                    package_name="A", test_mode=True, repository=value
                )
                self.assert_problem(problems, "repository")

    def test_test_mode_type(self):
        """Режим должен быть булевым, а не строкой или числом."""
        for value in ("true", 1, None):
            with self.subTest(value=value):
                self.assert_problem(self.problems(test_mode=value), "test_mode")

    def test_output_file(self):
        """Неверные имена файла изображения."""
        folder = self.make_folder()
        for value in (
            "",
            7,
            "graph.jpg",
            ".png",
            "bad:name.png",
            "no_such_dir/graph.png",
            os.path.join(folder, "x.PNG.txt"),
        ):
            with self.subTest(value=value):
                problems = self.problems(output_file=value)
                self.assert_problem(problems, "output_file")

    def test_show_load_order_type(self):
        """Режим порядка загрузки должен быть булевым."""
        for value in ("true", 1, None, []):
            with self.subTest(value=value):
                problems = self.problems(show_load_order=value)
                self.assert_problem(problems, "show_load_order")

    def test_output_file_is_directory(self):
        """Имя файла не может совпадать с существующей папкой."""
        folder = self.make_folder()
        target = os.path.join(folder, "pics.png")
        os.mkdir(target)
        self.assert_problem(self.problems(output_file=target), "output_file")

    def test_uppercase_extension_is_accepted(self):
        """Расширение .PNG в любом регистре допустимо."""
        folder = self.make_folder()
        path = self.write_config(output_file=os.path.join(folder, "G.PNG"))
        self.assertTrue(config.load_config(path).output_file.endswith("G.PNG"))

    def test_max_depth(self):
        """Глубина должна быть целым числом не меньше 1."""
        for value in (0, -1, 2.5, "3", True, None):
            with self.subTest(value=value):
                self.assert_problem(self.problems(max_depth=value), "max_depth")


class FileProblemTests(TempDirTestCase):
    """Проверки ошибок на уровне файла и набора ключей."""

    def errors(self, text, name="config.json", encoding="utf-8"):
        """Загружает конфигурацию из текста и возвращает проблемы."""
        path = self.write_file(text, name, encoding)
        with self.assertRaises(config.ConfigError) as context:
            config.load_config(path)
        return context.exception.problems

    def test_missing_file(self):
        """Отсутствующий файл конфигурации."""
        path = os.path.join(self.make_folder(), "none.json")
        with self.assertRaises(config.ConfigError):
            config.load_config(path)

    def test_directory_instead_of_file(self):
        """Папка вместо файла конфигурации."""
        with self.assertRaises(config.ConfigError):
            config.load_config(self.make_folder())

    def test_invalid_json(self):
        """Файл, не являющийся JSON."""
        self.assertIn("JSON", self.errors('{"a": ')[0])

    def test_wrong_encoding(self):
        """Файл не в UTF-8."""
        self.assertIn("UTF-8", self.errors("{}", encoding="utf-16")[0])

    def test_not_an_object(self):
        """Корень JSON не объект."""
        self.assertIn("объектом", self.errors("[1, 2]")[0])

    def test_missing_and_unknown_keys(self):
        """Отсутствующие и лишние параметры."""
        problems = self.errors('{"color": "red"}')
        self.assertIn("неизвестный параметр 'color'", problems)
        for key in ("package_name", "repository", "test_mode", "output_file",
                    "max_depth"):
            self.assertIn(f"не задан обязательный параметр '{key}'", problems)

    def test_all_problems_are_reported_at_once(self):
        """Все ошибки параметров выводятся за один запуск."""
        problems = self.errors(
            '{"package_name": 1, "repository": 2, "test_mode": 3,'
            ' "output_file": 4, "max_depth": "5"}'
        )
        self.assertEqual(len(problems), 5)


if __name__ == "__main__":
    unittest.main()
