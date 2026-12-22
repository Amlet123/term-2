"""Тесты модуля compare: сравнение с lock-файлом и логом npm."""

import unittest

import compare

LOCK = {
    "packages": {
        "": {"name": "probe", "version": "1.0.0"},
        "node_modules/app": {"version": "1.0.0"},
        "node_modules/lib": {"version": "2.0.0"},
        "node_modules/app/node_modules/lib": {"version": "1.0.0"},
        "node_modules/@scope/pkg": {"version": "3.0.0"},
        "node_modules/extra": {"version": "0.1.0"},
    }
}


class LockTests(unittest.TestCase):
    """Проверки чтения lock-файла."""

    def test_package_name(self):
        """Имя берётся после последнего node_modules/."""
        self.assertEqual(compare.package_name("node_modules/lib"), "lib")
        self.assertEqual(
            compare.package_name("node_modules/a/node_modules/@s/b"), "@s/b"
        )

    def test_lock_packages_collects_versions(self):
        """Несколько копий пакета дают несколько версий, корень пропущен."""
        found = compare.lock_packages(LOCK)
        self.assertEqual(found["lib"], {"2.0.0", "1.0.0"})
        self.assertEqual(found["@scope/pkg"], {"3.0.0"})
        self.assertNotIn("", found)
        self.assertNotIn("probe", found)

    def test_empty_lock(self):
        """Пустой lock-файл не даёт пакетов."""
        self.assertEqual(compare.lock_packages({}), {})


class CompareTests(unittest.TestCase):
    """Проверки сравнения наборов пакетов."""

    def test_sets_and_versions(self):
        """Общие, лишние и отличающиеся по версии пакеты."""
        ours = {
            "app": "1.0.0", "lib": "9.9.9", "@scope/pkg": "3.0.0",
            "mine": "1.0.0",
        }
        result = compare.compare(ours, LOCK, "app")
        self.assertEqual(result.common, ["@scope/pkg", "lib"])
        self.assertEqual(result.only_ours, ["mine"])
        self.assertEqual(result.only_npm, ["extra"])
        self.assertEqual(
            result.other_versions, {"lib": ("9.9.9", ["1.0.0", "2.0.0"])}
        )

    def test_version_match_in_any_copy(self):
        """Версия, совпавшая с любой копией npm, расхождением не считается."""
        result = compare.compare({"app": "1", "lib": "1.0.0"}, LOCK, "app")
        self.assertEqual(result.other_versions, {})


class OrderTests(unittest.TestCase):
    """Проверки сравнения порядка."""

    EDGES = {"A": ["B", "C"], "B": ["C"], "C": []}

    def test_correct_order_has_no_violations(self):
        """Порядок «зависимости раньше» нарушений не даёт."""
        self.assertEqual(
            compare.order_violations(["C", "B", "A"], self.EDGES), []
        )

    def test_wrong_order_is_detected(self):
        """Зависимость, стоящая позже зависимого, находится."""
        found = compare.order_violations(["A", "C", "B"], self.EDGES)
        self.assertEqual(found, [("A", "B"), ("A", "C")])

    def test_unknown_names_are_skipped(self):
        """Пакеты, которых нет в порядке, не учитываются."""
        self.assertEqual(compare.order_violations(["A"], self.EDGES), [])


class FetchOrderTests(unittest.TestCase):
    """Проверки разбора лога npm."""

    LOG = (
        "GET 200 https://r.example/lib/-/lib-1.0.0.tgz 5ms\n"
        "GET 200 https://r.example/@s/b/-/b-2.0.0.tgz 4ms\n"
        "GET 200 https://r.example/lib/-/lib-1.0.0.tgz 1ms\n"
        "GET 200 https://r.example/lib 9ms\n"
    )

    def test_order_without_repeats(self):
        """Берутся только архивы, повторы отбрасываются."""
        self.assertEqual(compare.fetch_order(self.LOG), ["lib", "@s/b"])

    def test_no_archives(self):
        """Лог без архивов даёт пустой порядок."""
        self.assertEqual(compare.fetch_order("nothing"), [])


if __name__ == "__main__":
    unittest.main()
