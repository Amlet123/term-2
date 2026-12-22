"""Тесты модуля semver: выбор версии по диапазону."""

import unittest

import semver

VERSIONS = [
    "0.0.3", "0.1.0", "0.2.3", "0.2.9", "1.0.0", "1.2.3", "1.2.9",
    "1.3.0", "1.9.9", "2.0.0", "2.5.1", "3.0.0-beta.1",
]
TAGS = {"latest": "2.5.1", "next": "3.0.0-beta.1"}

CASES = {
    "^1.2.3": "1.9.9",
    "^0.2.3": "0.2.9",
    "^0.0.3": "0.0.3",
    "^0.1": "0.1.0",
    "^0": "0.2.9",
    "^1": "1.9.9",
    "~1.2.3": "1.2.9",
    "~1.2": "1.2.9",
    "~1": "1.9.9",
    "~0.2": "0.2.9",
    "1.2.3": "1.2.3",
    "=1.2.3": "1.2.3",
    "v1.2.3": "1.2.3",
    "1.2": "1.2.9",
    "1.2.x": "1.2.9",
    "1.x": "1.9.9",
    "1": "1.9.9",
    "*": "2.5.1",
    "": "2.5.1",
    "x": "2.5.1",
    ">=1.3.0 <2.0.0": "1.9.9",
    ">= 1.2.0 < 1.3.0": "1.2.9",
    ">1.2.9": "2.5.1",
    ">1": "2.5.1",
    ">=2": "2.5.1",
    "<1.0.0": "0.2.9",
    "<=1.2": "1.2.9",
    "<=1": "1.9.9",
    "<=1.2.3": "1.2.3",
    "1.0.0 - 1.2": "1.2.9",
    "1.0.0 - 1.2.3": "1.2.3",
    "^1.0.0 || ^2.0.0": "2.5.1",
    "^9.0.0 || ~0.1.0": "0.1.0",
    "latest": "2.5.1",
    "next": "3.0.0-beta.1",
    "3.0.0-beta.1": "3.0.0-beta.1",
}

UNRESOLVED = (
    "^9.0.0",
    "3.x",
    ">2.5.1",
    "garbage",
    "github:user/repo",
    "user/repo",
    "file:../lib",
    "^3.0.0-beta.1",
    "1.2.3.4",
    "beta",
)


class ResolveTests(unittest.TestCase):
    """Проверки выбора версии."""

    def test_supported_specs(self):
        """Каждая запись выбирает ожидаемую наибольшую версию."""
        for spec, expected in CASES.items():
            with self.subTest(spec=spec):
                result = semver.resolve_version(spec, VERSIONS, TAGS)
                self.assertEqual(result, expected)

    def test_unresolved_specs(self):
        """Неподходящие и неподдерживаемые записи дают None."""
        for spec in UNRESOLVED:
            with self.subTest(spec=spec):
                self.assertIsNone(semver.resolve_version(spec, VERSIONS, TAGS))

    def test_latest_tag_is_preferred_when_it_fits(self):
        """Как в npm: версия с тегом latest выбирается, если подходит."""
        tags = {"latest": "1.3.0"}
        versions = ["1.2.0", "1.3.0", "1.3.1"]
        result = semver.resolve_version("^1.2.0", versions, tags)
        self.assertEqual(result, "1.3.0")

    def test_latest_tag_is_ignored_when_it_does_not_fit(self):
        """Если latest не подходит под диапазон, берётся наибольшая версия."""
        tags = {"latest": "2.0.0"}
        versions = ["1.2.0", "1.3.1", "2.0.0"]
        result = semver.resolve_version("^1.2.0", versions, tags)
        self.assertEqual(result, "1.3.1")

    def test_prerelease_is_ignored_by_ranges(self):
        """Версии с суффиксом не выбираются диапазонами."""
        result = semver.resolve_version("*", ["1.0.0", "2.0.0-rc.1"], {})
        self.assertEqual(result, "1.0.0")

    def test_spaces_around_spec(self):
        """Пробелы по краям записи игнорируются."""
        self.assertEqual(
            semver.resolve_version("  ^1.2.3 ", VERSIONS, TAGS), "1.9.9"
        )

    def test_no_versions(self):
        """Без версий выбрать нечего."""
        self.assertIsNone(semver.resolve_version("*", [], {}))


class ParseTests(unittest.TestCase):
    """Проверки разбора версий."""

    def test_parse_release(self):
        """Обычная версия разбирается, версия с суффиксом нет."""
        self.assertEqual(semver.parse_release("1.22.3"), (1, 22, 3))
        self.assertIsNone(semver.parse_release("1.2.3-beta"))
        self.assertIsNone(semver.parse_release("1.2"))

    def test_parse_partial(self):
        """Неполные версии и подстановочные знаки."""
        self.assertEqual(semver.parse_partial("1.2.x"), (1, 2))
        self.assertEqual(semver.parse_partial("1.2.3"), (1, 2, 3))
        self.assertEqual(semver.parse_partial("*"), ())
        self.assertEqual(semver.parse_partial("1.2.3-beta.1"), (1, 2, 3))
        self.assertIsNone(semver.parse_partial("1.2.3.4"))
        self.assertIsNone(semver.parse_partial("a.b"))

    def test_bump(self):
        """Увеличение компонента обнуляет следующие."""
        self.assertEqual(semver.bump((1, 2, 3), 0), (2, 0, 0))
        self.assertEqual(semver.bump((1, 2, 3), 1), (1, 3, 0))
        self.assertEqual(semver.bump((1, 2, 3), 2), (1, 2, 4))


if __name__ == "__main__":
    unittest.main()
