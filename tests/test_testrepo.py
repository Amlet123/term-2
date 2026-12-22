"""Тесты модуля testrepo: тестовый репозиторий из файла."""

import os
import unittest

import testrepo
from repository import RepositoryError
from tests.helpers import TempDirTestCase


class ParseTests(unittest.TestCase):
    """Проверки разбора текста тестового файла."""

    def test_valid_file(self):
        """Корректный файл превращается в словарь пакетов."""
        text = "A: B C\nB: D\nC: D\nD:\n"
        self.assertEqual(
            testrepo.parse_repository(text),
            {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []},
        )

    def test_comments_blank_lines_and_commas(self):
        """Комментарии, пустые строки, запятые и CRLF допустимы."""
        text = "# заголовок\r\n\r\nA: B, C  # конец строки\r\nB:\r\nC:\r\n"
        self.assertEqual(
            testrepo.parse_repository(text),
            {"A": ["B", "C"], "B": [], "C": []},
        )

    def test_multi_letter_names(self):
        """Имя может состоять из нескольких заглавных букв."""
        self.assertEqual(testrepo.parse_repository("AB: CD\n"), {"AB": ["CD"]})

    def test_errors_name_the_line(self):
        """Каждая ошибка называет номер строки."""
        cases = {
            "A: B\nB\n": "строка 2: ожидалось",
            "a: B\n": "строка 1: пакет 'a'",
            "A: b\n": "строка 1: зависимость 'b'",
            "A: B1\n": "строка 1: зависимость 'B1'",
            "A:\nA: B\n": "строка 2: пакет 'A' описан повторно",
            "A: B B\n": "строка 1: зависимости повторяются",
            ": B\n": "строка 1: пакет ''",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                with self.assertRaisesRegex(RepositoryError, expected):
                    testrepo.parse_repository(text)

    def test_empty_file(self):
        """Файл без пакетов недопустим."""
        for text in ("", "# только комментарий\n\n"):
            with self.subTest(text=text):
                with self.assertRaisesRegex(RepositoryError, "нет ни одного"):
                    testrepo.parse_repository(text)


class FileRepositoryTests(unittest.TestCase):
    """Проверки загрузки пакетов из репозитория."""

    def test_load(self):
        """Пакет возвращается без версии, зависимости без диапазонов."""
        repository = testrepo.FileRepository({"A": ["B", "C"], "B": []})
        package = repository.load("A")
        self.assertEqual(package.name, "A")
        self.assertIsNone(package.version)
        self.assertEqual(package.dependencies, {"B": "", "C": ""})

    def test_load_ignores_spec(self):
        """Требуемая версия в тестовом режиме не учитывается."""
        repository = testrepo.FileRepository({"A": []})
        self.assertEqual(repository.load("A", "^1.0.0").name, "A")

    def test_unknown_package(self):
        """Неизвестный пакет сообщает об ошибке."""
        with self.assertRaisesRegex(RepositoryError, "'Z' не найден"):
            testrepo.FileRepository({"A": []}).load("Z")


class ReadFileTests(TempDirTestCase):
    """Проверки чтения тестового файла с диска."""

    def test_reads_file(self):
        """Файл читается, BOM допустим."""
        path = self.write_file("A: B\nB:\n", "repo.txt", "utf-8-sig")
        repository = testrepo.read_repository(path)
        self.assertEqual(repository.packages, {"A": ["B"], "B": []})

    def test_missing_file_and_directory(self):
        """Нет файла или вместо файла папка."""
        missing = os.path.join(self.make_folder(), "none.txt")
        for path in (missing, self.make_folder()):
            with self.subTest(path=path):
                with self.assertRaisesRegex(RepositoryError, "не удалось"):
                    testrepo.read_repository(path)

    def test_wrong_encoding(self):
        """Файл не в UTF-8."""
        path = self.write_file("A:\n", "repo.txt", "utf-16")
        with self.assertRaisesRegex(RepositoryError, "UTF-8"):
            testrepo.read_repository(path)

    def test_parse_error_names_the_file(self):
        """Ошибка разбора содержит путь к файлу и номер строки."""
        path = self.write_file("A: B\nbad\n", "repo.txt")
        with self.assertRaisesRegex(RepositoryError, "repo.txt: строка 2"):
            testrepo.read_repository(path)


if __name__ == "__main__":
    unittest.main()
